# backend/apps/business_rules_service/services.py
import re
from typing import Any, Dict, List, Optional, Tuple
from shared.interfaces import NERServiceInterface
from .dtos import BusinessRuleDTO


def canonicalize_rule_value(value: Optional[str]) -> str:
    """
    Convierte un valor de regla a su clave canónica eliminando separadores (-, _, /, espacios).
    Ejemplos:
      'L-343-H2'  -> 'L343H2'
      'L 343 H2'  -> 'L343H2'
      'L-343'     -> 'L343'   (distinto de L343H2)
      'L-343-H2S' -> 'L343H2S' (distinto de L343H2)
    """
    if not value:
        return ""
    return re.sub(r"[\s\-_/:]+", "", str(value).upper().strip())


class BusinessRuleMatcherService:
    """
    Extrae valores de reglas de negocio (tanto desde el texto del BOM como desde el Master)
    combinando:
      1. Valor explícito de columna Excel (si vino)
      2. Regex opcional de la regla
      3. Inferencia NER con GLiNER usando `descripcion_ia` (si está disponible)
    Luego compara claves canónicas en ambos lados.
    """

    def __init__(self, ner_service: Optional[NERServiceInterface] = None):
        self.ner_service = ner_service

    def extract_value_for_rule(
        self,
        rule: BusinessRuleDTO,
        text: str,
        attrs: Optional[Dict[str, Any]] = None,
        use_ner: bool = True,
    ) -> Optional[str]:
        # 1. Buscar en atributos estructurados (ej. columna Excel o JSON del catálogo)
        if attrs:
            for key in (rule.clave_columna, rule.clave_columna.lower(), rule.clave_columna.upper()):
                val = attrs.get(key)
                if val is not None and str(val).strip():
                    return str(val).strip()

        if not text:
            return None

        # 2. Intentar regex opcional de la regla
        if rule.patron_regex_opcional:
            try:
                match = re.search(rule.patron_regex_opcional, text, re.IGNORECASE)
                if match:
                    return (match.group(1) if match.groups() else match.group(0)).strip()
            except re.error:
                pass

        # 3. Inferencia con GLiNER si la regla tiene descripción IA y el servicio está activo
        if use_ner and self.ner_service and rule.descripcion_ia:
            try:
                entities = self.ner_service.extract_entities(text, [rule.descripcion_ia])
                if entities:
                    best = max(entities, key=lambda e: float(e.get("score", 0.0)))
                    val = str(best.get("text", "")).strip()
                    if val:
                        return val
            except Exception:
                pass

        return None

    def extract_query_rule_values(
        self,
        rules: List[BusinessRuleDTO],
        query_text: str,
        query_attrs: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, str]:
        """Devuelve {clave_columna: valor_canonico} para las reglas presentes en el BOM."""
        result: Dict[str, str] = {}
        for rule in rules:
            raw_val = self.extract_value_for_rule(rule, query_text, query_attrs, use_ner=True)
            canon = canonicalize_rule_value(raw_val)
            if canon:
                result[rule.clave_columna] = canon
        return result

    def filter_candidates_by_rules(
        self,
        rules: List[BusinessRuleDTO],
        query_rule_values: Dict[str, str],
        candidates: List[Any],
        min_candidates: int = 1,
    ) -> Tuple[List[Any], bool, List[str]]:
        """
        Filtra candidatos comparando claves canónicas en AMBOS lados.
        Retorna (candidatos_filtrados, fallback_sin_reglas, reglas_aplicadas).
        """
        if not rules or not query_rule_values or not candidates:
            return candidates, False, []

        applied_keys = list(query_rule_values.keys())
        matched: List[Any] = []

        for cand in candidates:
            cand_text = f"{getattr(cand, 'texto_breve', '')} {getattr(cand, 'texto_largo', '') or ''}"
            cand_attrs = getattr(cand, "atributos", None) or {}
            passes_all = True

            for rule in rules:
                target_canon = query_rule_values.get(rule.clave_columna)
                if not target_canon:
                    continue

                # Extraer desde el candidato (sin llamar a GLiNER por cada uno para mantener velocidad)
                cand_raw = self.extract_value_for_rule(rule, cand_text, cand_attrs, use_ner=False)
                cand_canon = canonicalize_rule_value(cand_raw)

                if rule.modo_coincidencia == "CONTAINS":
                    # Comparar contra el texto completo canonizado del candidato
                    cand_full_canon = canonicalize_rule_value(cand_text)
                    if target_canon not in cand_full_canon:
                        passes_all = False
                        break
                else:
                    # EXACT_CANONICAL: si el candidato tiene código, debe coincidir exactamente
                    if cand_canon:
                        if cand_canon != target_canon:
                            passes_all = False
                            break
                    else:
                        # Si no se pudo extraer como campo aislado, verificar como token exacto en texto
                        if not self._matches_exact_token_ignoring_separators(target_canon, cand_text):
                            passes_all = False
                            break

            if passes_all:
                matched.append(cand)

        if len(matched) >= min_candidates:
            return matched, False, applied_keys

        # Fallback automático: devolver todos los candidatos sin aplicar las reglas
        return candidates, True, applied_keys

    @staticmethod
    def _matches_exact_token_ignoring_separators(target_canon: str, text: str) -> bool:
        """
        Verifica si `target_canon` aparece en `text` permitiendo guiones/espacios
        pero evitando coincidir 'L343' dentro de 'L343H2' o 'L343H2' dentro de 'L343H2S'.
        """
        if not target_canon or not text:
            return False
        pattern = r"(?<![A-Z0-9])" + r"[\s\-_/]*".join(re.escape(ch) for ch in target_canon) + r"(?![A-Z0-9])"
        return bool(re.search(pattern, text.upper()))