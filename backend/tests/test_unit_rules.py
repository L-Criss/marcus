# backend/tests/test_unit_rules.py
from unittest.mock import MagicMock
from apps.knowledge_service.services import KnowledgeService
from apps.intelligence_service.pipelines.stages import RerankingPipeline
from apps.catalog_service.dtos import MaterialSearchResultDTO
from tests.fakes import FakeRerankerService


def test_knowledge_normalizes_industrial_units():
    mock_repo = MagicMock()
    mock_selector = MagicMock()
    mock_selector.get_all_synonyms_mapping.return_value = {"valv": "valvula"}

    service = KnowledgeService(repository=mock_repo, selector=mock_selector)
    normalized = service.normalize_units('valv bola 2" cl150 sw ss')

    assert normalized == "VALVULA BOLA 2 INCH CLASS 150 SOCKETWELD STAINLESS STEEL"


def test_reranking_rejects_incompatible_dimensions_and_units():
    reranker = RerankingPipeline(reranker_service=FakeRerankerService())

    candidates = [
        MaterialSearchResultDTO(
            id=1,
            codigo="MAT-001",
            texto_breve="VALVULA BOLA 4 INCH CLASS 150",
            unidad="UND",
            categoria_id=1,
            estado="ACTIVE",
            atributos={"diametro": "4 INCH", "presion": "CLASS 150"},
            score_similitud=0.96,  # Alta similitud textual, pero diámetro incompatible
        ),
        MaterialSearchResultDTO(
            id=2,
            codigo="MAT-002",
            texto_breve="VALVULA BOLA 2 INCH CLASS 150",
            unidad="UND",
            categoria_id=1,
            estado="ACTIVE",
            atributos={"diametro": "2 INCH", "presion": "CLASS 150"},
            score_similitud=0.89,
        ),
        MaterialSearchResultDTO(
            id=3,
            codigo="MAT-003",
            texto_breve="TUBERIA ACERO 2 INCH",
            unidad="M",  # Unidad incompatible con UND
            categoria_id=1,
            estado="ACTIVE",
            atributos={"diametro": "2 INCH"},
            score_similitud=0.85,
        ),
    ]

    results = reranker.execute(
        query="VALVULA BOLA 2 INCH CLASS 150",
        candidates=candidates,
        target_attributes={"diametro": "2 INCH", "presion": "CLASS 150"},
        target_unit="UND",
        limit=5,
    )

    assert len(results) == 1
    assert results[0].codigo == "MAT-002"


def test_reranking_degrades_gracefully_when_reranker_is_down():
    reranker = RerankingPipeline(reranker_service=FakeRerankerService(simulate_down=True))
    candidates = [
        MaterialSearchResultDTO(
            id=10,
            codigo="MAT-010",
            texto_breve="BRIDA CIEGA 6 INCH CLASS 300",
            unidad="UND",
            categoria_id=1,
            estado="ACTIVE",
            atributos={"diametro": "6 INCH"},
            score_similitud=0.91,
        )
    ]

    results = reranker.execute(
        query="BRIDA CIEGA 6 INCH CLASS 300",
        candidates=candidates,
        target_attributes={"diametro": "6 INCH"},
    )

    assert len(results) == 1
    assert results[0].rerank_score == 0.0
    assert results[0].final_score > 0.85