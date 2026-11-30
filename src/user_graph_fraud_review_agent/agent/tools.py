"""Agent tools: pure functions over the scores table (sprint 1: ``risk_score``)."""

import csv
from pathlib import Path

ScoresTable = dict[int, dict]

RISK_SCORE_SPEC = {
    "name": "risk_score",
    "description": (
        "Look up a user's calibrated fraud probability, risk band (clear, review or block) "
        "and the model that produced it. Always call this first for a case."
    ),
    "inputSchema": {
        "json": {
            "type": "object",
            "properties": {"user_id": {"type": "integer", "description": "Node index"}},
            "required": ["user_id"],
        }
    },
}


def load_scores(path: Path) -> ScoresTable:
    """Load the scores table CSV into ``{user_id: row}``.

    Args:
        path: Path to ``scores.csv``.

    Returns:
        Rows keyed by integer user ID, with ``score_cal`` as float.

    Raises:
        FileNotFoundError: If the table is missing (run batch_score first).
    """
    if not path.exists():
        raise FileNotFoundError(
            f"{path} not found; run user_graph_fraud_review_agent.decision.batch_score"
        )
    with open(path, newline="") as f:
        return {
            int(r["user_id"]): {
                **r,
                "user_id": int(r["user_id"]),
                "score_cal": float(r["score_cal"]),
            }
            for r in csv.DictReader(f)
        }


def risk_score(user_id: int, table: ScoresTable, dataset: str) -> dict:
    """Return the calibrated score, band and model ID for a user.

    Args:
        user_id: Node index.
        table: The scores table from :func:`load_scores`.
        dataset: Dataset name, used in the output reference.

    Returns:
        ``{user_id, score_cal, band, model_id, ref}``, or ``{"error": "unknown_user"}``.
    """
    row = table.get(user_id)
    if row is None:
        return {"error": "unknown_user", "user_id": user_id}
    return {
        "user_id": user_id,
        "score_cal": round(row["score_cal"], 4),
        "band": row["band"],
        "model_id": row["model_id"],
        "ref": f"risk_score:{dataset}:{user_id}:{row['model_id']}",
    }
