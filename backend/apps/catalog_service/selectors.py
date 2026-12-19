# backend/apps/catalog_service/selectors.py
from typing import List, Dict, Optional
from django.db.models import Q
from django.contrib.postgres.search import SearchQuery, SearchRank
from pgvector.django import CosineDistance
from .models import Material, MaterialStatus
from .dtos import MaterialSearchResultDTO, MaterialDTO
import re


class MaterialSelector:
    def find_similar_materials(self, target_embedding: List[float], limit: int = 40) -> List[MaterialSearchResultDTO]:
        queryset = (
            Material.objects.exclude(estado=MaterialStatus.DEPRECATED)
            .exclude(embedding__isnull=True)
            .annotate(distance=CosineDistance("embedding", target_embedding))
            .order_by("distance")[:limit]
        )

        return [
            MaterialSearchResultDTO(
                id=m.id,
                codigo=m.codigo,
                texto_breve=m.texto_breve,
                texto_largo=m.texto_largo or "",
                unidad=m.unidad,
                categoria_id=m.categoria_id,
                estado=m.estado,
                atributos=m.atributos or {},
                score_similitud=round(max(0.0, 1.0 - float(getattr(m, "distance", 0.0))), 4),
            )
            for m in queryset
        ]

    def find_hybrid_candidates(
        self,
        normalized_text: str,
        target_embedding: List[float],
        limit: int = 40,
        rrf_k: int = 60,
    ) -> List[MaterialSearchResultDTO]:
        """
        Recuperación Híbrida (Vectorial pgvector + Léxica tsvector) fusionada con RRF.
        Garantiza precisión tanto en lenguaje natural como en códigos y dimensiones exactas.
        """
        base_qs = Material.objects.exclude(estado=MaterialStatus.DEPRECATED)

        # 1. Ranking Vectorial (Top-40)
        vector_qs = list(
            base_qs.exclude(embedding__isnull=True)
            .annotate(distance=CosineDistance("embedding", target_embedding))
            .order_by("distance")[:limit]
        )

        # 2. Ranking Léxico (Top-40)
        lexical_qs: List[Material] = []
        clean_tokens = [
            tok for tok in re.findall(r"[A-Za-z0-9]+", normalized_text)
            if len(tok) >= 2
        ]
        if clean_tokens:
            # Eliminar duplicados manteniendo el orden y limitar a 12 términos
            unique_tokens = list(dict.fromkeys(clean_tokens))[:12]
            ts_query = SearchQuery(" | ".join(unique_tokens), search_type="raw", config="simple")
            lexical_qs = list(
                base_qs.filter(
                    Q(search_vector=ts_query) | Q(codigo__iexact=normalized_text.strip())
                )
                .annotate(rank=SearchRank("search_vector", ts_query))
                .order_by("-rank")[:limit]
            )

        # 3. Fusión Reciprocal Rank Fusion (RRF)
        rrf_scores: Dict[int, float] = {}
        cosine_sim_map: Dict[int, float] = {}
        material_map: Dict[int, Material] = {}

        for rank_idx, m in enumerate(vector_qs, start=1):
            material_map[m.id] = m
            sim = max(0.0, 1.0 - float(getattr(m, "distance", 0.0)))
            cosine_sim_map[m.id] = sim
            rrf_scores[m.id] = rrf_scores.get(m.id, 0.0) + (1.0 / (rrf_k + rank_idx))

        for rank_idx, m in enumerate(lexical_qs, start=1):
            material_map[m.id] = m
            # Boost adicional si el código coincide exactamente
            exact_boost = 0.05 if m.codigo.upper() in normalized_text.upper() else 0.0
            rrf_scores[m.id] = rrf_scores.get(m.id, 0.0) + (1.0 / (rrf_k + rank_idx)) + exact_boost

        ordered_ids = sorted(rrf_scores.keys(), key=lambda mid: rrf_scores[mid], reverse=True)[:limit]
        max_possible_rrf = 2.0 / (rrf_k + 1)

        results: List[MaterialSearchResultDTO] = []
        for mid in ordered_ids:
            m = material_map[mid]
            # Combinar similitud coseno real (si existe) con el score RRF normalizado
            sem_score = cosine_sim_map.get(mid, min(1.0, rrf_scores[mid] / max_possible_rrf))
            results.append(
                MaterialSearchResultDTO(
                    id=m.id,
                    codigo=m.codigo,
                    texto_breve=m.texto_breve,
                    texto_largo=m.texto_largo or "",
                    unidad=m.unidad,
                    categoria_id=m.categoria_id,
                    estado=m.estado,
                    atributos=m.atributos or {},
                    score_similitud=round(sem_score, 4),
                )
            )
        return results

    def search_catalog(
        self,
        query: Optional[str] = None,
        categoria_id: Optional[int] = None,
        estado: Optional[str] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[int, List[MaterialDTO]]:
        qs = Material.objects.all()
        if query:
            q_clean = query.strip()
            qs = qs.filter(
                Q(codigo__icontains=q_clean)
                | Q(texto_breve__icontains=q_clean)
                | Q(texto_largo__icontains=q_clean)
                | Q(texto_normalizado__icontains=q_clean)
            )
        if categoria_id is not None:
            qs = qs.filter(categoria_id=categoria_id)
        if estado:
            qs = qs.filter(estado=estado.upper())

        total = qs.count()
        items = [
            MaterialDTO(
                id=m.id,
                codigo=m.codigo,
                texto_breve=m.texto_breve,
                texto_largo=m.texto_largo or "",
                texto_normalizado=m.texto_normalizado,
                unidad=m.unidad,
                categoria_id=m.categoria_id,
                estado=m.estado,
                atributos=m.atributos or {},
            )
            for m in qs[offset : offset + limit]
        ]
        return total, items

        
    def get_uncategorized_materials(self) -> List[Material]:
        return list(
            Material.objects.filter(categoria_id__isnull=True)
            .exclude(estado=MaterialStatus.DEPRECATED)
            .exclude(embedding__isnull=True)
        )

    def get_texts_by_ids(self, material_ids: List[int]) -> Dict[int, str]:
        rows = Material.objects.filter(id__in=material_ids).values_list("id", "texto_breve")
        return {mid: texto for mid, texto in rows}

    def get_catalog_stats(self) -> Dict[str, int]:
        total = Material.objects.count()
        con_atributos = Material.objects.exclude(atributos={}).count()
        borradores = Material.objects.filter(estado=MaterialStatus.DRAFT).count()
        return {
            "total_materiales": total,
            "materiales_con_atributos": con_atributos,
            "materiales_draft": borradores,
        }

    def resolve_codes_to_ids(self, codigos: List[str]) -> Dict[str, int]:
        clean_codes = list({c.upper().strip() for c in codigos if c and c.strip()})
        if not clean_codes:
            return {}
        rows = Material.objects.filter(codigo__in=clean_codes).values_list("codigo", "id")
        return {codigo: mid for codigo, mid in rows}

    def get_material_categories_and_peers(self, material_ids: List[int]) -> Dict[int, Dict[str, object]]:
        if not material_ids:
            return {}
        target_rows = list(Material.objects.filter(id__in=material_ids).values_list("id", "categoria_id"))
        cat_ids = list({cat_id for _, cat_id in target_rows if cat_id is not None})

        peers_by_cat: Dict[int, List[int]] = {}
        if cat_ids:
            for mid, cid in Material.objects.filter(categoria_id__in=cat_ids).values_list("id", "categoria_id"):
                peers_by_cat.setdefault(cid, []).append(mid)

        result: Dict[int, Dict[str, object]] = {}
        for mid, cid in target_rows:
            result[mid] = {
                "categoria_id": cid,
                "peer_ids": peers_by_cat.get(cid, []) if cid is not None else [],
            }
        return result
    
    def get_by_id(self, material_id: int) -> Optional[MaterialDTO]:
        try:
            m = Material.objects.get(id=material_id)
        except Material.DoesNotExist:
            return None
        return MaterialDTO(
            id=m.id,
            codigo=m.codigo,
            texto_breve=m.texto_breve,
            texto_largo=m.texto_largo or "",
            texto_normalizado=m.texto_normalizado,
            unidad=m.unidad,
            categoria_id=m.categoria_id,
            estado=m.estado,
            atributos=m.atributos or {},
        )

    def get_long_texts_by_ids(self, material_ids: List[int]) -> Dict[int, str]:
        if not material_ids:
            return {}
        rows = Material.objects.filter(id__in=material_ids).values_list("id", "texto_largo")
        return {mid: (texto or "") for mid, texto in rows}