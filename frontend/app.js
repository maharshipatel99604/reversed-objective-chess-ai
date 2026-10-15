/**
 * Reversed-Objective Chess (Antichess) - Interactive Frontend Engine
 * Vanilla JavaScript implementation for board rendering, move generation,
 * API communication, telemetry display, and tournament experiments.
 */

// Global State
const state = {
    gameId: null,
    fen: "rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w - - 0 1",
    turn: "white",
    legalMoves: [],
    selectedSquare: null,
    humanColor: "white",
    moveHistory: [],
    isGameOver: false,
    isThinking: false,
    lastMove: null,
    pendingPromotion: null, // { from: 'e7', to: 'e8' }
    experimentHistory: [],
};

// SVG piece images (Cburnett set, exported from python-chess into assets/pieces/).
// File names follow the pattern: <color><PIECE>.svg, e.g. "wK.svg", "bN.svg".
// FEN uses uppercase letters for White and lowercase for Black.
function pieceImagePath(pieceChar) {
    const color = pieceChar === pieceChar.toUpperCase() ? "w" : "b";
    return `assets/pieces/${color}${pieceChar.toUpperCase()}.svg`;
}

const PIECE_NAMES = { p: "Pawn", n: "Knight", b: "Bishop", r: "Rook", q: "Queen", k: "King" };

// ============================================================================
// Initialization & Tab Navigation
// ============================================================================

document.addEventListener("DOMContentLoaded", () => {
    setupTabs();
    setupEventListeners();
    renderBoard();
});

function setupTabs() {
    const tabButtons = document.querySelectorAll(".tab-button");
    const tabPanes = document.querySelectorAll(".tab-pane");

    tabButtons.forEach((btn) => {
        btn.addEventListener("click", () => {
            tabButtons.forEach((b) => b.classList.remove("active"));
            tabPanes.forEach((p) => p.classList.remove("active"));

            btn.classList.add("active");
            const targetId = btn.getAttribute("data-tab");
            const targetPane = document.getElementById(targetId);
            if (targetPane) {
                targetPane.classList.add("active");
            }
        });
    });
}

function setupEventListeners() {
    // Search depth slider feedback in Game Setup
    const depthInput = document.getElementById("depth-input");
    const depthVal = document.getElementById("depth-val");
    if (depthInput && depthVal) {
        depthInput.addEventListener("input", (e) => {
            depthVal.textContent = e.target.value;
        });
    }

    // Agent dropdown hints
    const agentSelect = document.getElementById("agent-select");
    const agentHint = document.getElementById("agent-hint");
    if (agentSelect && agentHint) {
        const hints = {
            alphabeta: "Prunes irrelevant branches; searches deepest within same CPU time.",
            minimax: "Full game tree expansion without branch cutoffs.",
            greedy: "Prioritizes moves sacrificing highest-value own material.",
            random: "Picks uniformly at random among all legal moves.",
        };
        agentSelect.addEventListener("change", (e) => {
            agentHint.textContent = hints[e.target.value] || "";
        });
    }

    // New Game button
    const btnNewGame = document.getElementById("btn-new-game");
    if (btnNewGame) {
        btnNewGame.addEventListener("click", startNewGame);
    }

    // Promotion Modal Choices
    const promoButtons = document.querySelectorAll(".promo-choice-btn");
    promoButtons.forEach((btn) => {
        btn.addEventListener("click", () => {
            const pieceCode = btn.getAttribute("data-piece");
            completePromotion(pieceCode);
        });
    });

    // Cancel Promotion
    const btnCancelPromo = document.getElementById("btn-cancel-promo");
    if (btnCancelPromo) {
        btnCancelPromo.addEventListener("click", () => {
            state.pendingPromotion = null;
            state.selectedSquare = null;
            hidePromotionModal();
            renderBoard();
        });
    }

    // Experiment Depth Sliders & Agent Selectors
    const expWDepth = document.getElementById("exp-white-depth");
    const expWVal = document.getElementById("exp-white-depth-val");
    if (expWDepth && expWVal) {
        expWDepth.addEventListener("input", (e) => {
            expWVal.textContent = e.target.value;
            updateEstimatedTime();
        });
    }

    const expBDepth = document.getElementById("exp-black-depth");
    const expBVal = document.getElementById("exp-black-depth-val");
    if (expBDepth && expBVal) {
        expBDepth.addEventListener("input", (e) => {
            expBVal.textContent = e.target.value;
            updateEstimatedTime();
        });
    }

    const expWAgent = document.getElementById("exp-white-agent");
    if (expWAgent) {
        expWAgent.addEventListener("change", updateEstimatedTime);
    }

    const expBAgent = document.getElementById("exp-black-agent");
    if (expBAgent) {
        expBAgent.addEventListener("change", updateEstimatedTime);
    }

    const expNumGames = document.getElementById("exp-num-games");
    if (expNumGames) {
        expNumGames.addEventListener("input", updateEstimatedTime);
        expNumGames.addEventListener("change", updateEstimatedTime);
    }

    // Initialize estimated time on load
    updateEstimatedTime();

    // Run Experiment button
    const btnRunExp = document.getElementById("btn-run-experiment");
    if (btnRunExp) {
        btnRunExp.addEventListener("click", runExperiment);
    }

    // Clear Experiment History button
    const btnClearExp = document.getElementById("btn-clear-exp-history");
    if (btnClearExp) {
        btnClearExp.addEventListener("click", clearExperimentHistory);
    }
}

// ============================================================================
// Board Rendering & FEN Parsing
// ============================================================================

function parseFEN(fen) {
    const board = Array(8).fill(null).map(() => Array(8).fill(null));
    if (!fen) return board;

    const parts = fen.split(" ");
    const rows = parts[0].split("/");

    for (let r = 0; r < 8; r++) {
        let c = 0;
        for (const ch of rows[r]) {
            if (ch >= "1" && ch <= "8") {
                c += parseInt(ch, 10);
            } else {
                board[r][c] = ch;
                c++;
            }
        }
    }
    return board;
}

function renderBoard() {
    const boardEl = document.getElementById("chess-board");
    const rankLeft = document.getElementById("rank-labels-left");
    const rankRight = document.getElementById("rank-labels-right");
    const fileBottom = document.getElementById("file-labels-bottom");

    if (!boardEl) return;
    boardEl.innerHTML = "";

    const grid = parseFEN(state.fen);
    const isFlipped = state.humanColor === "black";

    // Setup coordinate labels
    const ranks = isFlipped ? ["1", "2", "3", "4", "5", "6", "7", "8"] : ["8", "7", "6", "5", "4", "3", "2", "1"];
    const files = isFlipped ? ["h", "g", "f", "e", "d", "c", "b", "a"] : ["a", "b", "c", "d", "e", "f", "g", "h"];

    if (rankLeft) rankLeft.innerHTML = ranks.map((r) => `<span>${r}</span>`).join("");
    if (rankRight) rankRight.innerHTML = ranks.map((r) => `<span>${r}</span>`).join("");
    if (fileBottom) fileBottom.innerHTML = files.map((f) => `<span>${f}</span>`).join("");

    // Identify destinations from currently selected square
    const legalDests = getLegalDestsForSelected();

    // Check last move squares for highlighting
    let lastFrom = null;
    let lastTo = null;
    if (state.lastMove && state.lastMove.length >= 4) {
        lastFrom = state.lastMove.substring(0, 2);
        lastTo = state.lastMove.substring(2, 4);
    }

    for (let displayRow = 0; displayRow < 8; displayRow++) {
        for (let displayCol = 0; displayCol < 8; displayCol++) {
            const actualRow = isFlipped ? 7 - displayRow : displayRow;
            const actualCol = isFlipped ? 7 - displayCol : displayCol;

            const squareName = `${String.fromCharCode(97 + actualCol)}${8 - actualRow}`;
            const pieceChar = grid[actualRow][actualCol];

            const squareDiv = document.createElement("div");
            squareDiv.className = "square";
            squareDiv.dataset.square = squareName;

            // Checkerboard light/dark
            const isLight = (actualRow + actualCol) % 2 === 0;
            squareDiv.classList.add(isLight ? "light" : "dark");

            // Selected highlight
            if (state.selectedSquare === squareName) {
                squareDiv.classList.add("selected");
            }

            // Last move highlight
            if (squareName === lastFrom || squareName === lastTo) {
                squareDiv.classList.add("last-move");
            }

            // Legal move destinations
            if (legalDests.has(squareName)) {
                if (pieceChar) {
                    squareDiv.classList.add("has-legal-capture");
                } else {
                    squareDiv.classList.add("has-legal-move");
                }
            }

            // Render Piece as an SVG image
            if (pieceChar) {
                const pieceImg = document.createElement("img");
                pieceImg.className = "piece";
                pieceImg.src = pieceImagePath(pieceChar);
                pieceImg.alt = PIECE_NAMES[pieceChar.toLowerCase()] || "";
                pieceImg.draggable = false;
                squareDiv.appendChild(pieceImg);
            }

            // Square Click Handler
            squareDiv.addEventListener("click", () => handleSquareClick(squareName, pieceChar));

            boardEl.appendChild(squareDiv);
        }
    }
}

function getLegalDestsForSelected() {
    const dests = new Set();
    if (!state.selectedSquare || !state.legalMoves) return dests;

    for (const move of state.legalMoves) {
        if (move.startsWith(state.selectedSquare)) {
            const dest = move.substring(2, 4);
            dests.add(dest);
        }
    }
    return dests;
}

// ============================================================================
// Move Handling & Human Interaction
// ============================================================================

function handleSquareClick(squareName, pieceChar) {
    if (state.isGameOver || state.isThinking || !state.gameId) return;

    // Is it human player's turn?
    if (state.turn !== state.humanColor) return;

    // Case 1: An initial square is selected, and clicking a legal destination
    if (state.selectedSquare) {
        const legalDests = getLegalDestsForSelected();
        if (legalDests.has(squareName)) {
            executeMoveOrPromptPromotion(state.selectedSquare, squareName);
            return;
        }
    }

    // Case 2: Selecting a piece owned by the human player
    if (pieceChar) {
        const isWhitePiece = pieceChar === pieceChar.toUpperCase();
        const pieceColor = isWhitePiece ? "white" : "black";

        if (pieceColor === state.humanColor) {
            // Check if this piece has any legal moves
            const hasMoves = state.legalMoves.some((m) => m.startsWith(squareName));
            if (hasMoves) {
                state.selectedSquare = squareName;
                renderBoard();
                return;
            }
        }
    }

    // Case 3: Deselecting
    state.selectedSquare = null;
    renderBoard();
}

function executeMoveOrPromptPromotion(fromSquare, toSquare) {
    // Check if any matching legal move involves a promotion
    const promoMoves = state.legalMoves.filter(
        (m) => m.startsWith(`${fromSquare}${toSquare}`) && m.length === 5
    );

    if (promoMoves.length > 0) {
        // Pawn Promotion required
        state.pendingPromotion = { from: fromSquare, to: toSquare };
        showPromotionModal();
    } else {
        // Standard Move
        const uciMove = `${fromSquare}${toSquare}`;
        submitHumanMove(uciMove);
    }
}

function completePromotion(pieceCode) {
    if (!state.pendingPromotion) return;
    const { from, to } = state.pendingPromotion;
    const uciMove = `${from}${to}${pieceCode.toLowerCase()}`;
    hidePromotionModal();
    state.pendingPromotion = null;
    submitHumanMove(uciMove);
}

function showPromotionModal() {
    // Show the promotion choices in the human player's own colour
    ["q", "r", "b", "n", "k"].forEach((code) => {
        const slot = document.getElementById(`promo-sym-${code}`);
        if (!slot) return;
        const pieceChar = state.humanColor === "white" ? code.toUpperCase() : code;
        slot.innerHTML = `<img src="${pieceImagePath(pieceChar)}" alt="${PIECE_NAMES[code]}" draggable="false">`;
    });
    const modal = document.getElementById("promotion-modal");
    if (modal) modal.classList.remove("hidden");
}

function hidePromotionModal() {
    const modal = document.getElementById("promotion-modal");
    if (modal) modal.classList.add("hidden");
}

// ============================================================================
// API Calls
// ============================================================================

async function startNewGame() {
    const agent = document.getElementById("agent-select").value;
    const humanColor = document.getElementById("color-select").value;
    const depth = parseInt(document.getElementById("depth-input").value, 10);

    setThinking(true, "Initializing game...");

    try {
        const response = await fetch("/api/game/new", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ agent, human_color: humanColor, depth }),
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || "Failed to start game");
        }

        const data = await response.json();
        applyGameState(data, humanColor);
        updateAgentTag(agent, depth);
    } catch (error) {
        showStatusMessage(`Error: ${error.message}`, "banner-info");
    } finally {
        setThinking(false);
    }
}

async function submitHumanMove(uciMove) {
    setThinking(true, "AI is computing optimal counter-move...");

    try {
        const response = await fetch(`/api/game/${state.gameId}/move`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ move: uciMove }),
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || "Move rejected by referee");
        }

        const data = await response.json();
        applyGameState(data, state.humanColor);
    } catch (error) {
        showStatusMessage(`Illegal move: ${error.message}`, "banner-info");
    } finally {
        setThinking(false);
    }
}

function applyGameState(data, humanColor) {
    state.gameId = data.game_id;
    state.fen = data.fen;
    state.turn = data.turn;
    state.legalMoves = data.legal_moves || [];
    state.lastMove = data.last_move;
    state.selectedSquare = null;
    state.isGameOver = data.game_over;
    state.humanColor = humanColor || state.humanColor;
    state.moveHistory = data.move_history || [];

    // Telemetry
    if (data.ai_stats) {
        updateTelemetry(data.ai_stats);
    }

    // Move History Display
    updateMoveHistory(state.moveHistory);

    // Meta Pills
    document.getElementById("meta-player-color").textContent = capitalize(state.humanColor);
    document.getElementById("meta-current-turn").textContent = capitalize(state.turn);
    document.getElementById("meta-move-count").textContent = state.moveHistory.length;

    // Badges in player bars
    const isHumanWhite = state.humanColor === "white";
    document.getElementById("bottom-player-badge").textContent = isHumanWhite ? "White" : "Black";
    document.getElementById("top-player-badge").textContent = isHumanWhite ? "Black" : "White";

    // Alert for Mandatory Captures
    const hasMandatoryCapture = state.legalMoves.some((m) => {
        // In Antichess, if any capture is legal, ALL legal moves are captures
        // We can inspect whether the target square has a piece or if there's en passant
        return true; // If legalMoves are filtered, any move could be capture
    });
    const captureAlert = document.getElementById("capture-alert");
    if (captureAlert) {
        // Check if current board turn has forced captures
        const fenGrid = parseFEN(state.fen);
        const hasCapturesOnBoard = state.legalMoves.some(m => {
            const dest = m.substring(2, 4);
            const r = 8 - parseInt(dest[1], 10);
            const c = dest.charCodeAt(0) - 97;
            return fenGrid[r][c] !== null;
        });
        if (hasCapturesOnBoard && !state.isGameOver && state.turn === state.humanColor) {
            captureAlert.classList.remove("hidden");
        } else {
            captureAlert.classList.add("hidden");
        }
    }

    // Status / Game Over
    const resultBanner = document.getElementById("game-result-banner");
    const resultTitle = document.getElementById("result-title");
    const resultDesc = document.getElementById("result-desc");

    if (state.isGameOver) {
        if (resultBanner) resultBanner.classList.remove("hidden");
        const winner = data.winner;
        if (winner === state.humanColor) {
            resultTitle.textContent = "🎉 Victory!";
            resultDesc.textContent = `You lost all your pieces first and won the Antichess match!`;
            showStatusMessage("Game Over — You Won!", "banner-success");
        } else if (winner === "draw") {
            resultTitle.textContent = "🤝 Draw";
            resultDesc.textContent = "The game ended in a draw (repetition or 50-move rule).";
            showStatusMessage("Game Over — Draw", "banner-info");
        } else {
            resultTitle.textContent = "💀 Defeat";
            resultDesc.textContent = "The AI successfully shed all its pieces before you.";
            showStatusMessage("Game Over — AI Won!", "banner-info");
        }
    } else {
        if (resultBanner) resultBanner.classList.add("hidden");
        if (state.turn === state.humanColor) {
            showStatusMessage("Your turn to move", "banner-info");
        } else {
            showStatusMessage("AI is thinking...", "banner-info");
        }
    }

    renderBoard();
}

function setThinking(isThinking, message = "") {
    state.isThinking = isThinking;
    const spinner = document.getElementById("status-spinner");
    if (spinner) {
        if (isThinking) spinner.classList.remove("hidden");
        else spinner.classList.add("hidden");
    }
    if (message) {
        showStatusMessage(message, "banner-info");
    }
}

function showStatusMessage(msg, bannerClass = "banner-info") {
    const statusMsg = document.getElementById("status-message");
    const banner = document.getElementById("status-banner");
    if (statusMsg) statusMsg.textContent = msg;
    if (banner) {
        banner.className = `status-banner ${bannerClass}`;
    }
}

function updateTelemetry(stats) {
    const timeEl = document.getElementById("stat-time");
    if (!timeEl) return; // Telemetry card removed from UI
    timeEl.textContent = `${stats.execution_time_ms} ms`;
    const depthEl = document.getElementById("stat-depth");
    if (depthEl) depthEl.textContent = stats.max_depth_reached || "--";
    const nodesGenEl = document.getElementById("stat-nodes-gen");
    if (nodesGenEl) nodesGenEl.textContent = (stats.nodes_generated || 0).toLocaleString();
    const nodesExpEl = document.getElementById("stat-nodes-exp");
    if (nodesExpEl) nodesExpEl.textContent = (stats.nodes_expanded || 0).toLocaleString();
    const pruningEl = document.getElementById("stat-pruning");
    if (pruningEl) pruningEl.textContent = (stats.pruning_count || 0).toLocaleString();
    const branchingEl = document.getElementById("stat-branching");
    if (branchingEl) branchingEl.textContent = stats.branching_factor ? stats.branching_factor.toFixed(2) : "0.00";
}

function updateAgentTag(agentName, depth) {
    const tag = document.getElementById("ai-agent-tag");
    if (!tag) return;
    const names = {
        alphabeta: `Alpha-Beta (d=${depth})`,
        minimax: `Minimax (d=${depth})`,
        greedy: "Greedy Heuristic",
        random: "Random Baseline",
    };
    tag.textContent = names[agentName] || agentName;
}

function updateMoveHistory(history) {
    const listEl = document.getElementById("move-history-list");
    const countEl = document.getElementById("history-count");
    if (!listEl) return;

    if (!history || history.length === 0) {
        listEl.innerHTML = '<div class="empty-history-text">No moves played yet</div>';
        if (countEl) countEl.textContent = "0 moves";
        return;
    }

    if (countEl) countEl.textContent = `${history.length} move${history.length > 1 ? "s" : ""}`;

    let html = "";
    for (let i = 0; i < history.length; i += 2) {
        const moveNum = Math.floor(i / 2) + 1;
        const whiteMove = history[i] || "";
        const blackMove = history[i + 1] || "";
        html += `
            <div class="history-row">
                <span class="col-num">${moveNum}.</span>
                <span class="col-move">${whiteMove}</span>
                <span class="col-move">${blackMove}</span>
            </div>
        `;
    }
    listEl.innerHTML = html;
    listEl.scrollTop = listEl.scrollHeight;
}

// ============================================================================
// Tournament / Testing Execution & Computation Time Estimation
// ============================================================================

/**
 * Heuristic lookup of average move time (in ms) by agent & search depth.
 * Minimax grows with b^d where b ~ 12-15 in Antichess.
 * Alpha-Beta grows with b^(d/2) in well-ordered trees.
 */
function estimateMoveTimeMs(agent, depth) {
    if (agent === "random") return 0.05;
    if (agent === "greedy") return 0.1;
    if (agent === "alphabeta") {
        const lut = { 1: 0.1, 2: 1.0, 3: 15.0, 4: 45.0, 5: 180.0, 6: 800.0 };
        return lut[depth] || 50.0;
    }
    if (agent === "minimax") {
        // Exponential without pruning: d=3 ~150ms, d=4 ~2500ms, d=5 ~35000ms
        const lut = { 1: 0.1, 2: 5.0, 3: 150.0, 4: 2500.0, 5: 35000.0, 6: 450000.0 };
        return lut[depth] || 250.0;
    }
    return 10.0;
}

function updateEstimatedTime() {
    const agentWhite = document.getElementById("exp-white-agent")?.value || "minimax";
    const depthWhite = parseInt(document.getElementById("exp-white-depth")?.value, 10) || 3;
    const agentBlack = document.getElementById("exp-black-agent")?.value || "alphabeta";
    const depthBlack = parseInt(document.getElementById("exp-black-depth")?.value, 10) || 3;
    const numGames = parseInt(document.getElementById("exp-num-games")?.value, 10) || 10;

    // Show/hide depth sliders if agent doesn't require depth
    const wDepthGroup = document.getElementById("exp-white-depth-group");
    const bDepthGroup = document.getElementById("exp-black-depth-group");
    if (wDepthGroup) {
        wDepthGroup.style.display = (agentWhite === "random" || agentWhite === "greedy") ? "none" : "block";
    }
    if (bDepthGroup) {
        bDepthGroup.style.display = (agentBlack === "random" || agentBlack === "greedy") ? "none" : "block";
    }

    const tWhite = estimateMoveTimeMs(agentWhite, depthWhite);
    const tBlack = estimateMoveTimeMs(agentBlack, depthBlack);

    // Antichess matches average ~36 half-moves (18 per side)
    const perGameMs = 18 * tWhite + 18 * tBlack + 15;
    const totalSec = (perGameMs * numGames) / 1000;

    const valEl = document.getElementById("estimate-time-val");
    const noteEl = document.getElementById("estimate-time-note");
    if (!valEl || !noteEl) return;

    if (totalSec < 1) {
        valEl.textContent = "< 1 second";
        noteEl.textContent = "⚡ Instantaneous execution";
        noteEl.style.color = "var(--accent)";
    } else if (totalSec < 5) {
        const lo = Math.max(1, Math.round(totalSec));
        const hi = Math.max(2, Math.round(totalSec * 1.3));
        valEl.textContent = `~${lo}–${hi} seconds`;
        noteEl.textContent = "⚡ Very fast benchmark";
        noteEl.style.color = "var(--accent)";
    } else if (totalSec < 20) {
        valEl.textContent = `~${Math.round(totalSec)}–${Math.round(totalSec * 1.3)} seconds`;
        noteEl.textContent = "⚡ Fast benchmark";
        noteEl.style.color = "var(--accent)";
    } else if (totalSec < 60) {
        valEl.textContent = `~${Math.round(totalSec)}–${Math.round(totalSec * 1.3)} seconds`;
        noteEl.textContent = "⏳ Moderate computation";
        noteEl.style.color = "#d97706";
    } else if (totalSec < 300) {
        valEl.textContent = `~${(totalSec / 60).toFixed(1)}–${((totalSec * 1.3) / 60).toFixed(1)} minutes`;
        noteEl.textContent = "⚠️ Heavy computation (Minimax without pruning)";
        noteEl.style.color = "#ea580c";
    } else {
        valEl.textContent = `> 5 minutes`;
        noteEl.textContent = "🚨 Extremely heavy! Reduce depth or games";
        noteEl.style.color = "#dc2626";
    }
}

async function runExperiment() {
    const agentWhite = document.getElementById("exp-white-agent").value;
    const depthWhite = parseInt(document.getElementById("exp-white-depth").value, 10);
    const agentBlack = document.getElementById("exp-black-agent").value;
    const depthBlack = parseInt(document.getElementById("exp-black-depth").value, 10);
    const numGames = parseInt(document.getElementById("exp-num-games").value, 10) || 10;

    const loadingCard = document.getElementById("exp-loading-card");
    const summaryRow = document.getElementById("exp-summary-cards");
    const detailP = document.getElementById("exp-loading-detail");
    const timerVal = document.getElementById("loading-timer-val");

    if (loadingCard) loadingCard.classList.remove("hidden");
    if (summaryRow) summaryRow.classList.add("hidden");
    if (detailP) detailP.textContent = `Simulating ${numGames} matches: ${capitalize(agentWhite)} vs ${capitalize(agentBlack)}...`;
    if (timerVal) timerVal.textContent = "0.0s";

    const startTime = performance.now();
    const timerInterval = setInterval(() => {
        const elapsed = ((performance.now() - startTime) / 1000).toFixed(1);
        const tv = document.getElementById("loading-timer-val");
        if (tv) tv.textContent = `${elapsed}s`;
    }, 100);

    try {
        const response = await fetch("/api/experiment/run", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
                agent_white: agentWhite,
                agent_black: agentBlack,
                depth_white: depthWhite,
                depth_black: depthBlack,
                num_games: numGames,
            }),
        });

        if (!response.ok) {
            const err = await response.json();
            throw new Error(err.detail || "Failed to execute experiment");
        }

        const result = await response.json();
        result.elapsed_sec = ((performance.now() - startTime) / 1000).toFixed(1);
        displayExperimentResult(result);
    } catch (error) {
        alert(`Test execution failed: ${error.message}`);
    } finally {
        clearInterval(timerInterval);
        if (loadingCard) loadingCard.classList.add("hidden");
    }
}

function displayExperimentResult(res) {
    const summaryRow = document.getElementById("exp-summary-cards");
    if (summaryRow) summaryRow.classList.remove("hidden");

    // Populate Top Summaries
    document.getElementById("summary-white-label").textContent = `${capitalize(res.agent_white)} (W)`;
    document.getElementById("summary-white-wins").textContent = res.white_wins;
    const wRate = ((res.white_wins / res.total_games) * 100).toFixed(1);
    document.getElementById("summary-white-rate").textContent = `${wRate}% win rate`;

    document.getElementById("summary-black-label").textContent = `${capitalize(res.agent_black)} (B)`;
    document.getElementById("summary-black-wins").textContent = res.black_wins;
    const bRate = ((res.black_wins / res.total_games) * 100).toFixed(1);
    document.getElementById("summary-black-rate").textContent = `${bRate}% win rate`;

    document.getElementById("summary-draws").textContent = res.draws;
    const dRate = ((res.draws / res.total_games) * 100).toFixed(1);
    document.getElementById("summary-draw-rate").textContent = `${dRate}% draw rate`;

    document.getElementById("summary-avg-length").textContent = res.avg_game_length_moves;

    // Computation Time Summary Card
    const totalTimeEl = document.getElementById("summary-total-time");
    if (totalTimeEl) totalTimeEl.textContent = `${res.elapsed_sec || 0.0}s`;

    const avgMoveMs = ((res.white_stats.avg_execution_time_ms + res.black_stats.avg_execution_time_ms) / 2).toFixed(1);
    const avgMoveEl = document.getElementById("summary-avg-time-move");
    if (avgMoveEl) avgMoveEl.textContent = `${avgMoveMs} ms / move`;

    // Add to Table
    state.experimentHistory.unshift(res);
    renderExperimentTable();
}

function renderExperimentTable() {
    const tbody = document.getElementById("exp-results-tbody");
    if (!tbody) return;

    if (state.experimentHistory.length === 0) {
        tbody.innerHTML = `
            <tr class="no-data-row">
                <td colspan="10">No tests run yet. Configure test parameters above and click "Launch Test".</td>
            </tr>
        `;
        return;
    }

    tbody.innerHTML = state.experimentHistory
        .map((r, idx) => {
            const effMetric = r.black_stats.avg_pruning_cutoffs_per_move > 0
                ? `Pruning: ~${r.black_stats.avg_pruning_cutoffs_per_move}/mv | BF: ${r.black_stats.effective_branching_factor}`
                : `Avg Nodes: ~${r.white_stats.avg_nodes_generated_per_move}/mv`;

            const avgMoveMs = ((r.white_stats.avg_execution_time_ms + r.black_stats.avg_execution_time_ms) / 2).toFixed(1);
            const timeCell = `
                <div>
                    <strong style="font-family: var(--font-mono); color: var(--accent); font-size: 0.95rem;">${r.elapsed_sec ? r.elapsed_sec + 's' : '--'}</strong>
                    <small style="color: var(--text-muted); display: block; font-size: 0.72rem;">~${avgMoveMs} ms/move</small>
                </div>
            `;

            return `
                <tr>
                    <td><strong>#${state.experimentHistory.length - idx}</strong></td>
                    <td>${capitalize(r.agent_white)} (d=${r.depth_white})</td>
                    <td>${capitalize(r.agent_black)} (d=${r.depth_black})</td>
                    <td>${r.total_games}</td>
                    <td style="color: #2563eb; font-weight: 700;">${r.white_wins}</td>
                    <td style="color: #dc2626; font-weight: 700;">${r.black_wins}</td>
                    <td>${r.draws}</td>
                    <td>${r.avg_game_length_moves}</td>
                    <td>${timeCell}</td>
                    <td><small style="color: var(--text-secondary); font-family: var(--font-mono);">${effMetric}</small></td>
                </tr>
            `;
        })
        .join("");
}

function clearExperimentHistory() {
    state.experimentHistory = [];
    renderExperimentTable();
    const summaryRow = document.getElementById("exp-summary-cards");
    if (summaryRow) summaryRow.classList.add("hidden");
}

function capitalize(str) {
    if (!str) return "";
    return str.charAt(0).toUpperCase() + str.slice(1);
}

