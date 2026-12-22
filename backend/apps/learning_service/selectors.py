# backend/apps/learning_service/selectors.py
from typing import List, Dict, Any
from .models import UserFeedback


class LearningSelector:
    def get_hard_negatives_for_reranker(self) -> List[Dict[str, Any]]:
        """Extrae pares reales Query / Positivo / Hard-Negative para entrenar BGE-Reranker."""
        queryset = UserFeedback.objects.filter(es_correcto=False).exclude(texto_positivo="").exclude(texto_negativo="")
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
        precision_top1 = round((aceptados / total * 100), 2) if total > 0 else 0.0
        return {
            "total_decisiones_auditadas": total,
            "aceptaciones_directas": aceptados,
            "precision_top1_porcentaje": precision_top1,
        }