# backend/apps/learning_service/repositories.py
from typing import Optional
from .models import UserFeedback, ResolutionType
from .dtos import FeedbackSubmitDTO


class LearningRepository:
    def save_feedback(
        self,
        dto: FeedbackSubmitDTO,
        texto_positivo: str = "",
        texto_negativo: str = "",
        resolved_selected_id: Optional[int] = None,
    ) -> UserFeedback:
        final_selected_id = resolved_selected_id or dto.material_seleccionado_id

        if dto.crear_nuevo_material:
            resolution = ResolutionType.NEW_MATERIAL
            es_correcto = False
        elif dto.material_sugerido_id == final_selected_id and not dto.atributos_corregidos:
            resolution = ResolutionType.ACCEPTED
            es_correcto = True
        else:
            resolution = ResolutionType.CORRECTED
            es_correcto = False

        return UserFeedback.objects.create(
            matching_item_id=dto.matching_item_id,
            query_texto=dto.query_texto,
            categoria_sugerida=dto.categoria_sugerida,
            atributos_sugeridos=dto.atributos_sugeridos,
            atributos_corregidos=dto.atributos_corregidos,
            material_sugerido_id=dto.material_sugerido_id,
            material_seleccionado_id=final_selected_id,
            texto_positivo=texto_positivo,
            texto_negativo=texto_negativo,
            tipo_resolucion=resolution,
            es_correcto=es_correcto,
        )