# backend/apps/intelligence_service/services/context_builder.py
from typing import Dict, List, Optional
from apps.business_rules_service.selectors import BusinessRuleSelector
from apps.knowledge_service.selectors import KnowledgeSelector


class TenantContextBuilder:
    """
    Construye contexto de negocio estructurado (reglas, categorías y sinónimos)
    para inyectar en los prompts de Qwen o en las etiquetas de GLiNER.
    No requiere fine-tuning y es reversible de forma instantánea.
    """

    def __init__(
        self,
        rule_selector: Optional[BusinessRuleSelector] = None,
        knowledge_selector: Optional[KnowledgeSelector] = None,
    ):
        self.rule_selector = rule_selector or BusinessRuleSelector()
        self.knowledge_selector = knowledge_selector or KnowledgeSelector()

    def build_llm_context(
        self,
        canonical_filters: Optional[Dict[str, str]] = None,
        max_synonyms: int = 30,
    ) -> str:
        rules = self.rule_selector.list_rules(only_active=True)
        categories = self.knowledge_selector.list_all_categories()
        synonyms = self.knowledge_selector.get_all_synonyms_mapping()

        blocks: List[str] = [
            "CONTEXTO TÉCNICO DE LA EMPRESA (úsalos como criterios de evaluación estrictos):"
        ]

        if rules:
            rules_lines = [
                f"- {r.nombre} (clave={r.clave_columna}, modo={r.modo_coincidencia}): {r.descripcion_ia}"
                for r in rules
            ]
            blocks.append("Reglas de negocio activas:\n" + "\n".join(rules_lines))

        if canonical_filters:
            filters_str = ", ".join(f"{k}={v}" for k, v in canonical_filters.items())
            blocks.append(f"Atributos canónicos detectados en la consulta: {filters_str}")

        if categories:
            cat_names = ", ".join(c.nombre for c in categories[:40])
            blocks.append(f"Categorías válidas del catálogo: {cat_names}")

        if synonyms:
            syn_items = list(synonyms.items())[:max_synonyms]
            syn_str = ", ".join(f"{k}->{v}" for k, v in syn_items)
            blocks.append(f"Sinónimos técnicos conocidos: {syn_str}")

        return "\n\n".join(blocks)