# backend/apps/catalog_service/selectors.py
import re
from typing import Dict, List, Optional, Tuple
from django.contrib.postgres.search import SearchQuery, SearchRank
from django.db.models import Q
from pgvector.django import CosineDistance
from .dtos import MaterialDTO, MaterialSearchResultDTO
from .models import Material, MaterialStatus


_FRACTION_RE = re.compile(r"^\d+/\d+$")
_TOKEN_RE = re.compile(r"[A-Z0-9]+(?:/[A-Z0-9]+)?")

_STOPWORDS = {"DE","DEL","LA","LAS","LOS","Y","CON","PARA","TIPO","SEGUN","SEGÚN",}


def _build_technical_search_queries(
    normalized_text: str,
) -> Tuple[Optional[SearchQuery], Optional[SearchQuery]]:
    """
    Construye dos consultas léxicas:
    - strict_query: combina mediante AND los términos técnicos prioritarios.
    - broad_query: combina mediante OR los términos disponibles.

    Las fracciones, por ejemplo 3/4 y 1/2, no se convierten en 34 o 12.
    Para PostgreSQL se representan como una búsqueda de frase sobre sus
    componentes numéricos.
    """
    tokens = [
        token
        for token in _TOKEN_RE.findall((normalized_text or "").upper())
        if token not in _STOPWORDS
    ]

    tokens = list(dict.fromkeys(tokens))

    if not tokens:
        return None, None

    def token_query(token: str) -> SearchQuery:
        if _FRACTION_RE.fullmatch(token):
            numerator, denominator = token.split("/", 1)
            return SearchQuery(
                f"{numerator} {denominator}",
                search_type="phrase",
                config="simple",
            )
        return SearchQuery(token, search_type="plain", config="simple")

    token_queries = [(token, token_query(token)) for token in tokens]

    # Priorizar dimensiones, cantidades, clases y normas.
    numeric_queries = [
        query
        for token, query in token_queries
        if any(character.isdigit() for character in token)
    ]

    alpha_queries = [
        query
        for token, query in token_queries
        if not any(character.isdigit() for character in token)
    ]

    # La búsqueda estricta utiliza los términos técnicos prioritarios.
    strict_components = (numeric_queries + alpha_queries)[:4]

    strict_query = None
    for query in strict_components:
        strict_query = query if strict_query is None else strict_query & query

    # La búsqueda amplia permite recuperar coincidencias parciales.
    broad_components = [query for _, query in token_queries[:12]]

    broad_query = None
    for query in broad_components:
        broad_query = query if broad_query is None else broad_query | query

    return strict_query, broad_query


class MaterialSelector:

    def find_similar_materials(
        self,
        target_embedding: List[float],
        limit: int = 40,
    ) -> List[MaterialSearchResultDTO]:
        queryset = (
            Material.objects.exclude(estado=MaterialStatus.DEPRECATED)
            .exclude(embedding__isnull=True)
            .annotate(
                distance=CosineDistance("embedding", target_embedding)
            )
            .order_by("distance")[:limit]
        )

        return [
            MaterialSearchResultDTO(
                id=material.id,
                codigo=material.codigo,
                texto_breve=material.texto_breve,
                texto_largo=material.texto_largo or "",
                unidad=material.unidad,
                categoria_id=material.categoria_id,
                estado=material.estado,
                atributos=material.atributos or {},
                score_similitud=round(
                    max(
                        0.0,
                        1.0 - float(getattr(material, "distance", 0.0)),
                    ),
                    4,
                ),
            )
            for material in queryset
        ]

    @staticmethod
    def _extract_priority_tokens(
        normalized_text: str,
        max_tokens: int = 20,
    ) -> List[str]:
        """
        Extrae tokens técnicos conservando las fracciones.

        Ejemplos:
            3/4 -> 3/4
            1/2 -> 1/2
            A105 -> A105
            3000# -> 3000
        """
        raw_tokens = _TOKEN_RE.findall((normalized_text or "").upper())

        unique_tokens = list(dict.fromkeys(raw_tokens))

        with_digits = [
            token
            for token in unique_tokens
            if any(character.isdigit() for character in token)
        ]

        alpha_only = [
            token
            for token in unique_tokens
            if not any(character.isdigit() for character in token)
        ]

        prioritized = with_digits + alpha_only

        return prioritized[:max_tokens]

    @staticmethod
    def _extract_codigo_l(text: str) -> Optional[str]:
        match = re.search(
            r"\bL-\d+-[A-Z0-9]+\b",
            (text or "").upper(),
        )
        return match.group(0) if match else None

    @staticmethod
    def _apply_canonical_filters(
        queryset,
        canonical_filters: Optional[Dict[str, str]] = None,
    ):
        """
        Aplica filtros canónicos almacenados en el JSONField atributos.

        Se admiten ambas representaciones:
            atributo_canon: valor
            atributo: valor
        """
        if not canonical_filters:
            return queryset

        for key, canonical_value in canonical_filters.items():
            if canonical_value is None or str(canonical_value).strip() == "":
                continue

            value = str(canonical_value).strip()

            queryset = queryset.filter(
                Q(atributos__contains={f"{key}_canon": value})
                | Q(atributos__contains={key: value})
            )

        return queryset

    @staticmethod
    def _apply_scope_filters(
        qs,
        centro_filter: Optional[str] = None,
        almacen_filter: Optional[str] = None,
        incluir_sin_almacen: bool = True,
    ):
        """
        Aplica los filtros operativos existentes en Material.atributos.

        centro_filter:
            atributos["centro_costos"]

        almacen_filter:
            atributos["numero_almacen"]
        """
        if centro_filter and centro_filter.strip():
            qs = qs.filter(
                atributos__centro_costos__iexact=centro_filter.strip()
            )

        if almacen_filter and almacen_filter.strip():
            almacen_query = Q(
                atributos__numero_almacen__iexact=almacen_filter.strip()
            )

            if incluir_sin_almacen:
                almacen_query |= (
                    ~Q(atributos__has_key="numero_almacen")
                    | Q(atributos__numero_almacen__isnull=True)
                    | Q(atributos__numero_almacen="")
                )

            qs = qs.filter(almacen_query)

        return qs

    @staticmethod
    def _rank_lexical_queryset(
        queryset,
        search_query: SearchQuery,
        limit: int,
    ) -> List[Material]:
        if search_query is None:
            return []

        return list(
            queryset.filter(search_vector=search_query)
            .annotate(
                lexical_rank=SearchRank(
                    "search_vector",
                    search_query,
                )
            )
            .order_by("-lexical_rank")[:limit]
        )

    def _lexical_rank(
        self,
        queryset,
        normalized_text: str,
        limit: int,
    ) -> List[Material]:
        """
        Ejecuta búsqueda estricta y luego búsqueda amplia.

        Los resultados estrictos conservan prioridad. La búsqueda amplia
        completa el conjunto sin duplicar materiales.
        """
        strict_query, broad_query = _build_technical_search_queries(
            normalized_text
        )

        if strict_query is None and broad_query is None:
            return []

        exact_code = (normalized_text or "").strip().upper()

        exact_code_query = Q()
        if exact_code:
            exact_code_query = Q(codigo__iexact=exact_code)

        strict_results: List[Material] = []

        if strict_query is not None:
            strict_results = list(
                queryset.filter(
                    Q(search_vector=strict_query) | exact_code_query
                )
                .annotate(
                    lexical_rank=SearchRank(
                        "search_vector",
                        strict_query,
                    )
                )
                .order_by("-lexical_rank")[:limit]
            )
        elif exact_code:
            strict_results = list(
                queryset.filter(codigo__iexact=exact_code)[:limit]
            )

        results = list(strict_results)
        seen_ids = {material.id for material in results}

        if len(results) < limit and broad_query is not None:
            broad_results = self._rank_lexical_queryset(
                queryset,
                broad_query,
                limit,
            )

            for material in broad_results:
                if material.id in seen_ids:
                    continue

                results.append(material)
                seen_ids.add(material.id)

                if len(results) >= limit:
                    break

        return results[:limit]

    def retrieve_candidates_for_llm(
        self,
        normalized_text: str,
        canonical_filters: Optional[Dict[str, str]] = None,
        limit: int = 20,
        min_candidates: int = 3,
        centro_filter: Optional[str] = None,
        almacen_filter: Optional[str] = None,
        incluir_sin_almacen: bool = True,
    ) -> Tuple[List[MaterialDTO], bool, bool]:

        base_qs = self._apply_scope_filters(
            Material.objects.exclude(
                estado=MaterialStatus.DEPRECATED
            ),
            centro_filter=centro_filter,
            almacen_filter=almacen_filter,
            incluir_sin_almacen=incluir_sin_almacen,
        )

        filter_used = bool(canonical_filters)
        fallback_used = False

        if filter_used:
            scoped_qs = self._apply_canonical_filters(
                base_qs,
                canonical_filters,
            )

            rows = self._lexical_rank(
                scoped_qs,
                normalized_text,
                limit,
            )

            # Si los filtros canónicos encuentran materiales, pero no hay
            # suficientes coincidencias léxicas, completar únicamente con
            # materiales que respeten esos filtros.
            if len(rows) < min_candidates:
                existing_ids = {material.id for material in rows}

                scoped_remaining = list(
                    scoped_qs.exclude(id__in=existing_ids)[:limit]
                )

                for material in scoped_remaining:
                    rows.append(material)
                    existing_ids.add(material.id)

                    if len(rows) >= limit:
                        break

            # Si el subconjunto canónico no alcanza el mínimo, se amplía
            # al ámbito operativo. Esta ampliación queda identificada
            # mediante fallback_used.
            if len(rows) < min_candidates:
                fallback_used = True

                global_rows = self._lexical_rank(
                    base_qs,
                    normalized_text,
                    limit,
                )

                seen_ids = {material.id for material in rows}

                for material in global_rows:
                    if material.id in seen_ids:
                        continue

                    rows.append(material)
                    seen_ids.add(material.id)

                    if len(rows) >= limit:
                        break

        else:
            rows = self._lexical_rank(
                base_qs,
                normalized_text,
                limit,
            )

        dtos = [
            MaterialDTO(
                id=material.id,
                codigo=material.codigo,
                texto_breve=material.texto_breve,
                texto_largo=material.texto_largo or "",
                texto_normalizado=material.texto_normalizado,
                unidad=material.unidad,
                categoria_id=material.categoria_id,
                estado=material.estado,
                atributos=material.atributos or {},
            )
            for material in rows[:limit]
        ]

        return dtos, filter_used, fallback_used

    def find_hybrid_candidates(
        self,
        normalized_text: str,
        target_embedding: List[float],
        limit: int = 40,
        rrf_k: int = 60,
        canonical_filters: Optional[Dict[str, str]] = None,
        min_scoped_candidates: int = 1,
        centro_filter: Optional[str] = None,
        almacen_filter: Optional[str] = None,
        incluir_sin_almacen: bool = True,
    ) -> tuple[List[MaterialSearchResultDTO], bool, bool]:

        base_qs = self._apply_scope_filters(
            Material.objects.exclude(
                estado=MaterialStatus.DEPRECATED
            ),
            centro_filter=centro_filter,
            almacen_filter=almacen_filter,
            incluir_sin_almacen=incluir_sin_almacen,
        )

        if canonical_filters:
            scoped_qs = self._apply_canonical_filters(
                base_qs,
                canonical_filters,
            )

            scoped_results = self._run_hybrid_rrf(
                scoped_qs,
                normalized_text,
                target_embedding,
                limit,
                rrf_k,
            )

            if len(scoped_results) >= min_scoped_candidates:
                return scoped_results, True, False

            # Ampliación controlada al ámbito operativo cuando el
            # subconjunto canónico no devuelve suficientes candidatos.
            global_results = self._run_hybrid_rrf(
                base_qs,
                normalized_text,
                target_embedding,
                limit,
                rrf_k,
            )

            return global_results, True, True

        results = self._run_hybrid_rrf(
            base_qs,
            normalized_text,
            target_embedding,
            limit,
            rrf_k,
        )

        return results, False, False

    def _run_hybrid_rrf(
        self,
        base_qs,
        normalized_text: str,
        target_embedding: List[float],
        limit: int,
        rrf_k: int,
    ) -> List[MaterialSearchResultDTO]:

        vector_qs = list(
            base_qs.exclude(embedding__isnull=True)
            .annotate(
                distance=CosineDistance(
                    "embedding",
                    target_embedding,
                )
            )
            .order_by("distance")[:limit]
        )

        strict_query, broad_query = _build_technical_search_queries(
            normalized_text
        )

        strict_lexical_qs: List[Material] = []
        broad_lexical_qs: List[Material] = []

        exact_code = (normalized_text or "").strip().upper()

        if strict_query is not None:
            strict_lexical_qs = list(
                base_qs.filter(
                    Q(search_vector=strict_query)
                    | Q(codigo__iexact=exact_code)
                )
                .annotate(
                    lexical_rank=SearchRank(
                        "search_vector",
                        strict_query,
                    )
                )
                .order_by("-lexical_rank")[:limit]
            )
        elif exact_code:
            strict_lexical_qs = list(
                base_qs.filter(codigo__iexact=exact_code)[:limit]
            )

        if broad_query is not None:
            broad_lexical_qs = self._rank_lexical_queryset(
                base_qs,
                broad_query,
                limit,
            )

        rrf_scores: Dict[int, float] = {}
        cosine_sim_map: Dict[int, float] = {}
        material_map: Dict[int, Material] = {}

        # Recuperación vectorial.
        for rank_idx, material in enumerate(vector_qs, start=1):
            material_map[material.id] = material

            similarity = max(
                0.0,
                1.0 - float(getattr(material, "distance", 0.0)),
            )

            cosine_sim_map[material.id] = similarity

            rrf_scores[material.id] = (
                rrf_scores.get(material.id, 0.0)
                + 1.0 / (rrf_k + rank_idx)
            )

        # Recuperación léxica estricta: recibe un peso adicional moderado.
        for rank_idx, material in enumerate(
            strict_lexical_qs,
            start=1,
        ):
            material_map[material.id] = material

            exact_boost = (
                0.05
                if material.codigo.upper() == exact_code
                else 0.0
            )

            rrf_scores[material.id] = (
                rrf_scores.get(material.id, 0.0)
                + 1.5 / (rrf_k + rank_idx)
                + exact_boost
            )

        # Recuperación léxica amplia: completa coincidencias parciales.
        for rank_idx, material in enumerate(
            broad_lexical_qs,
            start=1,
        ):
            material_map[material.id] = material

            rrf_scores[material.id] = (
                rrf_scores.get(material.id, 0.0)
                + 1.0 / (rrf_k + rank_idx)
            )

        ordered_ids = sorted(
            rrf_scores.keys(),
            key=lambda material_id: rrf_scores[material_id],
            reverse=True,
        )[:limit]

        max_possible_rrf = 3.5 / (rrf_k + 1)

        return [
            MaterialSearchResultDTO(
                id=material_map[material_id].id,
                codigo=material_map[material_id].codigo,
                texto_breve=material_map[material_id].texto_breve,
                texto_largo=material_map[material_id].texto_largo or "",
                unidad=material_map[material_id].unidad,
                categoria_id=material_map[material_id].categoria_id,
                estado=material_map[material_id].estado,
                atributos=material_map[material_id].atributos or {},
                score_similitud=round(
                    cosine_sim_map.get(
                        material_id,
                        min(
                            1.0,
                            rrf_scores[material_id] / max_possible_rrf,
                        ),
                    ),
                    4,
                ),
            )
            for material_id in ordered_ids
        ]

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
            clean_query = query.strip()

            qs = qs.filter(
                Q(codigo__icontains=clean_query)
                | Q(texto_breve__icontains=clean_query)
                | Q(texto_largo__icontains=clean_query)
                | Q(texto_normalizado__icontains=clean_query)
            )

        if categoria_id is not None:
            qs = qs.filter(categoria_id=categoria_id)

        if estado:
            qs = qs.filter(estado=estado.upper())

        total = qs.count()

        items = [
            MaterialDTO(
                id=material.id,
                codigo=material.codigo,
                texto_breve=material.texto_breve,
                texto_largo=material.texto_largo or "",
                texto_normalizado=material.texto_normalizado,
                unidad=material.unidad,
                categoria_id=material.categoria_id,
                estado=material.estado,
                atributos=material.atributos or {},
            )
            for material in qs[offset:offset + limit]
        ]

        return total, items

    def get_uncategorized_materials(self) -> List[Material]:
        return list(
            Material.objects.filter(categoria_id__isnull=True)
            .exclude(estado=MaterialStatus.DEPRECATED)
            .exclude(embedding__isnull=True)
        )

    def get_texts_by_ids(
        self,
        material_ids: List[int],
    ) -> Dict[int, str]:
        rows = Material.objects.filter(
            id__in=material_ids
        ).values_list("id", "texto_breve")

        return {
            material_id: text
            for material_id, text in rows
        }

    def get_catalog_stats(self) -> Dict[str, int]:
        total = Material.objects.count()

        with_attributes = Material.objects.exclude(
            atributos={}
        ).count()

        drafts = Material.objects.filter(
            estado=MaterialStatus.DRAFT
        ).count()

        return {
            "total_materiales": total,
            "materiales_con_atributos": with_attributes,
            "materiales_draft": drafts,
        }

    def resolve_codes_to_ids(
        self,
        codigos: List[str],
    ) -> Dict[str, int]:

        clean_codes = list({
            code.upper().strip()
            for code in codigos
            if code and code.strip()
        })

        if not clean_codes:
            return {}

        rows = Material.objects.filter(
            codigo__in=clean_codes
        ).values_list("codigo", "id")

        return {
            codigo: material_id
            for codigo, material_id in rows
        }

    def get_material_categories_and_peers(
        self,
        material_ids: List[int],
    ) -> Dict[int, Dict[str, object]]:

        if not material_ids:
            return {}

        target_rows = list(
            Material.objects.filter(
                id__in=material_ids
            ).values_list("id", "categoria_id")
        )

        category_ids = list({
            category_id
            for _, category_id in target_rows
            if category_id is not None
        })

        peers_by_category: Dict[int, List[int]] = {}

        if category_ids:
            peer_rows = Material.objects.filter(
                categoria_id__in=category_ids
            ).values_list("id", "categoria_id")

            for material_id, category_id in peer_rows:
                peers_by_category.setdefault(
                    category_id,
                    [],
                ).append(material_id)

        result: Dict[int, Dict[str, object]] = {}

        for material_id, category_id in target_rows:
            result[material_id] = {
                "categoria_id": category_id,
                "peer_ids": (
                    peers_by_category.get(category_id, [])
                    if category_id is not None
                    else []
                ),
            }

        return result

    def get_by_id(
        self,
        material_id: int,
    ) -> Optional[MaterialDTO]:

        try:
            material = Material.objects.get(id=material_id)
        except Material.DoesNotExist:
            return None

        return MaterialDTO(
            id=material.id,
            codigo=material.codigo,
            texto_breve=material.texto_breve,
            texto_largo=material.texto_largo or "",
            texto_normalizado=material.texto_normalizado,
            unidad=material.unidad,
            categoria_id=material.categoria_id,
            estado=material.estado,
            atributos=material.atributos or {},
        )

    def get_long_texts_by_ids(
        self,
        material_ids: List[int],
    ) -> Dict[int, str]:

        if not material_ids:
            return {}

        rows = Material.objects.filter(
            id__in=material_ids
        ).values_list("id", "texto_largo")

        return {
            material_id: text or ""
            for material_id, text in rows
        }
