"""Hydra config composition.

Entry points (CLI, tests, scripts) call :func:`compose_config` instead of using a
Hydra-decorated ``main``, so the same YAML groups work for plain runs and for
``--multirun`` sweeps without forcing Hydra's working-directory behavior on callers.
"""

from pathlib import Path

from hydra import compose, initialize_config_dir
from hydra.core.global_hydra import GlobalHydra
from omegaconf import DictConfig

CONFIG_DIR = Path(__file__).resolve().parents[2] / "configs"


def artifact_dir(cfg: DictConfig, *parts: str) -> Path:
    """Return the dataset-namespaced artifacts directory (or a path inside it).

    Args:
        cfg: The composed root config.
        *parts: Extra path components, e.g. ``"models", "xgb_seed0.json"``.

    Returns:
        ``<split.dir>/<dataset>/<parts...>``, relative to the working directory.
    """
    return Path(cfg.split.dir) / cfg.data.name / Path(*parts)


def compose_config(overrides: list[str] | None = None) -> DictConfig:
    """Compose the root config with optional Hydra-style overrides.

    Args:
        overrides: Override strings such as ``["dataset=yelpchi"]``.

    Returns:
        The composed config. ``cfg.data`` holds the selected dataset's settings.
    """
    # Hydra keeps global state; clear it so repeated calls (e.g. in tests) work.
    # `dataset=<name>` is the user-facing selector; the config group is called `data`.
    overrides = [
        f"data={o.split('=', 1)[1]}" if o.startswith("dataset=") else o for o in overrides or []
    ]
    GlobalHydra.instance().clear()
    with initialize_config_dir(config_dir=str(CONFIG_DIR), version_base="1.3"):
        return compose(config_name="config", overrides=overrides)
