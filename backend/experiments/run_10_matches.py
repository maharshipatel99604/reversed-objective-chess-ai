"""
Script to simulate 10 matches (5 as White, 5 as Black) for every algorithm pair
and display the empirical win/loss/draw rates, search metrics, and analysis.
"""

from backend.experiments.runner import run_experiment

matchups = [
    ("Random", "Greedy", "random", "greedy", 1, 1),
    ("Random", "Minimax", "random", "minimax", 1, 3),
    ("Random", "Alpha-Beta", "random", "alphabeta", 1, 3),
    ("Greedy", "Minimax", "greedy", "minimax", 1, 3),
    ("Greedy", "Alpha-Beta", "greedy", "alphabeta", 1, 3),
    ("Minimax", "Alpha-Beta", "minimax", "alphabeta", 3, 3),
]

print("=== 10-MATCH TOURNAMENT EVALUATION (5 games as White, 5 games as Black) ===\n")

results_summary = []

for name1, name2, a1, a2, d1, d2 in matchups:
    print(f"Simulating {name1} vs {name2} (10 games total)...", flush=True)
    # 5 games with A1 as White, A2 as Black
    res_w1 = run_experiment(a1, a2, num_games=5, depth_white=d1, depth_black=d2)
    # 5 games with A2 as White, A1 as Black
    res_w2 = run_experiment(a2, a1, num_games=5, depth_white=d2, depth_black=d1)

    wins_a1 = res_w1["white_wins"] + res_w2["black_wins"]
    wins_a2 = res_w1["black_wins"] + res_w2["white_wins"]
    draws = res_w1["draws"] + res_w2["draws"]
    avg_len = round((res_w1["avg_game_length_moves"] + res_w2["avg_game_length_moves"]) / 2, 1)

    # Average metrics
    a1_nodes = round((res_w1["white_stats"]["avg_nodes_generated_per_move"] + res_w2["black_stats"]["avg_nodes_generated_per_move"]) / 2, 1)
    a2_nodes = round((res_w1["black_stats"]["avg_nodes_generated_per_move"] + res_w2["white_stats"]["avg_nodes_generated_per_move"]) / 2, 1)

    a1_time = round((res_w1["white_stats"]["avg_execution_time_ms_per_move"] + res_w2["black_stats"]["avg_execution_time_ms_per_move"]) / 2, 2)
    a2_time = round((res_w1["black_stats"]["avg_execution_time_ms_per_move"] + res_w2["white_stats"]["avg_execution_time_ms_per_move"]) / 2, 2)

    item = {
        "pair": f"{name1} vs {name2}",
        "name1": name1,
        "name2": name2,
        "wins1": wins_a1,
        "wins2": wins_a2,
        "draws": draws,
        "avg_len": avg_len,
        "a1_nodes": a1_nodes,
        "a2_nodes": a2_nodes,
        "a1_time": a1_time,
        "a2_time": a2_time,
    }
    results_summary.append(item)

print("\n" + "="*70)
print(f"{'Matchup':<25} | {'Score (10 Matches)':<20} | {'Avg Moves':<10}")
print("="*70)
for r in results_summary:
    score = f"{r['name1']} {r['wins1']} - {r['wins2']} {r['name2']} ({r['draws']}D)"
    print(f"{r['pair']:<25} | {score:<20} | {r['avg_len']:<10}")
print("="*70)
