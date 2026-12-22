# ml/evaluation/level2_pipeline.py
import os
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple
import numpy as np
from django.db import close_old_connections

from .metrics import recall_at_k, mrr_at_k, ndcg_at_k, precision_at_1


def _ensure_django() -> None:
    repo_root = Path(__file__).resolve().parents[2]
    backend_dir = str(repo_root / "backend")
    if backend_dir not in sys.path:
        sys.path.insert(0, backend_dir)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.local")
    import django
    django.setup()


def evaluate_pipeline(
    samples: List[Dict[str, Any]],
    limit: int = 10,
    strategy: str = "funnel_hybrid",
) -> Tuple[Dict[str, float], List[Dict[str, Any]]]:
    """
    Recibe una lista de filas con formato:
    {
      "raw_description": "VALVULA COMPUERTA 2\" CL150 RF ACERO CARBONO",
      "expected_codes": ["2000045062"]
    }
    """
    _ensure_django()
    from apps.intelligence_service.factories import IntelligenceFactory
    from apps.intelligence_service.dtos import PipelineInputDTO

    orchestrator = IntelligenceFactory.build_orchestrator()

    p1, r5, r10, mrr10, ndcg10, no_cand, latencies = [], [], [], [], [], [], []
    details: List[Dict[str, Any]] = []

    for s in samples:
        close_old_connections()
        expected: Set[str] = {str(c).upper().strip() for c in s.get("expected_codes", [])}
        dto = PipelineInputDTO(raw_description=s["raw_description"], limit=limit)

        t0 = time.perf_counter()
        res, telemetry = orchestrator.process_bom_description(dto, strategy=strategy)
        lat_ms = (time.perf_counter() - t0) * 1000.0
        latencies.append(lat_ms)

        ranked_codes = [c.codigo.upper().strip() for c in res.resultados]
        no_cand.append(1.0 if not ranked_codes else 0.0)

        p1.append(precision_at_1(expected, ranked_codes))
        r5.append(recall_at_k(expected, ranked_codes, 5))
        r10.append(recall_at_k(expected, ranked_codes, 10))
        mrr10.append(mrr_at_k(expected, ranked_codes, 10))
        ndcg10.append(ndcg_at_k(expected, ranked_codes, 10))

        details.append(
            {
                "query": s["raw_description"],
                "normalized": res.consulta_normalizada,
                "category": res.categoria_identificada,
                "expected": list(expected),
                "top5": ranked_codes[:5],
                "latency_ms": round(lat_ms, 2),
                "cache_hit": bool(telemetry.get("cache_hit", False)),
                "canonical_filter_used": bool(telemetry.get("canonical_filter_used", False)),
            }
        )

    arr = np.array(latencies, dtype=np.float64) if latencies else np.array([0.0])
    metrics = {
        "precision_at_1": round(float(np.mean(p1)), 4) if p1 else 0.0,
        "recall_at_5": round(float(np.mean(r5)), 4) if r5 else 0.0,
        "recall_at_10": round(float(np.mean(r10)), 4) if r10 else 0.0,
        "mrr_at_10": round(float(np.mean(mrr10)), 4) if mrr10 else 0.0,
        "ndcg_at_10": round(float(np.mean(ndcg10)), 4) if ndcg10 else 0.0,
        "no_candidates_rate": round(float(np.mean(no_cand)), 4) if no_cand else 0.0,
        "latency_mean_ms": round(float(np.mean(arr)), 2),
        "latency_p95_ms": round(float(np.percentile(arr, 95)), 2),
    }
    return metrics, details