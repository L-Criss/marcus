#scripts/select_model.py
#!/usr/bin/env python3
"""
Valida ai_models.yml y genera .env.models para Docker Compose.

Uso:
  python scripts/select_model.py
  python scripts/select_model.py --check
  python scripts/select_model.py --allow-dim-change
"""

import argparse
import sys
from pathlib import Path


def resolve_repo_root() -> Path:
    """
    Resuelve la raíz del repositorio.

    Prioridad:
    1. /workspace, si contiene ai_models.yml.
    2. Raíz calculada desde la ubicación del script.
    """
    workspace = Path("/workspace")

    if (workspace / "ai_models.yml").is_file():
        return workspace

    return Path(__file__).resolve().parents[1]


REPO_ROOT = resolve_repo_root()

BACKEND_ROOT = REPO_ROOT / "backend"
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from ml_services.registry import ModelRegistry  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Sincroniza ai_models.yml -> .env.models"
    )

    parser.add_argument(
        "--config",
        default=str(REPO_ROOT / "ai_models.yml"),
        help="Ruta a ai_models.yml",)
    parser.add_argument(
        "--output",
        default=str(REPO_ROOT / ".env.models"),
        help="Ruta de salida para .env.models",)
    parser.add_argument(
        "--check",
        action="store_true",
        help="Solo validar sin escribir .env.models",)
    parser.add_argument(
        "--allow-dim-change",
        action="store_true",
        help="Permitir diferencia de dimensiones vectoriales (solo para evaluación controlada)",
    )

    args = parser.parse_args()
    registry = ModelRegistry(config_path=args.config)
    warnings = registry.validate_compatibility(
        allow_dim_change=args.allow_dim_change)

    for warning in warnings:
        print(f"[AVISO] {warning}", file=sys.stderr)

    env_map = registry.export_env_map(use_internal_urls=True)

    if args.check:
        print("Configuración válida:", registry.config.active_profile)
        return 0

    out_path = Path(args.output).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    lines = [
        "# ARCHIVO GENERADO AUTOMÁTICAMENTE DESDE ai_models.yml — NO EDITAR MANUALMENTE",
        *(f"{key}={value}" for key, value in env_map.items()),
        "",
    ]

    out_path.write_text("\n".join(lines), encoding="utf-8")

    print(f"Generado {out_path}")
    print(f"Perfil activo: {registry.config.active_profile}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())