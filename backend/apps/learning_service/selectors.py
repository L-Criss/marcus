# backend/apps/learning_service/selectors.py
from typing import List, Dict, Any
from .models import UserFeedback

class LearningSelector:
    def get_hard_negatives_for_reranker(self) -> List[Dict[str, Any]]:
        """Extrae pares de Query-Pasaje fallidos para entrenar el Cross-Encoder."""
        queryset = UserFeedback.objects.filter(es_correcto=False)
        
        samples = []
        for fb in queryset:
            samples.append({
                "query": fb.query_texto,
                "positive": fb.material_seleccionado_id,  # El que el humano dijo que era el real
                "negative": fb.material_sugerido_id       # El falso positivo de la IA
            })
        return samples