# Reversed-Objective Chess: Adversarial AI Agent Using Minimax and Alpha-Beta Pruning

[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)](https://fastapi.tiangolo.com/)
[![Tests](https://img.shields.io/badge/pytest-35%20passed-brightgreen.svg)](tests/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

An adversarial AI system and interactive platform playing **Reversed-Objective Chess** (also known as *Antichess*, *Losing Chess*, or *Giveaway Chess*). Built for a college Foundation of Artificial Intelligence (FAI) course project.

In standard chess, having more pieces is an advantage and the goal is to checkmate the enemy King. In Reversed-Objective Chess, the rules are inverted: **a player wins by losing all of their pieces first**, or by having no legal moves left (**stalemate = win**). Furthermore, **captures are strictly mandatory**, completely changing game tree dynamics.

---

## Table of Contents
1. [Core Antichess Rules & Resolved Ambiguities](#core-antichess-rules--resolved-ambiguities)
2. [AI Agents Architecture](#ai-agents-architecture)
3. [Empirical Comparison Metrics](#empirical-comparison-metrics)
4. [Project Structure](#project-structure)
5. [Installation & Setup](#installation--setup)
6. [Running the Web Application](#running-the-web-application)
7. [Running the Experiments](#running-the-experiments)
8. [Running the Test Suite](#running-the-test-suite)
9. [Viva Defense & Theoretical Q&A](#viva-defense--theoretical-qa)
10. [Deployment Guide](#deployment-guide)

---

## Core Antichess Rules & Resolved Ambiguities

Antichess historically has had slight variations across chess servers (FICS, Lichess, ICC). This project enforces the official **FIDE / Lichess standard** implemented via `chess.variant.AntichessBoard`:

| Rule Feature | Standard Chess | Reversed-Objective Chess | Rationale / Viva Defense |
|---|---|---|---|
| **Primary Objective** | Checkmate opponent King | **Lose all your pieces** | Inverts the utility/evaluation function. |
| **Captures** | Optional | **Strictly Mandatory** | If any capture exists, non-capturing moves are strictly illegal. If multiple captures exist, the player may freely choose which one to make. |
| **En Passant** | Optional | **Mandatory** if available | Treated as a capture. If en passant is the only capture available, it must be played. |
| **The King** | Royal, cannot be captured | **Ordinary piece, capturable** | No concept of "check" or "checkmate". Moving into attack is legal. Losing the King does not end the game. |
| **Castling** | Permitted | **Forbidden** | Castling rights do not exist in Antichess (`-` in FEN). |
| **Pawn Promotion** | Q, R, B, N | **Q, R, B, N, or King** | Promoting to a King is often optimal because a King has limited mobility, making it difficult for the opponent to force you to capture them. |
| **Stalemate** | Draw | **Win for stalemated player** | If a player has pieces remaining but has no legal moves on their turn, that player wins immediately. |
| **Draw Conditions** | Repetition, 50-move rule | **Repetition, 50-move rule** | Handled natively by the referee engine. |

---

## AI Agents Architecture

The engine includes 4 distinct agents implementing a unified `BaseAgent` interface:

### 1. `RandomAgent` (Baseline)
- Picks uniformly at random from `board.legal_moves`.
- When captures exist, `legal_moves` contains exclusively captures due to variant enforcement.

### 2. `GreedySacrificeAgent` (1-Ply Heuristic)
- Heuristic agent prioritizing rapid material shedding.
- If captures exist: selects the capture that moves the **highest-value piece** (sacrificing Queen > Rook > Bishop/Knight > Pawn).
- For pawn promotions: always promotes to a **King** (harder for the opponent to capture, stalling opponent traps).

### 3. `MinimaxAgent` (Adversarial Tree Search)
- Implements depth-limited Minimax recursive search.
- Maximizes the evaluation function at MAX plies, minimizes at MIN plies.
- **Inverted Evaluation Function:**
  $$\text{Score} = (\text{Opponent Material} - \text{My Material}) \times 10 + \text{Capture Bonus}$$
  - Fewer own pieces $\rightarrow$ higher score.
  - Terminal win (0 pieces or stalemated) $\rightarrow +\infty$.
  - Terminal loss $\rightarrow -\infty$.

### 4. `AlphaBetaAgent` (Pruning-Optimized Search)
- Enhances Minimax with **Alpha-Beta branch cutoffs**.
- Maintains $[\alpha, \beta]$ search bounds:
  - $\alpha$: Highest score guaranteed to the Maximizer so far.
  - $\beta$: Lowest score guaranteed to the Minimizer so far.
  - Whenever $\beta \le \alpha$, the remaining child subtrees are pruned.
- **Theorem:** Alpha-Beta is mathematically identical to Minimax in decision quality, but visits far fewer nodes ($O(b^{d/2})$ in the best case vs $O(b^d)$ for Minimax).

---

## Empirical Comparison Metrics

The system instruments every search ply with `SearchStats`:
- **Nodes Generated:** Total state nodes created.
- **Nodes Expanded:** Nodes whose legal children were iterated over.
- **Pruning Cutoffs:** Total subtrees eliminated by Alpha-Beta.
- **Execution Time (ms):** Wall-clock calculation time per move.
- **Effective Branching Factor ($b$):** $\frac{\text{Nodes Generated}}{\text{Nodes Expanded}}$.
- **Game Outcome & Length:** Win/loss/draw distribution and average ply count.

---

## Project Structure

```
FAI-Project/
├── backend/
│   ├── __init__.py
│   ├── main.py                  # FastAPI app entry point (CORS + StaticFiles)
│   ├── api.py                   # REST API routes (/api/game/*, /api/experiment/*)
│   ├── game_manager.py          # Session and state orchestration
│   ├── models.py                # Pydantic v2 schemas
│   │
│   ├── engine/
│   │   ├── __init__.py
│   │   ├── evaluation.py        # Inverted heuristic evaluation & piece values
│   │   ├── stats.py             # Performance telemetry dataclass
│   │   └── agents.py            # Random, Greedy, Minimax, AlphaBeta agents
│   │
│   └── experiments/
│       ├── __init__.py
│       ├── runner.py            # Automated Computer-vs-Computer tournament runner
│       └── results/             # Auto-generated results (JSON and CSV)
│
├── frontend/
│   ├── index.html               # Semantic HTML single-page application
│   ├── style.css                # Modern dark-mode styling with wood chessboard
│   └── app.js                   # Board rendering, FEN parsing, and API integration
│
├── tests/
│   ├── __init__.py
│   ├── test_game_rules.py       # 8 tests: Antichess rules & library validation
│   ├── test_evaluation.py       # 5 tests: Inverted heuristic scoring & terminals
│   ├── test_agents.py           # 10 tests: All 4 agents, legality, cutoffs, win detection
│   ├── test_game_manager.py     # 6 tests: Session state, turn order, human Black move
│   └── test_api.py              # 6 tests: REST endpoints & JSON serialization
│
├── requirements.txt             # Python dependencies
├── .gitignore                   # Ignored files (venv, pycache, results)
└── README.md                    # Comprehensive documentation & Viva guide
```

---

## Installation & Setup

### Prerequisites
- Python 3.10+ (tested on Python 3.14)
- Pip package manager

### 1. Clone the repository
```bash
git clone https://github.com/your-username/reversed-objective-chess.git
cd reversed-objective-chess
```

### 2. Create a virtual environment (optional but recommended)
```bash
python -m venv venv
# Windows:
.\venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

---

## Running the Web Application

Launch the FastAPI backend server with Uvicorn:

```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

Open your browser at:
👉 **`http://localhost:8000`**

### Features on the Web Interface:
1. **Play vs AI:**
   - Choose AI agent (Alpha-Beta, Minimax, Greedy, Random).
   - Play as White (move first) or Black (AI makes first move as White).
   - Adjust search depth slider (1 to 6).
   - Click piece $\rightarrow$ highlighted legal moves with green dots (or red rings for forced captures).
   - Pawn promotion modal dialog allowing Queen, Rook, Bishop, Knight, or King.
   - Real-time AI search telemetry panel (time, depth, nodes, pruning count, branching factor).
2. **Experiments Tab:**
   - Run automated head-to-head tournaments between any two agents.
   - Configure search depths and number of games.
   - Interactive summary cards and history table with performance metrics.
3. **Rules & Viva Tab:**
   - Full summary of Antichess rules and viva defense points.

---

## Running the Experiments

To run reproducible batch simulations from the command line:

```bash
# Run 10 games per matchup
python -m backend.experiments.runner --games 10

# Or run 50 games per matchup (for full statistical power)
python -m backend.experiments.runner --games 50
```

Results are automatically saved to:
- `backend/experiments/results/experiment_results.json`
- `backend/experiments/results/experiment_results.csv`

---

## Running the Test Suite

The project includes **35 automated unit and integration tests** covering game rules, heuristics, search agents, session management, and API routes:

```bash
python -m pytest tests/ -v
```

Expected output:
```
tests/test_agents.py ......... [ 28%]
tests/test_api.py ...... [ 45%]
tests/test_evaluation.py ..... [ 60%]
tests/test_game_manager.py ...... [ 77%]
tests/test_game_rules.py ........ [100%]

============================== 35 passed in 3.96s ==============================
```

---

## Viva Defense & Theoretical Q&A

### Q1: Why is Antichess an interesting problem for AI?
> **Answer:** In standard chess, the branching factor is typically ~35. In Antichess, because **captures are compulsory**, when a capture exists the branching factor drops sharply (often to 1–4 legal moves). Conversely, when no captures exist, branching increases. This creates dramatic shifts in game tree structure and makes tactical traps (forcing the opponent into an inescapable chain of captures) decisive.

### Q2: Why is the evaluation function inverted?
> **Answer:** In standard chess, the heuristic is $Score = \text{My Material} - \text{Opponent Material}$. In Antichess, the objective is reversed: having fewer pieces brings the player closer to winning ($0 \text{ pieces} = \text{Win}$). Thus, the evaluation function is $Score = \text{Opponent Material} - \text{My Material}$.

### Q3: How does Alpha-Beta pruning guarantee the exact same move as Minimax?
> **Answer:** Minimax evaluates every leaf node in the search tree. Alpha-Beta maintains the invariant that if the Minimizer already has an option with score $\le \alpha$ (the Maximizer's guaranteed best score), the Maximizer will never allow the game to enter this state. Therefore, exploring the remaining branches cannot change the root decision. Test `test_alphabeta_same_quality_as_minimax` formally verifies this mathematical equivalence.

### Q4: Why can pawns promote to Kings?
> **Answer:** Under international Antichess rules (and `python-chess`), pawn promotion allows King selection. Strategic rationale: a King moves only one square at a time, making it much harder for the opponent to force you to capture their pieces. Promoting to a Queen often backfires because a Queen attacks many squares and can be forced into an unwanted capture spree.

### Q5: How do you handle stalemate?
> **Answer:** Under FIDE / Lichess Antichess rules, **stalemate is a win for the stalemated player**. If a player has no legal moves on their turn, they cannot be forced to capture anything, and the game terminates in their favor immediately.

---

## Deployment Guide

### Option 1: Render / Railway (Fastest)
1. Push repository to GitHub.
2. Create a new **Web Service** pointing to your repository.
3. Set the build command:
   ```bash
   pip install -r requirements.txt
   ```
4. Set the start command:
   ```bash
   uvicorn backend.main:app --host 0.0.0.0 --port $PORT
   ```

### Option 2: Docker Container
Create a `Dockerfile`:
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
```
Build and run:
```bash
docker build -t antichess-ai .
docker run -p 8000:8000 antichess-ai
```

---

## License
MIT License — free for academic and educational use.
