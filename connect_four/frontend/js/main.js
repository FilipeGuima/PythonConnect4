// ------------------------------
// MULTIPLAYER CONNECT 4 FRONTEND
// ------------------------------

const boardDiv = document.getElementById("board");
const errorBox = document.getElementById("error-message");
const player1Card = document.getElementById("player1");
const player2Card = document.getElementById("player2");
const returnBtn = document.getElementById("return-btn");

// ------------------------------
// GAME STATE
// ------------------------------
let board = createEmptyBoard();
let currentPlayer = null;
let gameOver = false;
let playerId = null;
let playerNum = null;
let sessionId = null;
let ws = null;
let sessionPlayerIds = [];
// Removed: let showWinProbability = false;

// ------------------------------
// HELPERS
// ------------------------------
function createEmptyBoard() {
    return Array.from({ length: 6 }, () => Array.from({ length: 7 }, () => 0));
}

function showError(msg) {
    if (!errorBox) return; // Guard clause
    errorBox.style.display = "block";
    errorBox.textContent = msg;
    setTimeout(() => (errorBox.style.display = "none"), 2000);
}

function updatePlayerHighlight() {
    if (!playerNum || !currentPlayer) return;

    if (player1Card) player1Card.classList.remove("active", "winner", "loser");
    if (player2Card) player2Card.classList.remove("active", "winner", "loser");

    if (!gameOver) {
        if (currentPlayer === playerNum) {
            if (playerNum === 1 && player1Card) player1Card.classList.add("active");
            else if (player2Card) player2Card.classList.add("active");
        } else {
            if (playerNum === 1 && player2Card) player2Card.classList.add("active");
            else if (player1Card) player1Card.classList.add("active");
        }
    }
}

function applyWinnerHighlight(winnerNum) {
    if (player1Card) player1Card.classList.remove("active");
    if (player2Card) player2Card.classList.remove("active");

    if (winnerNum === 1) {
        if (player1Card) player1Card.classList.add("winner");
        if (player2Card) player2Card.classList.add("loser");
    } else {
        if (player2Card) player2Card.classList.add("winner");
        if (player1Card) player1Card.classList.add("loser");
    }
}

function showWinnerMessage(winnerNum) {
    const msgBox = document.getElementById("winner-message");
    if (msgBox) {
        msgBox.style.display = "block";
        msgBox.textContent = `Player ${winnerNum} wins!`;
    }

    const actionsBox = document.getElementById("winner-actions");
    if (actionsBox) actionsBox.style.display = "flex";

    if (returnBtn) {
        returnBtn.onclick = () => {
            window.location.href = "http://localhost:5173";
        };
    }
}

// ------------------------------
// ML BACKEND INTEGRATION
// ------------------------------

// Converts JS board to string format ("O A B ...") expected by Python backend
function getGameStateString() {
    // Mapping: 0->O (Empty), 1->A (P1), 2->B (P2)
    const map = { 0: 'O', 1: 'A', 2: 'B' };
    let tokens = [];
    for(let r=0; r<6; r++) {
        for(let c=0; c<7; c++) {
            tokens.push(map[board[r][c]]);
        }
    }
    return tokens.join(" ");
}

function getLegalMovesString() {
    let moves = [];
    for(let c=0; c<7; c++) {
        if(board[0][c] === 0) moves.push(c);
    }
    return moves.join(",");
}

async function fetchWinProbability() {
    // UPDATED: Removed check for !showWinProbability
    if(!sessionId) return;

    const winProbValueEl = document.getElementById("win-prob-value");

    if(gameOver) {
        if(winProbValueEl) winProbValueEl.textContent = "-";
        return;
    }

    const payload = {
        sessionId: sessionId,
        moveNumber: 0,
        AiType: "ML_Test",
        gameState: getGameStateString(),
        legalMoves: getLegalMovesString()
    };

    try {
        // Ensure port 8082 matches your ML service (api_withprob.py)
        const res = await fetch("http://localhost:8082/win-probability", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload)
        });

        if(res.ok) {
            const data = await res.json();

            // Get only MY win probability based on playerNum
            let myProb = 0.5;
            if (playerNum === 1) {
                myProb = data.player1WinProbability;
            } else if (playerNum === 2) {
                myProb = data.player2WinProbability;
            }

            console.log(`[ML] My Win Rate (Player ${playerNum}): ${(myProb * 100).toFixed(1)}%`);

            // Update the display
            if(winProbValueEl) {
                winProbValueEl.textContent = (myProb * 100).toFixed(1) + "%";

                // Apply styling classes based on probability
                winProbValueEl.classList.remove("high", "low", "neutral");
                if(myProb >= 0.6) winProbValueEl.classList.add("high");
                else if(myProb <= 0.4) winProbValueEl.classList.add("low");
                else winProbValueEl.classList.add("neutral");
            }
        } else {
            console.warn("Win prob fetch failed:", res.status);
        }
    } catch(err) {
        console.error("Error fetching win probability:", err);
    }
}

// ------------------------------
// RENDER BOARD
// ------------------------------
function renderBoard() {
    if (!boardDiv) return;
    boardDiv.innerHTML = "";

    for (let r = 0; r < 6; r++) {
        for (let c = 0; c < 7; c++) {
            const cell = document.createElement("div");
            cell.classList.add("cell");

            const token = document.createElement("div");
            token.classList.add("token");

            const val = board[r][c];
            if (val === 1) token.classList.add("player1");
            else if (val === 2) token.classList.add("player2");
            else token.classList.add("empty");

            cell.appendChild(token);

            if (!gameOver) {
                cell.addEventListener("click", () => handleMove(c));
            }

            boardDiv.appendChild(cell);
        }
    }
}

// ------------------------------
// HANDLE MOVE
// ------------------------------
function handleMove(column) {
    if (gameOver) return;

    if (currentPlayer !== playerNum) {
        return showError("It's not your turn!");
    }

    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify({ action: "move", column }));
    }
}

// ------------------------------
// WEBSOCKET SETUP
// ------------------------------
function connectWebSocket() {
    if (!sessionId || !playerId) return showError("Missing sessionId or playerId!");

    ws = new WebSocket(`ws://localhost:8000/ws/connect4/${sessionId}/${playerId}`);

    ws.onopen = () => console.log("Connected to WebSocket!");

    ws.onmessage = (event) => {
        const msg = JSON.parse(event.data);

        if (msg.error) {
            showError(msg.error);
            return;
        }

        // --- update board + game state ---
        if (msg.board) {
            board = msg.board;

            const winner = msg.winner;
            gameOver = winner !== null;

            if (msg.player_ids) sessionPlayerIds = msg.player_ids;

            // Determine your own player number (1 or 2)
            if (!playerNum && sessionPlayerIds.length >= 2) {
                const [pA, pB] = sessionPlayerIds;
                playerNum = (playerId === pA ? 1 : 2);
            }

            if (msg.current_player_id && sessionPlayerIds.length >= 2) {
                const [pA, pB] = sessionPlayerIds;
                currentPlayer = (msg.current_player_id === pA ? 1 : 2);
            }

            renderBoard();

            // --- TRIGGER ML PREDICTION AUTOMATICALLY ---
            fetchWinProbability();

            // --- WINNER HANDLING ---
            if (winner !== null) {
                gameOver = true;
                const dynamicDifficultyBtn = document.getElementById("dynamic-difficulty-btn");
                if (dynamicDifficultyBtn) {
                    dynamicDifficultyBtn.style.display = "none";
                }

                if (winner === 0) {
                    const msgBox = document.getElementById("winner-message");
                    if (msgBox) {
                        msgBox.style.display = "block";
                        msgBox.textContent = `It's a draw!`;
                    }
                    if (player1Card) player1Card.classList.remove("active");
                    if (player2Card) player2Card.classList.remove("active");
                    if (returnBtn) returnBtn.style.display = "block";
                    return;
                }

                const winnerNum = winner;
                applyWinnerHighlight(winnerNum);
                showWinnerMessage(winnerNum);
                if (returnBtn) returnBtn.style.display = "block";

            } else {
                updatePlayerHighlight();
            }
        }
    };

    ws.onclose = () => console.log("WebSocket disconnected");
    ws.onerror = (err) => console.error("WebSocket error:", err);
}

// ------------------------------
// AUTO-CONNECT FROM URL
// ------------------------------
function autoConnectFromURL() {
    const urlParams = new URLSearchParams(window.location.search);
    sessionId = urlParams.get("sessionId");
    playerId = urlParams.get("playerId");

    if (sessionId && playerId) {
        board = createEmptyBoard();
        gameOver = false;
        playerNum = null;
        sessionPlayerIds = [];
        renderBoard();
        updatePlayerHighlight();
        connectWebSocket();
    } else {
        showError("Missing sessionId or playerId in URL");
    }
}

if(returnBtn) {
    returnBtn.onclick = () => {
        window.location.href = "http://localhost:5173/";
    };
}

const dynamicDifficultyBtn = document.getElementById("dynamic-difficulty-btn");

if (dynamicDifficultyBtn) {
    dynamicDifficultyBtn.addEventListener("click", async () => {
        if (!sessionId) return showError("Missing sessionId!");

        try {
            const response = await fetch(`http://localhost:8000/api/sessions/${sessionId}/toggle_dynamic_difficulty`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
            });

            const data = await response.json();

            if (data.dynamic_difficulty) {
                dynamicDifficultyBtn.textContent = "Dynamic Difficulty: ON";
                dynamicDifficultyBtn.classList.add("active");
            } else {
                dynamicDifficultyBtn.textContent = "Dynamic Difficulty: OFF";
                dynamicDifficultyBtn.classList.remove("active");
            }
        } catch (err) {
            showError("Failed to toggle dynamic difficulty");
            console.error(err);
        }
    });
}

// ------------------------------
// INITIALIZE
// ------------------------------
document.addEventListener("DOMContentLoaded", () => {
    autoConnectFromURL();
});