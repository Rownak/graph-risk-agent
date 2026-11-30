"""Library-neutral graph container shared by every module."""

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class Graph:
    """Multi-relation fraud graph held as plain numpy arrays.

    Every downstream module (models, decision, agent) consumes this type, so no
    code depends on a dataset's relation names, feature count or unlabeled range.

    Attributes:
        name: Dataset name from the data config.
        x: Float32 features, shape (N, F).
        y: Int8 labels, shape (N,). Values at unlabeled nodes are placeholders.
        labeled: Bool mask, shape (N,). False where ``y`` is not a real label.
        relations: Relation name to int64 edge array of shape (E, 2) ``[src, dst]``.
    """

    name: str
    x: np.ndarray
    y: np.ndarray
    labeled: np.ndarray
    relations: dict[str, np.ndarray]

    @property
    def num_nodes(self) -> int:
        """Number of nodes N."""
        return int(self.x.shape[0])
