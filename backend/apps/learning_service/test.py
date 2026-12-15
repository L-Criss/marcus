# backend/apps/learning_service/tests.py
from django.test import TestCase
from .repositories import LearningRepository
from .selectors import LearningSelector
from .services import LearningService
from .dtos import FeedbackSubmitDTO

class ActiveLearningTestCase(TestCase):
    def setUp(self):
        self.repo = LearningRepository()
        self.selector = LearningSelector()
        self.service = LearningService(self.repo, self.selector)

    def test_debe_identificar_y_compilar_hard_negatives(self):
        # El usuario ingresa una query, la IA sugirió el Material 500, pero el humano eligió el 600
        dto_error_ia = FeedbackSubmitDTO(
            query_texto="VALVULA DE BOLA 2 INCH",
            categoria_sugerida="VALVULA",
            atributos_sugeridos={"diametro": "2 INCH"},
            material_sugerido_id=500,
            material_seleccionado_id=600  # Corrección manual del usuario
        )
        
        self.repo.save_feedback(dto_error_ia)
        
        # Ejecutar la compilación del dataset por Active Learning
        result_summary = self.service.compile_reranker_dataset(version="v_test_01")
        
        # Validaciones del pipeline científico de datos
        self.assertEqual(result_summary.total_ejemplos, 1)
        self.assertEqual(result_summary.version, "v_test_01")