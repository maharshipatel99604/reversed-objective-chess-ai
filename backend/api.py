"""
REST API route definitions for Reversed-Objective Chess using FastAPI.
"""

from fastapi import APIRouter, HTTPException, status
from .models import (
    NewGameRequest,
    MoveRequest,
    GameStateResponse,
    ExperimentRequest,
    ExperimentResult,
)
from .game_manager import GameManager
from .experiments.runner import run_experiment

router = APIRouter()
game_manager = GameManager()


@router.post(
    "/game/new",
    response_model=GameStateResponse,
    summary="Start a new game session",
    status_code=status.HTTP_201_CREATED,
)
def new_game(request: NewGameRequest) -> GameStateResponse:
    """
    Initialize a new Antichess game against the selected AI agent.
    If human chooses Black, AI immediately makes its first move as White.
    """
    try:
        return game_manager.create_game(
            agent_name=request.agent,
            human_color=request.human_color,
            depth=request.depth,
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to create game: {str(e)}",
        )


@router.get(
    "/game/{game_id}/state",
    response_model=GameStateResponse,
    summary="Get current game state",
)
def get_game_state(game_id: str) -> GameStateResponse:
    """
    Fetch the latest board position, turn, legal moves, and game status.
    """
    try:
        return game_manager.get_state(game_id)
    except KeyError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Game '{game_id}' not found.",
        )


@router.post(
    "/game/{game_id}/move",
    response_model=GameStateResponse,
    summary="Play a human move and receive AI response",
)
def make_move(game_id: str, request: MoveRequest) -> GameStateResponse:
    """
    Submit a human player move in UCI format.
    Validates legality, applies move, triggers AI turn, and returns updated board.
    """
    try:
        return game_manager.make_human_move(game_id, request.move)
    except KeyError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Game '{game_id}' not found.",
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post(
    "/experiment/run",
    response_model=ExperimentResult,
    summary="Execute automated agent matchup experiment",
)
def trigger_experiment(request: ExperimentRequest) -> ExperimentResult:
    """
    Simulate automated games between two AI agents and return aggregate statistics.
    """
    try:
        raw_res = run_experiment(
            agent_white_name=request.agent_white,
            agent_black_name=request.agent_black,
            num_games=request.num_games,
            depth_white=request.depth_white,
            depth_black=request.depth_black,
        )
        return ExperimentResult(**raw_res)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Experiment execution failed: {str(e)}",
        )
