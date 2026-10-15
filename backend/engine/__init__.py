"""
Engine package for Reversed-Objective Chess (Antichess).
"""

from .evaluation import evaluate, PIECE_VALUES, INF, count_pieces, calculate_material
from .stats import SearchStats
from .agents import (
    BaseAgent,
    RandomAgent,
    GreedySacrificeAgent,
    MinimaxAgent,
    AlphaBetaAgent,
)

__all__ = [
    "evaluate",
    "PIECE_VALUES",
    "INF",
    "count_pieces",
    "calculate_material",
    "SearchStats",
    "BaseAgent",
    "RandomAgent",
    "GreedySacrificeAgent",
    "MinimaxAgent",
    "AlphaBetaAgent",
]
