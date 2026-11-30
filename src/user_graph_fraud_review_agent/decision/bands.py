"""Map calibrated scores to bands."""

from omegaconf import DictConfig


def assign_band(score_cal: float, cfg: DictConfig) -> str:
    """Return the band for a calibrated score.

    Args:
        score_cal: Calibrated fraud probability.
        cfg: The decision config (``review_low``, ``block_low``).

    Returns:
        ``"clear"`` if below ``review_low``, ``"block"`` if at or above
        ``block_low``, else ``"review"``.
    """
    if score_cal < cfg.review_low:
        return "clear"
    if score_cal >= cfg.block_low:
        return "block"
    return "review"
