# backend/ml_services/tracking/mlflow_client.py
import hashlib
import json
import os
import platform
import subprocess
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterator, Optional

try:
    import mlflow
except ImportError:  # pragma: no cover
    mlflow = None


ALLOWED_EXPERIMENTS = (
    "embeddings",
    "reranker",
    "gliner",
    "llm",
    "matching_pipeline",
    "full_system",
    "strategy_comparison",
    "reranker_finetuning",
    "ner_finetuning",
)

"""
ALLOWED_EXPERIMENTS = (
    "embeddings_v2",
    "reranker_v2",
    "gliner_v2",
    "llm_v2",
    "matching_pipeline_v2",
    "full_system_v2",
)
"""

def get_git_commit() -> str:
    try:
        return (
            subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], stderr=subprocess.DEVNULL)
            .decode("utf-8")
            .strip()
        )
    except Exception:
        return "unknown"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class MarcusMLflowTracker:
    """Único punto de integración con MLflow para MARCUS."""

    def __init__(self, tracking_uri: Optional[str] = None):
        self.tracking_uri = tracking_uri or os.getenv("MLFLOW_TRACKING_URI", "http://localhost:5000")
        if mlflow is None:
            raise RuntimeError(
                "El paquete 'mlflow' no está instalado en este entorno. "
                "Instálalo con: pip install 'mlflow>=2.16,<3.0'"
            )
        mlflow.set_tracking_uri(self.tracking_uri)

    @contextmanager
    def start_eval_run(
        self,
        experiment_name: str,
        run_name: str,
        tags: Optional[Dict[str, str]] = None,
        params: Optional[Dict[str, Any]] = None,
        config_path: Optional[Path] = None,
    ) -> Iterator[Any]:
        if experiment_name not in ALLOWED_EXPERIMENTS:
            raise ValueError(
                f"Experimento inválido '{experiment_name}'. Permitidos: {ALLOWED_EXPERIMENTS}"
            )

        mlflow.set_experiment(experiment_name)
        timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        unique_run_name = f"{run_name}_{timestamp}"

        with mlflow.start_run(run_name=unique_run_name) as run:
            base_tags = {
                "git_commit": get_git_commit(),
                "host_os": platform.platform(),
                "python_version": platform.python_version(),
                "timestamp_utc": timestamp,
            }
            if tags:
                base_tags.update(tags)
            mlflow.set_tags(base_tags)

            if params:
                mlflow.log_params({k: str(v)[:250] for k, v in params.items()})

            if config_path and config_path.exists():
                mlflow.log_artifact(str(config_path), artifact_path="config")

            yield run

    @staticmethod
    def log_metrics(metrics: Dict[str, float]) -> None:
        clean = {k: float(v) for k, v in metrics.items() if v is not None}
        if clean:
            mlflow.log_metrics(clean)

    @staticmethod
    def log_json_artifact(data: Any, filename: str, artifact_path: str = "results") -> None:
        tmp_dir = Path("/tmp/marcus_mlflow_artifacts")
        tmp_dir.mkdir(parents=True, exist_ok=True)
        out = tmp_dir / filename
        out.write_text(json.dumps(data, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
        mlflow.log_artifact(str(out), artifact_path=artifact_path)

    def list_runs(self, experiment_name: Optional[str] = None, max_results: int = 25) -> list[dict]:
        experiments = (
            [mlflow.get_experiment_by_name(experiment_name)]
            if experiment_name
            else [mlflow.get_experiment_by_name(n) for n in ALLOWED_EXPERIMENTS]
        )
        exp_ids = [e.experiment_id for e in experiments if e is not None]
        if not exp_ids:
            return []

        df = mlflow.search_runs(
            experiment_ids=exp_ids,
            max_results=max_results,
            order_by=["start_time DESC"],
        )
        if df.empty:
            return []
        return df.fillna("").to_dict(orient="records")