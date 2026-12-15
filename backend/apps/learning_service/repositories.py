# backend/apps/learning_service/repositories.py
from .models import UserFeedback, FineTuningDataset
from .dtos import FeedbackSubmitDTO

class LearningRepository:
    def save_feedback(self, dto: FeedbackSubmitDTO) -> UserFeedback:
        # Determinamos de forma automática si el usuario aceptó la sugerencia de la IA o la corrigió
        es_correcto = (dto.material_sugerido_id == dto.material_seleccionado_id) and (dto.atributos_corregidos is None)
        
        return UserFeedback.objects.create(
            query_texto=dto.query_texto,
            categoria_sugerida=dto.categoria_sugerida,
            atributos_sugeridos=dto.atributos_sugeridos,
            atributos_corregidos=dto.atributos_corregidos,
            material_sugerido_id=dto.material_sugerido_id,
            material_seleccionado_id=dto.material_seleccionado_id,
            es_correcto=es_correcto
        )