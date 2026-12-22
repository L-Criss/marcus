# ml/evaluation/level3_system.py
import time
from typing import Any, Dict, List, Set, Tuple
import numpy as np
import requests
from .metrics import precision_at_1, recall_at_k


def evaluate_full_system(
    samples: List[Dict[str, Any]],
    api_base_url: str = "http://localhost:8000",
    limit: int = 5,
    strategy: str = "funnel_hybrid",
) -> Tuple[Dict[str, float], List[Dict[str, Any]]]:
    """
    Recibe una lista de filas con formato:
    {
      "raw_description": "VALVULA COMPUERTA 2\" CL150 RF",
      "expected_codes": ["2000045062"],
      "expect_new_code": false
    }
    """
    endpoint = f"{api_base_url.rstrip('/')}/api/v1/intelligence/analyze/"

    top1_acc, top5_acc, new_code_ok, errors, latencies = [], [], [], [], []
    details: List[Dict[str, Any]] = []

    for s in samples:
        expected: Set[str] = {str(c).upper().strip() for c in s.get("expected_codes", [])}
        expect_new = bool(s.get("expect_new_code", False))

        t0 = time.perf_counter()
        try:
            resp = requests.post(
                endpoint,
                json={
                    "raw_description": s["raw_description"],
                    "limit": limit,
                    "strategy": strategy,
                },
                timeout=90,
            )
            lat_ms = (time.perf_counter() - t0) * 1000.0
            latencies.append(lat_ms)

            if resp.status_code != 200:
                errors.append(1.0)
                details.append({"query": s["raw_description"], "error": f"HTTP {resp.status_code}"})
                continue

            errors.append(0.0)
            payload = resp.json()
            ranked_codes = [str(c.get("codigo", "")).upper().strip() for c in payload.get("resultados", [])]
            is_new = bool(payload.get("requiere_nuevo_codigo", False))

            if expect_new:
                new_code_ok.append(1.0 if is_new else 0.0)
            else:
                top1_acc.append(precision_at_1(expected, ranked_codes))
                top5_acc.append(recall_at_k(expected, ranked_codes, 5))

            details.append(
                {
                    "query": s["raw_description"],
                    "session_id": payload.get("session_id"),
                    "strategy": strategy,
                    "requiere_nuevo_codigo": is_new,
                    "top5": ranked_codes[:5],
                    "latency_ms": round(lat_ms, 2),
                }
            )
        except requests.RequestException as exc:
            errors.append(1.0)
            details.append({"query": s["raw_description"], "error": str(exc)})

    arr = np.array(latencies, dtype=np.float64) if latencies else np.array([0.0])
    metrics = {
        "top1_accuracy": round(float(np.mean(top1_acc)), 4) if top1_acc else 0.0,
        "top5_accuracy": round(float(np.mean(top5_acc)), 4) if top5_acc else 0.0,
        "new_code_detection_rate": round(float(np.mean(new_code_ok)), 4) if new_code_ok else 0.0,
        "error_rate": round(float(np.mean(errors)), 4) if errors else 0.0,
        "latency_mean_ms": round(float(np.mean(arr)), 2),
        "latency_p95_ms": round(float(np.percentile(arr, 95)), 2),
    }
    return metrics, details