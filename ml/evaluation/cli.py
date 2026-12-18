#!/usr/bin/env python3
#ml/evaluation/cli.py
"""
CLI de evaluación en 3 niveles para MARCUS.

Ejemplos:
  python ml/evaluation/cli.py --level 1 --component embeddings --dataset datasets/embeddings/eval.jsonl
  python ml/evaluation/cli.py --level 1 --component reranker --dataset datasets/ranking/eval.jsonl
  python ml/evaluation/cli.py --level 1 --component gliner --dataset datasets/ner/eval.jsonl
  python ml/evaluation/cli.py --level 1 --component llm --dataset datasets/ner/eval.jsonl
  python ml/evaluation/cli.py --level 2 --dataset datasets/matching/eval.jsonl
  python ml/evaluation/cli.py --level 3 --dataset datasets/full_system/eval.jsonl --api-url http://localhost:8000
"""
import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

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


def load_jsonl(path: Path) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description="Evaluación en 3 niveles de MARCUS con MLflow")
    parser.add_argument("--level", type=int, choices=[1, 2, 3], required=True)
    parser.add_argument("--component", choices=["embeddings", "reranker", "gliner", "llm"])
    parser.add_argument("--dataset", required=True, help="Ruta al dataset .jsonl")
    parser.add_argument("--tracking-uri", default="http://localhost:5000")
    parser.add_argument("--api-url", default="http://localhost:8000")
    parser.add_argument("--internal-urls", action="store_true", help="Usar URLs internas de Docker")
    args = parser.parse_args()

    dataset_path = Path(args.dataset)
    if not dataset_path.exists():
        raise FileNotFoundError(f"Dataset no encontrado: {dataset_path}")

    registry = ModelRegistry(config_path=str(REPO_ROOT / "ai_models.yml"))
    tracker = MarcusMLflowTracker(tracking_uri=args.tracking_uri)
    dataset_hash = sha256_file(dataset_path)
    samples = load_jsonl(dataset_path)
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
        run_name = f"L2_pipeline_{registry.get_active_key('embeddings')}_{registry.get_active_key('reranker')}"
        params = {
            "level": 2,
            "active_profile": json.dumps(registry.config.active_profile),
            "dataset": str(dataset_path),
            "dataset_sha256": dataset_hash,
            "num_samples": len(samples),
        }
        metrics, details = evaluate_pipeline(samples)

    else:
        experiment = "full_system"
        run_name = "L3_full_system"
        params = {
            "level": 3,
            "api_url": args.api_url,
            "active_profile": json.dumps(registry.config.active_profile),
            "dataset": str(dataset_path),
            "dataset_sha256": dataset_hash,
            "num_samples": len(samples),
        }
        metrics, details = evaluate_full_system(samples, api_base_url=args.api_url)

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