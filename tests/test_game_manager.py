"""
tests/test_game_manager.py

Unit tests for game session management:
1. Game creation with default and custom settings.
2. Legal human move execution followed by automated AI turn.
3. Illegal move rejection with appropriate exceptions.
4. AI move generation and statistics recording.
5. Playing as Black triggers AI first move.
6. Game over detection and winner resolution.
"""

import pytest
import chess
from backend.game_manager import GameManager


def test_create_game_returns_valid_state():
    """
    Creating a game as White should initialize an Antichess board,
    return a unique game_id, starting FEN, and list of legal moves.
    """
    gm = GameManager()
    response = gm.create_game(agent_name="random", human_color="white")

    assert response.game_id is not None
    assert len(response.game_id) > 0
    assert response.turn == "white"
    assert len(response.legal_moves) > 0
    assert not response.game_over
    assert response.winner is None
    assert response.last_move is None


def test_create_game_as_black_ai_moves_first():
    """
    If human chooses Black, White (AI) must make the first move automatically.
    """
    gm = GameManager()
    response = gm.create_game(agent_name="random", human_color="black")

    assert response.turn == "black"
    assert response.ai_move is not None
    assert response.ai_stats is not None
    assert len(response.move_history) == 1
    assert not response.game_over


def test_legal_human_move_succeeds():
    """
    When human submits a valid legal move, GameManager applies it,
    then executes the AI's response move.
    """
    gm = GameManager()
    init_state = gm.create_game(agent_name="random", human_color="white")
    chosen_move = init_state.legal_moves[0]

    state_after_move = gm.make_human_move(init_state.game_id, chosen_move)

    # History should contain human move and AI move (2 moves total)
    assert len(state_after_move.move_history) == 2
    assert state_after_move.move_history[0] == chosen_move
    assert state_after_move.ai_move is not None
    assert state_after_move.ai_stats is not None
    assert state_after_move.turn == "white"  # Back to human's turn


def test_illegal_move_raises_error():
    """
    Attempting an illegal move must raise a ValueError and not alter game state.
    """
    gm = GameManager()
    init_state = gm.create_game(agent_name="random", human_color="white")

    with pytest.raises(ValueError):
        gm.make_human_move(init_state.game_id, "e1e8")  # Impossible move

    with pytest.raises(ValueError):
        gm.make_human_move(init_state.game_id, "invalid_uci")


def test_nonexistent_game_raises_keyerror():
    """
    Querying or moving in a non-existent game should raise KeyError.
    """
    gm = GameManager()
    with pytest.raises(KeyError):
        gm.get_state("non_existent_id")

    with pytest.raises(KeyError):
        gm.make_human_move("non_existent_id", "e2e3")


def test_game_over_detected():
    """
    When game reaches a terminal state, game_over should be True.
    """
    gm = GameManager()
    init_state = gm.create_game(agent_name="random", human_color="white")
    session = gm.get_session(init_state.game_id)

    # Manually configure board to terminal position: White has 0 pieces, Black has 1 piece
    session.board.set_fen("k7/8/8/8/8/8/8/8 w - - 0 1")

    state = gm.get_state(init_state.game_id)
    assert state.game_over is True
    assert state.winner == "white"
