#!/usr/bin/env python3
#ml/evaluation/cli.py
"""
CLI de evaluación en 3 niveles para MARCUS (soporta .xlsx, .xls y .jsonl).

Ejemplos:
  python ml/evaluation/cli.py --level 2 --dataset datasets/matching/eval_matching.xlsx --strategy funnel_hybrid
  python ml/evaluation/cli.py --level 2 --dataset datasets/matching/eval_matching.xlsx --strategy qwen_direct
  python ml/evaluation/cli.py --level 3 --dataset datasets/full_system/eval_full_system.xlsx --api-url http://localhost:8000 --strategy funnel_hybrid
"""
import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO_ROOT / "backend"))
sys.path.insert(0, str(REPO_ROOT))

from ml_services.registry import ModelRegistry  # noqa: E402
from ml_services.tracking.mlflow_client import MarcusMLflowTracker, sha256_file  # noqa: E402
from ml.evaluation.level1_individual import (  # noqa: E402
    evaluate_embeddings,
    evaluate_reranker,
    evaluate_gliner,
    evaluate_llm,
)
from ml.evaluation.level2_pipeline import evaluate_pipeline  # noqa: E402
from ml.evaluation.level3_system import evaluate_full_system  # noqa: E402


def _parse_code_list(value: Any) -> List[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(v).strip() for v in value if str(v).strip()]
    text = str(value).strip()
    if not text or text.lower() == "nan":
        return []
    if text.startswith("["):
        try:
            parsed = json.loads(text)
            if isinstance(parsed, list):
                return [str(v).strip() for v in parsed if str(v).strip()]
        except json.JSONDecodeError:
            pass
    return [part.strip() for part in re.split(r"[;,]", text) if part.strip()]


def _parse_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value is None:
        return False
    return str(value).strip().lower() in ("true", "1", "si", "sí", "yes", "verdadero")


def _parse_json_cell(value: Any, default: Any) -> Any:
    if value is None:
        return default
    if isinstance(value, (dict, list)):
        return value
    text = str(value).strip()
    if not text or text.lower() == "nan":
        return default
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return default


def load_jsonl(path: Path) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig") as fh:
        for line_no, line in enumerate(fh, start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            try:
                rows.append(json.loads(stripped))
            except json.JSONDecodeError as exc:
                raise ValueError(
                    f"JSON inválido en {path}:{line_no} -> {stripped[:120]!r} ({exc})"
                ) from exc
    if not rows:
        raise ValueError(f"El dataset {path} está vacío o no contiene líneas JSONL válidas.")
    return rows


def load_excel(path: Path, sheet_name: Optional[str] = None) -> List[Dict[str, Any]]:
    import pandas as pd

    df = pd.read_excel(path, sheet_name=sheet_name if sheet_name else 0)
    df.columns = [str(c).strip() for c in df.columns]

    rows: List[Dict[str, Any]] = []
    for _, r in df.iterrows():
        item: Dict[str, Any] = {}
        for col in df.columns:
            val = r[col]
            if pd.isna(val):
                item[col] = None
            elif isinstance(val, float) and val.is_integer() and col in ("expected_codes", "relevant_ids"):
                item[col] = str(int(val))
            else:
                item[col] = val

        # Normalizar columnas típicas de evaluación
        if "expected_codes" in item:
            item["expected_codes"] = _parse_code_list(item["expected_codes"])
        if "relevant_ids" in item:
            item["relevant_ids"] = _parse_code_list(item["relevant_ids"])
        if "expect_new_code" in item:
            item["expect_new_code"] = _parse_bool(item["expect_new_code"])
        if "candidates" in item:
            item["candidates"] = _parse_json_cell(item["candidates"], [])
        if "labels" in item and not isinstance(item["labels"], list):
            item["labels"] = _parse_code_list(item["labels"])
        if "expected_attributes" in item:
            item["expected_attributes"] = _parse_json_cell(item["expected_attributes"], {})

        # Omitir filas completamente vacías en campos clave
        key_text = item.get("raw_description") or item.get("query") or item.get("text")
        if key_text is not None and str(key_text).strip():
            rows.append(item)

    if not rows:
        raise ValueError(f"El archivo Excel {path} no contiene filas válidas.")
    return rows


def load_dataset(path: Path, sheet_name: Optional[str] = None) -> List[Dict[str, Any]]:
    ext = path.suffix.lower()
    if ext in (".xlsx", ".xls"):
        return load_excel(path, sheet_name=sheet_name)
    if ext == ".jsonl":
        return load_jsonl(path)
    raise ValueError(f"Formato no soportado '{ext}'. Usa .xlsx, .xls o .jsonl.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluación en 3 niveles de MARCUS con MLflow")
    parser.add_argument("--level", type=int, choices=[1, 2, 3], required=True)
    parser.add_argument("--component", choices=["embeddings", "reranker", "gliner", "llm"])
    parser.add_argument("--dataset", required=True, help="Ruta al dataset .xlsx, .xls o .jsonl")
    parser.add_argument("--sheet", default=None, help="Nombre de la hoja si el dataset es Excel")
    parser.add_argument("--tracking-uri", default="http://localhost:5000")
    parser.add_argument("--api-url", default="http://localhost:8000")
    parser.add_argument(
        "--strategy",
        choices=["funnel_hybrid", "qwen_direct"],
        default="funnel_hybrid",
        help="Estrategia de matching para niveles 2 y 3",
    )
    parser.add_argument("--internal-urls", action="store_true", help="Usar URLs internas de Docker")
    args = parser.parse_args()

    dataset_path = Path(args.dataset)
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset no encontrado: {dataset_path}")

    registry = ModelRegistry(config_path=str(REPO_ROOT / "ai_models.yml"))
    tracker = MarcusMLflowTracker(tracking_uri=args.tracking_uri)
    dataset_hash = sha256_file(dataset_path)
    samples = load_dataset(dataset_path, sheet_name=args.sheet)
    use_host_url = not args.internal_urls

    if args.level == 1:
        if not args.component:
            parser.error("--component es obligatorio cuando --level 1")
        experiment = args.component
        model_spec = registry.get_model(args.component)
        run_name = f"L1_{args.component}_{registry.get_active_key(args.component)}"
        params = {
            "level": 1,
            "component": args.component,
            "model_id": model_spec.model_id,
            "revision": model_spec.revision,
            "adapter": model_spec.adapter,
            "dataset": str(dataset_path),
            "dataset_sha256": dataset_hash,
            "num_samples": len(samples),
        }
        runners = {
            "embeddings": evaluate_embeddings,
            "reranker": evaluate_reranker,
            "gliner": evaluate_gliner,
            "llm": evaluate_llm,
        }
        metrics, details = runners[args.component](samples, registry, use_host_url=use_host_url)

    elif args.level == 2:
        experiment = "matching_pipeline"
        run_name = (
            f"L2_{args.strategy}_{registry.get_active_key('embeddings')}_"
            f"{registry.get_active_key('reranker')}"
        )
        params = {
            "level": 2,
            "strategy": args.strategy,
            "active_profile": json.dumps(registry.config.active_profile),
            "dataset": str(dataset_path),
            "dataset_sha256": dataset_hash,
            "num_samples": len(samples),
        }
        metrics, details = evaluate_pipeline(samples, strategy=args.strategy)

    else:
        experiment = "full_system"
        run_name = f"L3_{args.strategy}"
        params = {
            "level": 3,
            "strategy": args.strategy,
            "api_url": args.api_url,
            "active_profile": json.dumps(registry.config.active_profile),
            "dataset": str(dataset_path),
            "dataset_sha256": dataset_hash,
            "num_samples": len(samples),
        }
        metrics, details = evaluate_full_system(
            samples, api_base_url=args.api_url, strategy=args.strategy
        )

    with tracker.start_eval_run(
        experiment_name=experiment,
        run_name=run_name,
        params=params,
        config_path=REPO_ROOT / "ai_models.yml",
    ) as run:
        tracker.log_metrics(metrics)
        tracker.log_json_artifact(
            {"run_id": run.info.run_id, "params": params, "metrics": metrics, "details": details},
            filename="evaluation_report.json",
        )
        print(f"Run registrado en MLflow [{experiment}] -> run_id={run.info.run_id}")
        print(json.dumps(metrics, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())