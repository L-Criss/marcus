# backend/tests/test_integration_flows.py
from datetime import date
from decimal import Decimal
import pytest

from apps.knowledge_service.repositories import KnowledgeRepository
from apps.knowledge_service.selectors import KnowledgeSelector
from apps.knowledge_service.services import KnowledgeService
from apps.knowledge_service.dtos import CategoryCreateDTO

from apps.catalog_service.repositories import MaterialRepository
from apps.catalog_service.selectors import MaterialSelector
from apps.catalog_service.services import CatalogService
from apps.catalog_service.dtos import MaterialCreateDTO

from apps.pricing_service.selectors import PricingSelector
from apps.pricing_service.services import PricingService
from apps.pricing_service.dtos import PurchaseByCodeCreateDTO

from apps.intelligence_service.services.intelligence_orchestrator import IntelligenceOrchestrator
from apps.intelligence_service.dtos import PipelineInputDTO

from apps.learning_service.repositories import LearningRepository
from apps.learning_service.selectors import LearningSelector
from apps.learning_service.services import LearningService
from apps.learning_service.dtos import FeedbackSubmitDTO

from tests.fakes import FakeEmbeddingService, FakeLLMService, FakeNERService, FakeRerankerService


@pytest.mark.django_db
def test_partial_purchase_history_does_not_penalize_new_material():
    kn_repo = KnowledgeRepository()
    kn_sel = KnowledgeSelector()
    kn_svc = KnowledgeService(kn_repo, kn_sel)

    cat = kn_repo.create_category(CategoryCreateDTO(nombre="VALVULAS", schema_atributos={"campos": ["diametro"]}))

    fake_emb = FakeEmbeddingService()
    orchestrator = IntelligenceOrchestrator(
        llm_service=FakeLLMService(),
        embedding_service=fake_emb,
        ner_service=FakeNERService(),
        reranker_service=FakeRerankerService(),
        knowledge_service=kn_svc,
        material_selector=MaterialSelector(),
        pricing_service=PricingService(selector=PricingSelector()),
    )

    cat_svc = CatalogService(MaterialRepository(), kn_svc, orchestrator)

    # Material antiguo con compras
    cat_svc.register_material(
        MaterialCreateDTO(
            codigo="MAT-OLD-01",
            texto_breve="VALVULA COMPUERTA 3 INCH CLASS 150",
            unidad="UND",
            categoria_id=cat.id,
        )
    )
    # Material nuevo sin compras previas (coincidencia exacta con la consulta)
    mat_new = cat_svc.register_material(
        MaterialCreateDTO(
            codigo="MAT-NEW-01",
            texto_breve="VALVULA BOLA 2 INCH CLASS 150",
            unidad="UND",
            categoria_id=cat.id,
        )
    )

    pricing_svc = PricingService(selector=PricingSelector())
    upload_summary = pricing_svc.ingest_purchases_by_code(
        [
            PurchaseByCodeCreateDTO(
                codigo_material="MAT-OLD-01",
                proveedor="ACME INDUSTRIAL",
                precio_unitario=Decimal("250.00"),
                fecha=date(2026, 10, 15),
            ),
            PurchaseByCodeCreateDTO(
                codigo_material="CODIGO-INEXISTENTE",
                proveedor="OTRO",
                precio_unitario=Decimal("100.00"),
                fecha=date(2026, 10, 15),
            ),
        ]
    )

    assert upload_summary.total_insertados == 1
    assert upload_summary.codigos_no_encontrados == ["CODIGO-INEXISTENTE"]

    # Consultar el material nuevo: debe quedar Top-1 aunque no tenga historial de compras
    res = orchestrator.process_bom_description(
        PipelineInputDTO(raw_description='VALVULA BOLA 2" CL150', limit=5)
    )

    assert len(res.resultados) >= 1
    top_candidate = res.resultados[0]
    assert top_candidate.codigo == mat_new.codigo
    assert top_candidate.pricing_info["estado_historial"] == "NO_PURCHASE_HISTORY"
    assert top_candidate.pricing_info["referencia_familia"]["precio_mediano_familia"] == "250.00"


@pytest.mark.django_db
def test_specialist_decision_creates_draft_material_and_compiles_dataset():
    kn_repo = KnowledgeRepository()
    kn_sel = KnowledgeSelector()
    kn_svc = KnowledgeService(kn_repo, kn_sel)

    orchestrator = IntelligenceOrchestrator(
        llm_service=FakeLLMService(),
        embedding_service=FakeEmbeddingService(),
        ner_service=FakeNERService(),
        reranker_service=FakeRerankerService(),
        knowledge_service=kn_svc,
        material_selector=MaterialSelector(),
    )
    cat_svc = CatalogService(MaterialRepository(), kn_svc, orchestrator)

    wrong_mat = cat_svc.register_material(
        MaterialCreateDTO(
            codigo="MAT-WRONG-01",
            texto_breve="CODO 90 GRADOS PVC 1 INCH",
            unidad="UND",
        )
    )

    learn_svc = LearningService(LearningRepository(), LearningSelector())
    decision = learn_svc.record_specialist_decision(
        FeedbackSubmitDTO(
            query_texto="MANOMETRO GLICERINA 0-100 PSI 1/4 NPT",
            categoria_sugerida="GENERAL",
            material_sugerido_id=wrong_mat.id,
            crear_nuevo_material=True,
            nuevo_codigo_provisional="MAT-DRAFT-999",
            nueva_unidad="UND",
        )
    )

    assert decision["tipo_resolucion"] == "NEW_MATERIAL"

    # Verificar que se creó en el maestro como DRAFT
    created_drafts = MaterialSelector().search_catalog(query="MAT-DRAFT-999", estado="DRAFT")
    assert len(created_drafts) == 1

    # Verificar que el dataset JSONL se compila con textos reales
    summary = learn_svc.compile_reranker_dataset(version="v1.0.0-test")
    assert summary.total_ejemplos == 1