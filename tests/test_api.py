"""
tests/test_api.py

Integration tests for the FastAPI REST API:
1. POST /api/game/new (game creation)
2. GET /api/game/{id}/state (state querying)
3. POST /api/game/{id}/move (valid move & AI counter-move)
4. POST /api/game/{id}/move with illegal move (400 validation)
5. GET /api/game/{id}/state with invalid ID (404 not found)
6. POST /api/experiment/run (automated benchmark execution)
"""

import pytest
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)


def test_new_game_endpoint():
    """
    POST /api/game/new must return 201 with game_id, starting FEN, and legal moves.
    """
    response = client.post(
        "/api/game/new",
        json={"agent": "random", "human_color": "white", "depth": None},
    )
    assert response.status_code == 201
    data = response.json()
    assert "game_id" in data
    assert data["turn"] == "white"
    assert len(data["legal_moves"]) > 0
    assert not data["game_over"]


def test_get_game_state_endpoint():
    """
    GET /api/game/{id}/state must return the current state of an active game.
    """
    create_res = client.post("/api/game/new", json={"agent": "random"})
    game_id = create_res.json()["game_id"]

    state_res = client.get(f"/api/game/{game_id}/state")
    assert state_res.status_code == 200
    data = state_res.json()
    assert data["game_id"] == game_id
    assert "fen" in data


def test_make_move_endpoint():
    """
    POST /api/game/{id}/move with a legal move must update the board and return AI move.
    """
    create_res = client.post("/api/game/new", json={"agent": "random", "human_color": "white"})
    game_data = create_res.json()
    game_id = game_data["game_id"]
    legal_move = game_data["legal_moves"][0]

    move_res = client.post(f"/api/game/{game_id}/move", json={"move": legal_move})
    assert move_res.status_code == 200
    data = move_res.json()
    assert len(data["move_history"]) == 2  # Human move + AI move
    assert data["ai_move"] is not None
    assert data["ai_stats"] is not None


def test_illegal_move_returns_400():
    """
    POST /api/game/{id}/move with an illegal move must return 400 Bad Request.
    """
    create_res = client.post("/api/game/new", json={"agent": "random"})
    game_id = create_res.json()["game_id"]

    res = client.post(f"/api/game/{game_id}/move", json={"move": "e1e8"})
    assert res.status_code == 400


def test_game_not_found_returns_404():
    """
    Querying or moving in an unknown game ID must return 404 Not Found.
    """
    res_state = client.get("/api/game/unknown-uuid-1234/state")
    assert res_state.status_code == 404

    res_move = client.post("/api/game/unknown-uuid-1234/move", json={"move": "e2e3"})
    assert res_move.status_code == 404


def test_experiment_run_endpoint():
    """
    POST /api/experiment/run must simulate requested games and return aggregate metrics.
    """
    res = client.post(
        "/api/experiment/run",
        json={
            "num_games": 2,
            "agent_white": "random",
            "agent_black": "random",
            "depth_white": 1,
            "depth_black": 1,
        },
    )
    assert res.status_code == 200
    data = res.json()
    assert data["total_games"] == 2
    assert "white_wins" in data
    assert "black_wins" in data
    assert "avg_game_length_moves" in data
    assert "white_stats" in data
    assert "black_stats" in data
