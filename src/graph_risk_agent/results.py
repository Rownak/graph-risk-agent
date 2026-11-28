"""Single writer for ``results/<dataset>/<exp>.json`` (no hand-written results)."""

import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from omegaconf import DictConfig, OmegaConf

MIN_SEEDS = 5


def git_hash() -> str:
    """Return ``git rev-parse HEAD``, or ``"unknown"`` outside a git checkout."""
    try:
        out = subprocess.run(
            ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True
        )
        return out.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return "unknown"


def write_result(
    exp: str,
    dataset: str,
    metrics_per_seed: dict[int, dict[str, float]],
    config: DictConfig | dict,
    allow_partial: bool = False,
    results_dir: Path | str = "results",
) -> Path:
    """Write one experiment's result file.

    Args:
        exp: Experiment name, used as the file name (e.g. ``e1_xgb``).
        dataset: Dataset name (results are namespaced by it).
        metrics_per_seed: ``{seed: {metric: value}}``. Every seed must report the same metrics.
        config: The config used, stored verbatim.
        allow_partial: Permit fewer than 5 seeds. Recorded in the file.
        results_dir: Base results directory.

    Returns:
        The path written.

    Raises:
        ValueError: If fewer than 5 seeds are given without ``allow_partial``, or
            the seeds report different metric names.
    """
    if len(metrics_per_seed) < MIN_SEEDS and not allow_partial:
        raise ValueError(
            f"{exp}: got {len(metrics_per_seed)} seeds, need {MIN_SEEDS} (or allow_partial=True)"
        )
    names = {tuple(sorted(m)) for m in metrics_per_seed.values()}
    if len(names) != 1:
        raise ValueError(f"{exp}: seeds report different metrics: {sorted(names)}")

    summary = {}
    for metric in next(iter(names)):
        values = np.array([m[metric] for m in metrics_per_seed.values()], dtype=float)
        # Sample std (ddof=1); undefined for a single seed.
        std = float(values.std(ddof=1)) if len(values) > 1 else None
        summary[metric] = {"mean": float(values.mean()), "std": std}

    if isinstance(config, DictConfig):
        config = OmegaConf.to_container(config, resolve=True)
    payload = {
        "exp": exp,
        "dataset": dataset,
        "git_hash": git_hash(),
        "timestamp": datetime.now(UTC).isoformat(),
        "seeds": sorted(metrics_per_seed),
        "allow_partial": allow_partial,
        "per_seed": {str(s): metrics_per_seed[s] for s in sorted(metrics_per_seed)},
        "summary": summary,
        "config": config,
    }
    path = Path(results_dir) / dataset / f"{exp}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2))
    return path
