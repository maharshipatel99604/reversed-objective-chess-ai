"""
Empirical Experiment Runner for Reversed-Objective Chess (Antichess).

Executes Computer-vs-Computer matches to compare AI agents across:
- Win, Loss, and Draw rates
- Nodes generated and nodes expanded
- Alpha-Beta pruning cutoffs
- Search execution time per move
- Effective branching factor
- Average game length
"""

import argparse
import csv
import json
import os
from pathlib import Path
import time
from typing import Dict, Any, List

import chess
import chess.variant

from ..engine.agents import (
    BaseAgent,
    RandomAgent,
    GreedySacrificeAgent,
    MinimaxAgent,
    AlphaBetaAgent,
)
from ..game_manager import create_agent


def run_single_game(
    agent_white: BaseAgent,
    agent_black: BaseAgent,
    max_moves: int = 250,
) -> Dict[str, Any]:
    """
    Simulate a single game between two AI agents until termination or move limit.
    """
    board = chess.variant.AntichessBoard()

    # Trackers for White and Black
    white_stats = {
        "nodes_generated": 0,
        "nodes_expanded": 0,
        "pruning_count": 0,
        "execution_time_ms": 0.0,
        "move_count": 0,
    }
    black_stats = {
        "nodes_generated": 0,
        "nodes_expanded": 0,
        "pruning_count": 0,
        "execution_time_ms": 0.0,
        "move_count": 0,
    }

    move_history: List[str] = []

    while not board.is_game_over() and len(move_history) < max_moves:
        is_white = board.turn == chess.WHITE
        current_agent = agent_white if is_white else agent_black
        stat_tracker = white_stats if is_white else black_stats

        try:
            move, stats = current_agent.get_move(board)
        except Exception:
            break

        stat_tracker["nodes_generated"] += stats.nodes_generated
        stat_tracker["nodes_expanded"] += stats.nodes_expanded
        stat_tracker["pruning_count"] += stats.pruning_count
        stat_tracker["execution_time_ms"] += stats.execution_time_ms
        stat_tracker["move_count"] += 1

        move_history.append(move.uci())
        board.push(move)

    # Determine winner
    # In Antichess: 0 pieces = win, stalemate = win for player whose turn it is
    white_pieces = sum(len(board.pieces(pt, chess.WHITE)) for pt in [1, 2, 3, 4, 5, 6])
    black_pieces = sum(len(board.pieces(pt, chess.BLACK)) for pt in [1, 2, 3, 4, 5, 6])

    if white_pieces == 0:
        winner = "white"
    elif black_pieces == 0:
        winner = "black"
    else:
        outcome = board.outcome(claim_draw=True)
        if outcome and outcome.winner == chess.WHITE:
            winner = "white"
        elif outcome and outcome.winner == chess.BLACK:
            winner = "black"
        elif board.is_variant_win():
            winner = "white" if board.turn == chess.WHITE else "black"
        elif board.is_stalemate():
            winner = "white" if board.turn == chess.WHITE else "black"
        else:
            winner = "draw"

    return {
        "winner": winner,
        "move_count": len(move_history),
        "white_stats": white_stats,
        "black_stats": black_stats,
    }


def run_experiment(
    agent_white_name: str,
    agent_black_name: str,
    num_games: int = 50,
    depth_white: int = 4,
    depth_black: int = 5,
    max_moves: int = 250,
) -> Dict[str, Any]:
    """
    Run num_games between two specified agent configurations and aggregate metrics.
    """
    white_wins = 0
    black_wins = 0
    draws = 0
    total_moves = 0

    total_w_nodes_gen = 0
    total_w_nodes_exp = 0
    total_w_pruning = 0
    total_w_time_ms = 0.0
    total_w_moves = 0

    total_b_nodes_gen = 0
    total_b_nodes_exp = 0
    total_b_pruning = 0
    total_b_time_ms = 0.0
    total_b_moves = 0

    for _ in range(num_games):
        agent_w = create_agent(agent_white_name, depth_white)
        agent_b = create_agent(agent_black_name, depth_black)

        res = run_single_game(agent_w, agent_b, max_moves=max_moves)

        if res["winner"] == "white":
            white_wins += 1
        elif res["winner"] == "black":
            black_wins += 1
        else:
            draws += 1

        total_moves += res["move_count"]

        ws = res["white_stats"]
        total_w_nodes_gen += ws["nodes_generated"]
        total_w_nodes_exp += ws["nodes_expanded"]
        total_w_pruning += ws["pruning_count"]
        total_w_time_ms += ws["execution_time_ms"]
        total_w_moves += ws["move_count"]

        bs = res["black_stats"]
        total_b_nodes_gen += bs["nodes_generated"]
        total_b_nodes_exp += bs["nodes_expanded"]
        total_b_pruning += bs["pruning_count"]
        total_b_time_ms += bs["execution_time_ms"]
        total_b_moves += bs["move_count"]

    def avg(val: float, count: int) -> float:
        return round(val / count, 2) if count > 0 else 0.0

    return {
        "agent_white": agent_white_name,
        "agent_black": agent_black_name,
        "depth_white": depth_white,
        "depth_black": depth_black,
        "total_games": num_games,
        "white_wins": white_wins,
        "black_wins": black_wins,
        "draws": draws,
        "avg_game_length_moves": avg(total_moves, num_games),
        "white_stats": {
            "avg_nodes_generated_per_move": avg(total_w_nodes_gen, total_w_moves),
            "avg_nodes_expanded_per_move": avg(total_w_nodes_exp, total_w_moves),
            "avg_pruning_cutoffs_per_move": avg(total_w_pruning, total_w_moves),
            "avg_execution_time_ms_per_move": avg(total_w_time_ms, total_w_moves),
            "effective_branching_factor": avg(total_w_nodes_gen, total_w_nodes_exp),
        },
        "black_stats": {
            "avg_nodes_generated_per_move": avg(total_b_nodes_gen, total_b_moves),
            "avg_nodes_expanded_per_move": avg(total_b_nodes_exp, total_b_moves),
            "avg_pruning_cutoffs_per_move": avg(total_b_pruning, total_b_moves),
            "avg_execution_time_ms_per_move": avg(total_b_time_ms, total_b_moves),
            "effective_branching_factor": avg(total_b_nodes_gen, total_b_nodes_exp),
        },
    }


def run_all_experiments(num_games: int = 50, output_dir: str = None) -> List[Dict[str, Any]]:
    """
    Run standard evaluation matrix across the 4 agents and export to CSV and JSON.
    """
    matchups = [
        ("random", "random", 1, 1),
        ("random", "greedy", 1, 1),
        ("random", "minimax", 1, 3),
        ("random", "alphabeta", 1, 4),
        ("greedy", "minimax", 1, 3),
        ("greedy", "alphabeta", 1, 4),
        ("minimax", "alphabeta", 3, 4),
        ("minimax", "alphabeta", 3, 3),  # Identical-depth comparison showing pruning power
    ]

    results = []
    print(f"Starting {len(matchups)} experiment configurations ({num_games} games each)...", flush=True)

    for w_name, b_name, d_w, d_b in matchups:
        print(f"Running: {w_name}(d={d_w}) vs {b_name}(d={d_b}) [{num_games} games]...", flush=True)
        res = run_experiment(
            agent_white_name=w_name,
            agent_black_name=b_name,
            num_games=num_games,
            depth_white=d_w,
            depth_black=d_b,
        )
        results.append(res)
        print(f"  -> Result: {w_name} won {res['white_wins']}, {b_name} won {res['black_wins']}, {res['draws']} draws", flush=True)

    # Determine output folder
    if output_dir is None:
        output_dir = Path(__file__).resolve().parent / "results"
    else:
        output_dir = Path(output_dir)

    output_dir.mkdir(parents=True, exist_ok=True)

    # Save JSON
    json_path = output_dir / "experiment_results.json"
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
    print(f"Saved results to {json_path}", flush=True)

    # Save CSV
    csv_path = output_dir / "experiment_results.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow([
            "Agent_White",
            "Depth_White",
            "Agent_Black",
            "Depth_Black",
            "Total_Games",
            "White_Wins",
            "Black_Wins",
            "Draws",
            "Avg_Game_Length",
            "White_Avg_Nodes_Gen",
            "White_Avg_Time_ms",
            "White_Branching_Factor",
            "Black_Avg_Nodes_Gen",
            "Black_Avg_Time_ms",
            "Black_Branching_Factor",
            "Black_Avg_Pruning_Cutoffs",
        ])
        for r in results:
            writer.writerow([
                r["agent_white"],
                r["depth_white"],
                r["agent_black"],
                r["depth_black"],
                r["total_games"],
                r["white_wins"],
                r["black_wins"],
                r["draws"],
                r["avg_game_length_moves"],
                r["white_stats"]["avg_nodes_generated_per_move"],
                r["white_stats"]["avg_execution_time_ms_per_move"],
                r["white_stats"]["effective_branching_factor"],
                r["black_stats"]["avg_nodes_generated_per_move"],
                r["black_stats"]["avg_execution_time_ms_per_move"],
                r["black_stats"]["effective_branching_factor"],
                r["black_stats"]["avg_pruning_cutoffs_per_move"],
            ])
    print(f"Saved CSV summary to {csv_path}", flush=True)

    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run Antichess AI Agent Experiments")
    parser.add_argument("--games", type=int, default=10, help="Number of games per matchup (default: 10)")
    args = parser.parse_args()

    run_all_experiments(num_games=args.games)
