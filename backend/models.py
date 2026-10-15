"""
Data schemas and Pydantic models for the Reversed-Objective Chess API.
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


class NewGameRequest(BaseModel):
    """
    Payload for creating a new game session.
    """
    agent: str = Field(
        default="alphabeta",
        description="Type of AI agent: 'random', 'greedy', 'minimax', or 'alphabeta'."
    )
    human_color: str = Field(
        default="white",
        description="Color played by human: 'white' or 'black'."
    )
    depth: Optional[int] = Field(
        default=None,
        description="Optional depth override for Minimax or Alpha-Beta."
    )


class MoveRequest(BaseModel):
    """
    Payload for submitting a human player move in UCI notation (e.g., 'e2e3', 'e7e8k').
    """
    move: str = Field(..., description="UCI string of the move.")


class GameStateResponse(BaseModel):
    """
    Complete state of the current game returned to the client.
    """
    game_id: str
    fen: str
    turn: str  # 'white' or 'black'
    legal_moves: List[str]
    last_move: Optional[str] = None
    ai_move: Optional[str] = None
    ai_stats: Optional[Dict[str, Any]] = None
    game_over: bool = False
    winner: Optional[str] = None  # 'white', 'black', 'draw', or None
    move_history: List[str] = []
    message: str = ""


class ExperimentRequest(BaseModel):
    """
    Payload to trigger Computer-vs-Computer empirical evaluations.
    """
    num_games: int = Field(default=50, ge=1, le=200, description="Number of games to simulate.")
    agent_white: str = Field(default="minimax", description="White agent type.")
    agent_black: str = Field(default="alphabeta", description="Black agent type.")
    depth_white: int = Field(default=4, ge=1, le=6, description="Search depth for white agent.")
    depth_black: int = Field(default=5, ge=1, le=7, description="Search depth for black agent.")


class ExperimentResult(BaseModel):
    """
    Empirical results aggregated across multiple games between two AI agents.
    """
    agent_white: str
    agent_black: str
    depth_white: int
    depth_black: int
    total_games: int
    white_wins: int
    black_wins: int
    draws: int
    avg_game_length_moves: float
    white_stats: Dict[str, float]
    black_stats: Dict[str, float]
