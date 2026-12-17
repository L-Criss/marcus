# backend/apps/pricing_service/services.py
import math
from decimal import Decimal
from typing import List, Dict, Optional, Tuple
from .selectors import PricingSelector
from .repositories import PricingRepository
from .dtos import (
    PricingMetricsDTO,
    FamilyReferenceRangeDTO,
    PurchaseByCodeCreateDTO,
    BulkPurchaseUploadResultDTO,
)
from apps.catalog_service.selectors import MaterialSelector


class PricingService:
    def __init__(
        self,
        selector: PricingSelector,
        repository: Optional[PricingRepository] = None,
        catalog_selector: Optional[MaterialSelector] = None,
    ):
        self.selector = selector
        self.repository = repository or PricingRepository()
        self.catalog_selector = catalog_selector or MaterialSelector()

    def ingest_purchases_by_code(self, items: List[PurchaseByCodeCreateDTO]) -> BulkPurchaseUploadResultDTO:
        """
        Carga historial de compras vinculado por código único de material.
        Tolera materiales nuevos sin historial previo y reporta códigos inexistentes en catálogo.
        """
        if not items:
            return BulkPurchaseUploadResultDTO(total_recibidos=0, total_insertados=0)

        code_to_id = self.catalog_selector.resolve_codes_to_ids([i.codigo_material for i in items])

        valid_pairs: List[Tuple[int, PurchaseByCodeCreateDTO]] = []
        missing_codes_set = set()

        for item in items:
            norm_code = item.codigo_material.upper().strip()
            mid = code_to_id.get(norm_code)
            if mid is not None:
                valid_pairs.append((mid, item))
            else:
                missing_codes_set.add(norm_code)

        inserted = self.repository.bulk_create_purchases(valid_pairs) if valid_pairs else 0

        return BulkPurchaseUploadResultDTO(
            total_recibidos=len(items),
            total_insertados=inserted,
            codigos_no_encontrados=sorted(missing_codes_set),
        )

    def calculate_suggested_pricing(self, material_id: int) -> PricingMetricsDTO:
        batch = self.calculate_suggested_pricing_batch([material_id])
        return batch[material_id]

    def calculate_suggested_pricing_batch(self, material_ids: List[int]) -> Dict[int, PricingMetricsDTO]:
        """Puerto de consulta batch para enriquecer candidatos en intelligence_service."""
        unique_ids = list(dict.fromkeys(material_ids))
        if not unique_ids:
            return {}

        raw_batch = self.selector.get_raw_metrics_batch(unique_ids)

        # Identificar qué materiales carecen de historial propio para buscar referencia de familia
        missing_history_ids = [mid for mid in unique_ids if raw_batch.get(mid, {}).get("total", 0) == 0]
        peers_map = (
            self.catalog_selector.get_material_categories_and_peers(missing_history_ids)
            if missing_history_ids
            else {}
        )

        # Cache local por categoria_id dentro del mismo lote para evitar repetir consultas
        family_cache: Dict[int, Optional[FamilyReferenceRangeDTO]] = {}

        results: Dict[int, PricingMetricsDTO] = {}
        for mid in unique_ids:
            data = raw_batch.get(mid, {"total": 0})
            if data["total"] == 0:
                ref_familia = self._resolve_family_reference(mid, peers_map, family_cache)
                results[mid] = PricingMetricsDTO(
                    material_id=mid,
                    estado_historial="NO_PURCHASE_HISTORY",
                    nivel_confianza=0.0,
                    total_registros=0,
                    referencia_familia=ref_familia,
                    detalle_economico={
                        "mensaje": "Material nuevo o sin historial de compras registrado.",
                        "penaliza_ranking_tecnico": False,
                    },
                )
                continue

            mu = float(data["precio_promedio"])
            sigma = float(data["desviacion_estandar"])
            n = data["total"]

            coeficiente_variacion = (sigma / mu) if mu > 0 else 0.0
            factor_estabilidad = max(0.0, 1.0 - coeficiente_variacion)
            factor_volumen = 1.0 - math.exp(-0.2 * n)
            nivel_confianza = round(factor_estabilidad * factor_volumen, 2)

            precio_sugerido = round((Decimal(str(mu)) + Decimal(str(data["precio_mediano"]))) / 2, 2)
            estado = (
                "AVAILABLE_HIGH_CONFIDENCE"
                if (n >= 3 and nivel_confianza >= 0.50)
                else "AVAILABLE_LOW_CONFIDENCE"
            )

            results[mid] = PricingMetricsDTO(
                material_id=mid,
                estado_historial=estado,
                ultimo_precio=data["ultimo_precio"],
                precio_promedio=data["precio_promedio"],
                precio_mediano=data["precio_mediano"],
                precio_sugerido=precio_sugerido,
                moneda=data["moneda"],
                unidad_compra=data["unidad_compra"],
                fecha_ultima_compra=data["fecha_ultima_compra"],
                nivel_confianza=nivel_confianza,
                total_registros=n,
                detalle_economico={
                    "mensaje": f"Calculado a partir de {n} orden(es) de compra históricas.",
                    "penaliza_ranking_tecnico": False,
                },
            )

        return results

    def _resolve_family_reference(
        self,
        material_id: int,
        peers_map: Dict[int, Dict[str, object]],
        family_cache: Dict[int, Optional[FamilyReferenceRangeDTO]],
    ) -> Optional[FamilyReferenceRangeDTO]:
        info = peers_map.get(material_id)
        if not info or info.get("categoria_id") is None:
            return None

        cat_id = int(info["categoria_id"])
        if cat_id in family_cache:
            return family_cache[cat_id]

        peer_ids = list(info.get("peer_ids", []))
        if not peer_ids:
            family_cache[cat_id] = None
            return None

        ranges_by_cat = self.selector.get_family_reference_ranges({cat_id: peer_ids})
        stats = ranges_by_cat.get(cat_id)
        if not stats:
            family_cache[cat_id] = None
            return None

        ref_dto = FamilyReferenceRangeDTO(
            categoria_id=cat_id,
            precio_min_familia=Decimal(str(stats["precio_min"])),
            precio_mediano_familia=Decimal(str(stats["precio_mediano"])),
            precio_max_familia=Decimal(str(stats["precio_max"])),
            total_muestras_familia=int(stats["muestras"]),
        )
        family_cache[cat_id] = ref_dto
        return ref_dto