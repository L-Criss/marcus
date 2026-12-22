# backend/apps/pricing_service/selectors.py
from typing import List, Dict, Optional, Tuple
import numpy as np
from .models import PurchaseHistory


class PricingSelector:
    def get_raw_metrics_batch(self, material_ids: List[int]) -> Dict[int, Dict[str, object]]:
        """
        Extrae en lote las compras históricas de múltiples materiales.
        Filtra cada material por la moneda y unidad de compra de su transacción más reciente
        para evitar promediar divisas o unidades heterogéneas (ej. USD vs PEN).
        """
        if not material_ids:
            return {}

        rows = (
            PurchaseHistory.objects.filter(material_id__in=material_ids)
            .order_by("material_id", "-fecha", "-id")
            .values("material_id", "precio_unitario", "moneda", "unidad_compra", "fecha")
        )

        grouped: Dict[int, List[dict]] = {}
        for row in rows:
            grouped.setdefault(row["material_id"], []).append(row)

        metrics_map: Dict[int, Dict[str, object]] = {}
        for mid, history in grouped.items():
            latest = history[0]
            base_currency = (latest["moneda"] or "USD").upper().strip()
            base_uom = (latest["unidad_compra"] or "UND").upper().strip()

            consistent_prices = [
                float(h["precio_unitario"])
                for h in history
                if (h["moneda"] or "USD").upper().strip() == base_currency
                and (h["unidad_compra"] or "UND").upper().strip() == base_uom
            ]

            arr = np.array(consistent_prices, dtype=np.float64)
            metrics_map[mid] = {
                "total": len(consistent_prices),
                "ultimo_precio": round(float(latest["precio_unitario"]), 2),
                "precio_promedio": round(float(np.mean(arr)), 2),
                "precio_mediano": round(float(np.median(arr)), 2),
                "desviacion_estandar": round(float(np.std(arr)), 4) if len(consistent_prices) > 1 else 0.0,
                "moneda": base_currency,
                "unidad_compra": base_uom,
                "fecha_ultima_compra": latest["fecha"],
            }
        return metrics_map

    def get_family_reference_ranges(
        self,
        peer_ids_by_category: Dict[int, List[int]],
        preferred_currency: str = "USD",
    ) -> Dict[int, Optional[Dict[str, object]]]:
        """
        Calcula rangos de precio referenciales (min, mediana, max) por categoría
        usando materiales hermanos de la misma familia en la moneda predominante.
        """
        all_peer_ids = list({pid for pids in peer_ids_by_category.values() for pid in pids})
        if not all_peer_ids:
            return {cid: None for cid in peer_ids_by_category}

        rows = PurchaseHistory.objects.filter(material_id__in=all_peer_ids).values(
            "material_id", "precio_unitario", "moneda"
        )

        prices_by_mat: Dict[int, List[Tuple[float, str]]] = {}
        for r in rows:
            prices_by_mat.setdefault(r["material_id"], []).append(
                (float(r["precio_unitario"]), (r["moneda"] or "USD").upper().strip())
            )

        result: Dict[int, Optional[Dict[str, object]]] = {}
        for cid, pids in peer_ids_by_category.items():
            cat_entries = [entry for pid in pids for entry in prices_by_mat.get(pid, [])]
            if not cat_entries:
                result[cid] = None
                continue

            currency_counts: Dict[str, int] = {}
            for _, curr in cat_entries:
                currency_counts[curr] = currency_counts.get(curr, 0) + 1
            dominant_currency = max(currency_counts.items(), key=lambda x: x[1])[0]

            cat_prices = [price for price, curr in cat_entries if curr == dominant_currency]
            arr = np.array(cat_prices, dtype=np.float64)
            result[cid] = {
                "precio_min": round(float(np.min(arr)), 2),
                "precio_mediano": round(float(np.median(arr)), 2),
                "precio_max": round(float(np.max(arr)), 2),
                "moneda": dominant_currency,
                "muestras": len(cat_prices),
            }
        return result

    def get_pricing_coverage_stats(self) -> Dict[str, int]:
        """Puerto de lectura de cobertura histórica para analytics_service."""
        total_tx = PurchaseHistory.objects.count()
        unique_materials = PurchaseHistory.objects.values("material_id").distinct().count()
        return {
            "total_transacciones": total_tx,
            "materiales_con_historial": unique_materials,
        }