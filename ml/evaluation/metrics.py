# ml/evaluation/metrics.py
import math
from typing import Dict, List, Set, Tuple


def recall_at_k(relevant: Set[str], ranked: List[str], k: int) -> float:
    if not relevant:
        return 0.0
    return len(relevant & set(ranked[:k])) / len(relevant)


def mrr_at_k(relevant: Set[str], ranked: List[str], k: int) -> float:
    for idx, item in enumerate(ranked[:k], start=1):
        if item in relevant:
            return 1.0 / idx
    return 0.0


def ndcg_at_k(relevant: Set[str], ranked: List[str], k: int) -> float:
    if not relevant:
        return 0.0
    dcg = 0.0
    for idx, item in enumerate(ranked[:k], start=1):
        if item in relevant:
            dcg += 1.0 / math.log2(idx + 1)
    ideal_hits = min(len(relevant), k)
    idcg = sum(1.0 / math.log2(idx + 1) for idx in range(1, ideal_hits + 1))
    return (dcg / idcg) if idcg > 0 else 0.0


def precision_at_1(relevant: Set[str], ranked: List[str]) -> float:
    if not ranked or not relevant:
        return 0.0
    return 1.0 if ranked[0] in relevant else 0.0


def attribute_f1(
    gold_attrs: Dict[str, str], pred_attrs: Dict[str, str]
) -> Tuple[float, float, float, int, int, int]:
    """Devuelve (precision, recall, f1, tp, fp, fn) normalizando a mayúsculas."""
    gold = {k.lower(): str(v).upper().strip() for k, v in gold_attrs.items() if v is not None}
    pred = {k.lower(): str(v).upper().strip() for k, v in pred_attrs.items() if v is not None}

    tp = sum(1 for k, v in pred.items() if gold.get(k) == v)
    fp = len(pred) - tp
    fn = len(gold) - tp

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0
    return precision, recall, f1, tp, fp, fn