# backend/apps/analytics_service/selectors.py
from apps.catalog_service.selectors import MaterialSelector
from apps.pricing_service.selectors import PricingSelector
from apps.knowledge_service.selectors import KnowledgeSelector
from apps.learning_service.selectors import LearningSelector
from typing import List, Dict, Any
#from .models import UserFeedback, ResolutionType


class AnalyticsSelector:
    def __init__(self):
        self.catalog_selector = MaterialSelector()
        self.pricing_selector = PricingSelector()
        self.knowledge_selector = KnowledgeSelector()
        self.learning_selector = LearningSelector()

    def get_global_dashboard_metrics(self) -> dict:
        cat_stats = self.catalog_selector.get_catalog_stats()
        price_stats = self.pricing_selector.get_pricing_coverage_stats()
        learn_stats = self.learning_selector.get_precision_metrics()
        total_categorias = len(self.knowledge_selector.list_all_categories())

        total_mat = cat_stats["total_materiales"]
        dqi = (cat_stats["materiales_con_atributos"] / total_mat * 100) if total_mat > 0 else 0.0
        cobertura_precios = (
            (price_stats["materiales_con_historial"] / total_mat * 100) if total_mat > 0 else 0.0
        )

        return {
            "catalog_summary": {
                "total_materiales_registrados": total_mat,
                "materiales_borrador_pendientes": cat_stats["materiales_draft"],
                "total_categorias_activas": total_categorias,
                "data_quality_index": round(dqi, 2),
            },
            "pricing_coverage": {
                "total_transacciones_procesadas": price_stats["total_transacciones"],
                "materiales_con_historial_compras": price_stats["materiales_con_historial"],
                "cobertura_historial_porcentaje": round(cobertura_precios, 2),
            },
            "matching_quality": learn_stats,
        }

'''
class LearningSelector:
    def get_hard_negatives_for_reranker(self) -> List[Dict[str, Any]]:
        """Extrae pares reales Query / Positivo / Hard-Negative para entrenar BGE-Reranker."""
        queryset = (
            UserFeedback.objects.filter(es_correcto=False)
            .exclude(texto_positivo="")
            .exclude(texto_negativo="")
        )
        return [
            {
                "query": fb.query_texto,
                "positive": fb.texto_positivo,
                "negative": fb.texto_negativo,
            }
            for fb in queryset
        ]

    def get_precision_metrics(self) -> Dict[str, Any]:
        """Puerto de lectura de métricas reales de precisión para analytics_service."""
        total = UserFeedback.objects.count()
        aceptados = UserFeedback.objects.filter(es_correcto=True).count()
        nuevos = UserFeedback.objects.filter(tipo_resolucion=ResolutionType.NEW_MATERIAL).count()
        precision_top1 = round((aceptados / total * 100), 2) if total > 0 else 0.0
        return {
            "total_decisiones_auditadas": total,
            "aceptaciones_directas": aceptados,
            "derivados_nuevo_material": nuevos,
            "precision_top1_porcentaje": precision_top1,
        }
        '''