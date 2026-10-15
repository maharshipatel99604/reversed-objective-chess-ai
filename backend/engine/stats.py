"""
Search statistics module for tracking AI search complexity and performance metrics.
"""

from dataclasses import dataclass


@dataclass
class SearchStats:
    """
    Tracks performance metrics during AI search algorithms (Minimax, Alpha-Beta, etc.).
    
    These metrics are central for comparing algorithm efficiency:
    - nodes_generated: Total child states created/visited.
    - nodes_expanded: Nodes whose children were iterated over.
    - pruning_count: Number of subtrees pruned via Alpha-Beta cutoffs.
    - max_depth_reached: Deepest ply reached during search.
    - execution_time_ms: Wall-clock execution time in milliseconds.
    - branching_factor: Effective average branching factor (nodes_generated / nodes_expanded).
    """
    nodes_generated: int = 0
    nodes_expanded: int = 0
    pruning_count: int = 0
    max_depth_reached: int = 0
    execution_time_ms: float = 0.0

    @property
    def branching_factor(self) -> float:
        """
        Average number of children generated per expanded node.
        
        A lower branching factor indicates that the search space was explored
        more selectively (e.g. through effective pruning or forced moves).
        """
        if self.nodes_expanded == 0:
            return 0.0
        return self.nodes_generated / self.nodes_expanded

    def to_dict(self) -> dict:
        """
        Convert to a JSON-serializable dictionary with rounded floats for clean display.
        """
        return {
            "nodes_generated": self.nodes_generated,
            "nodes_expanded": self.nodes_expanded,
            "pruning_count": self.pruning_count,
            "max_depth_reached": self.max_depth_reached,
            "execution_time_ms": round(self.execution_time_ms, 2),
            "branching_factor": round(self.branching_factor, 2),
        }
