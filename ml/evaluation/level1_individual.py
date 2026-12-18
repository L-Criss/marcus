# ml/evaluation/level1_individual.py
import json
import time
from typing import Any, Dict, List, Set, Tuple
import numpy as np
import requests
from ml_services.registry import ModelRegistry
from .metrics import (
    recall_at_k,
    mrr_at_k,
    ndcg_at_k,
    precision_at_1,
    attribute_f1,
)


def _percentiles(latencies_ms: List[float]) -> Tuple[float, float, float]:
    if not latencies_ms:
        return 0.0, 0.0, 0.0
    arr = np.array(latencies_ms, dtype=np.float64)
    return (
        round(float(np.mean(arr)), 2),
        round(float(np.percentile(arr, 95)), 2),
        round(float(np.percentile(arr, 99)), 2),
    )


def _cosine_similarity(a: List[float], b: List[float]) -> float:
    va = np.array(a, dtype=np.float32)
    vb = np.array(b, dtype=np.float32)
    na = np.linalg.norm(va)
    nb = np.linalg.norm(vb)
    if na == 0 or nb == 0:
        return 0.0
    return float(np.dot(va, vb) / (na * nb))


def _embed_text(url: str, text: str, prefix: str = "", timeout: int = 30) -> List[float]:
    resp = requests.post(url, json={"inputs": f"{prefix}{text}".strip()}, timeout=timeout)
    resp.raise_for_status()
    data = resp.json()
    return data[0] if isinstance(data, list) and data and isinstance(data[0], list) else data


def evaluate_embeddings(
    samples: List[Dict[str, Any]],
    registry: ModelRegistry,
    use_host_url: bool = True,
) -> Tuple[Dict[str, float], List[Dict[str, Any]]]:
    """
    Formato esperado de cada fila JSONL:
    {
      "query": "VALVULA COMPUERTA 2 IN CLASE 150",
      "relevant_ids": ["MAT-001"],
      "candidates": [{"id": "MAT-001", "text": "..."}, {"id": "MAT-002", "text": "..."}]
    }
    """
    spec = registry.get_model("embeddings")
    url = spec.host_url if use_host_url else spec.internal_url

    # Precomputar embeddings de documentos únicos del dataset
    doc_vectors: Dict[str, List[float]] = {}
    for s in samples:
        for cand in s.get("candidates", []):
            cid = str(cand["id"])
            if cid not in doc_vectors:
                doc_vectors[cid] = _embed_text(url, cand["text"], prefix=spec.document_prefix)

    r1, r5, r10, mrr10, ndcg10, latencies = [], [], [], [], [], []
    details: List[Dict[str, Any]] = []

    for s in samples:
        relevant: Set[str] = {str(x) for x in s.get("relevant_ids", [])}
        cand_ids = [str(c["id"]) for c in s.get("candidates", [])]

        t0 = time.perf_counter()
        q_vec = _embed_text(url, s["query"], prefix=spec.query_prefix)
        lat_ms = (time.perf_counter() - t0) * 1000.0
        latencies.append(lat_ms)

        scored = [(cid, _cosine_similarity(q_vec, doc_vectors[cid])) for cid in cand_ids]
        scored.sort(key=lambda x: x[1], reverse=True)
        ranked = [cid for cid, _ in scored]

        r1.append(recall_at_k(relevant, ranked, 1))
        r5.append(recall_at_k(relevant, ranked, 5))
        r10.append(recall_at_k(relevant, ranked, 10))
        mrr10.append(mrr_at_k(relevant, ranked, 10))
        ndcg10.append(ndcg_at_k(relevant, ranked, 10))

        details.append({"query": s["query"], "relevant": list(relevant), "top5": ranked[:5], "latency_ms": round(lat_ms, 2)})

    lat_mean, lat_p95, lat_p99 = _percentiles(latencies)
    metrics = {
        "recall_at_1": round(float(np.mean(r1)), 4) if r1 else 0.0,
        "recall_at_5": round(float(np.mean(r5)), 4) if r5 else 0.0,
        "recall_at_10": round(float(np.mean(r10)), 4) if r10 else 0.0,
        "mrr_at_10": round(float(np.mean(mrr10)), 4) if mrr10 else 0.0,
        "ndcg_at_10": round(float(np.mean(ndcg10)), 4) if ndcg10 else 0.0,
        "latency_mean_ms": lat_mean,
        "latency_p95_ms": lat_p95,
        "latency_p99_ms": lat_p99,
    }
    return metrics, details


def evaluate_reranker(
    samples: List[Dict[str, Any]],
    registry: ModelRegistry,
    use_host_url: bool = True,
) -> Tuple[Dict[str, float], List[Dict[str, Any]]]:
    """
    Formato esperado de cada fila JSONL:
    {
      "query": "VALVULA COMPUERTA 2 IN CLASE 150",
      "relevant_ids": ["MAT-001"],
      "candidates": [{"id": "MAT-001", "text": "..."}, {"id": "MAT-002", "text": "..."}]
    }
    """
    spec = registry.get_model("reranker")
    url = spec.host_url if use_host_url else spec.internal_url

    p1, r5, mrr5, mrr10, ndcg5, ndcg10, latencies = [], [], [], [], [], [], []
    details: List[Dict[str, Any]] = []

    for s in samples:
        relevant: Set[str] = {str(x) for x in s.get("relevant_ids", [])}
        cands = s.get("candidates", [])
        if not cands:
            continue
        texts = [c["text"] for c in cands]

        t0 = time.perf_counter()
        resp = requests.post(url, json={"query": s["query"], "texts": texts}, timeout=30)
        resp.raise_for_status()
        data = resp.json()
        lat_ms = (time.perf_counter() - t0) * 1000.0
        latencies.append(lat_ms)

        scores = [0.0] * len(cands)
        if isinstance(data, list) and data and isinstance(data[0], dict):
            for item in data:
                idx = item.get("index")
                if idx is not None and 0 <= idx < len(scores):
                    scores[idx] = float(item.get("score", 0.0))
        elif isinstance(data, list):
            scores = [float(x) for x in data]

        paired = sorted(zip([str(c["id"]) for c in cands], scores), key=lambda x: x[1], reverse=True)
        ranked = [cid for cid, _ in paired]

        p1.append(precision_at_1(relevant, ranked))
        r5.append(recall_at_k(relevant, ranked, 5))
        mrr5.append(mrr_at_k(relevant, ranked, 5))
        mrr10.append(mrr_at_k(relevant, ranked, 10))
        ndcg5.append(ndcg_at_k(relevant, ranked, 5))
        ndcg10.append(ndcg_at_k(relevant, ranked, 10))

        details.append({"query": s["query"], "relevant": list(relevant), "top5": ranked[:5], "latency_ms": round(lat_ms, 2)})

    lat_mean, lat_p95, lat_p99 = _percentiles(latencies)
    metrics = {
        "precision_at_1": round(float(np.mean(p1)), 4) if p1 else 0.0,
        "recall_at_5": round(float(np.mean(r5)), 4) if r5 else 0.0,
        "mrr_at_5": round(float(np.mean(mrr5)), 4) if mrr5 else 0.0,
        "mrr_at_10": round(float(np.mean(mrr10)), 4) if mrr10 else 0.0,
        "ndcg_at_5": round(float(np.mean(ndcg5)), 4) if ndcg5 else 0.0,
        "ndcg_at_10": round(float(np.mean(ndcg10)), 4) if ndcg10 else 0.0,
        "latency_mean_ms": lat_mean,
        "latency_p95_ms": lat_p95,
        "latency_p99_ms": lat_p99,
    }
    return metrics, details


def evaluate_gliner(
    samples: List[Dict[str, Any]],
    registry: ModelRegistry,
    use_host_url: bool = True,
) -> Tuple[Dict[str, float], List[Dict[str, Any]]]:
    """
    Formato esperado de cada fila JSONL:
    {
      "text": "TUBO ACERO INOX 316 2 INCH SCH 40 ASTM A312",
      "labels": ["material", "diametro", "schedule", "norma"],
      "expected_attributes": {"material": "ACERO INOX 316", "diametro": "2 INCH", "schedule": "40", "norma": "ASTM A312"}
    }
    """
    spec = registry.get_model("ner")
    url = spec.host_url if use_host_url else spec.internal_url

    prec_list, rec_list, f1_list, exact_list, latencies = [], [], [], [], []
    total_tp = total_fp = total_fn = 0
    details: List[Dict[str, Any]] = []

    for s in samples:
        labels = s.get("labels", [])
        gold = s.get("expected_attributes", {})

        t0 = time.perf_counter()
        resp = requests.post(url, json={"text": s["text"], "labels": labels}, timeout=30)
        resp.raise_for_status()
        entities = resp.json().get("entities", [])
        lat_ms = (time.perf_counter() - t0) * 1000.0
        latencies.append(lat_ms)

        pred: Dict[str, str] = {}
        for ent in entities:
            lbl = ent.get("label")
            val = ent.get("text")
            if lbl and val and lbl not in pred:
                pred[lbl] = str(val).upper().strip()

        p, r, f1, tp, fp, fn = attribute_f1(gold, pred)
        total_tp += tp
        total_fp += fp
        total_fn += fn
        prec_list.append(p)
        rec_list.append(r)
        f1_list.append(f1)
        exact_list.append(1.0 if fp == 0 and fn == 0 else 0.0)

        details.append({"text": s["text"], "gold": gold, "pred": pred, "f1": round(f1, 4), "latency_ms": round(lat_ms, 2)})

    lat_mean, lat_p95, lat_p99 = _percentiles(latencies)
    metrics = {
        "precision": round(float(np.mean(prec_list)), 4) if prec_list else 0.0,
        "recall": round(float(np.mean(rec_list)), 4) if rec_list else 0.0,
        "f1_score": round(float(np.mean(f1_list)), 4) if f1_list else 0.0,
        "exact_match": round(float(np.mean(exact_list)), 4) if exact_list else 0.0,
        "false_positives": float(total_fp),
        "false_negatives": float(total_fn),
        "latency_mean_ms": lat_mean,
        "latency_p95_ms": lat_p95,
        "latency_p99_ms": lat_p99,
    }
    return metrics, details


def evaluate_llm(
    samples: List[Dict[str, Any]],
    registry: ModelRegistry,
    use_host_url: bool = True,
) -> Tuple[Dict[str, float], List[Dict[str, Any]]]:
    """
    Formato esperado de cada fila JSONL:
    {
      "text": "VALVULA COMPUERTA 2 INCH CL 150 RF",
      "labels": ["diametro", "presion", "conexion"],
      "expected_attributes": {"diametro": "2 INCH", "presion": "CLASS 150"}
    }
    """
    spec = registry.get_model("llm")
    url = spec.host_url if use_host_url else spec.internal_url

    valid_json, f1_list, prec_list, rec_list, hallucinated, latencies = [], [], [], [], [], []
    details: List[Dict[str, Any]] = []

    for s in samples:
        labels = s.get("labels", [])
        gold = s.get("expected_attributes", {})
        schema = {
            "type": "object",
            "properties": {k: {"type": "string"} for k in labels},
        }
        prompt = (
            f"Extrae únicamente los atributos explícitos {labels} de la descripción. "
            f"Si un atributo no aparece, omítelo.\nDescripción: {s['text']}"
        )
        payload = {
            "model": spec.model_id,
            "prompt": prompt,
            "system": "Responde estrictamente en JSON válido sin inventar información.",
            "stream": False,
            "format": schema,
            "options": {"temperature": 0.0},
        }

        t0 = time.perf_counter()
        resp = requests.post(url, json=payload, timeout=60)
        resp.raise_for_status()
        raw = resp.json().get("response", "{}")
        lat_ms = (time.perf_counter() - t0) * 1000.0
        latencies.append(lat_ms)

        try:
            pred = json.loads(raw) if isinstance(raw, str) else raw
            if not isinstance(pred, dict):
                pred = {}
            valid_json.append(1.0)
        except json.JSONDecodeError:
            pred = {}
            valid_json.append(0.0)

        p, r, f1, _, fp, _ = attribute_f1(gold, pred)
        prec_list.append(p)
        rec_list.append(r)
        f1_list.append(f1)
        hallucinated.append(1.0 if fp > 0 else 0.0)

        details.append({"text": s["text"], "gold": gold, "pred": pred, "f1": round(f1, 4), "latency_ms": round(lat_ms, 2)})

    lat_mean, lat_p95, lat_p99 = _percentiles(latencies)
    metrics = {
        "valid_json_rate": round(float(np.mean(valid_json)), 4) if valid_json else 0.0,
        "precision": round(float(np.mean(prec_list)), 4) if prec_list else 0.0,
        "recall": round(float(np.mean(rec_list)), 4) if rec_list else 0.0,
        "f1_score": round(float(np.mean(f1_list)), 4) if f1_list else 0.0,
        "hallucination_rate": round(float(np.mean(hallucinated)), 4) if hallucinated else 0.0,
        "latency_mean_ms": lat_mean,
        "latency_p95_ms": lat_p95,
        "latency_p99_ms": lat_p99,
    }
    return metrics, details