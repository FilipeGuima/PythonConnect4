// ------------------------------
// MULTIPLAYER CONNECT 4 FRONTEND
// ------------------------------

const boardDiv = document.getElementById("board");
const errorBox = document.getElementById("error-message");
const player1Card = document.getElementById("player1");
const player2Card = document.getElementById("player2");
const returnBtn = document.getElementById("return-btn");
const player1WinProb = document.getElementById("player1-win-prob");
const player2WinProb = document.getElementById("player2-win-prob");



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

// ------------------------------
// HELPERS
// ------------------------------
function createEmptyBoard() {
    return Array.from({ length: 6 }, () => Array.from({ length: 7 }, () => 0));
}

function showError(msg) {
    errorBox.style.display = "block";
    errorBox.textContent = msg;
    setTimeout(() => (errorBox.style.display = "none"), 2000);
}

function updatePlayerHighlight() {
    if (!playerNum || !currentPlayer) return;

    player1Card.classList.remove("active", "winner", "loser");
    player2Card.classList.remove("active", "winner", "loser");

    if (!gameOver) {
        if (currentPlayer === playerNum) {
            if (playerNum === 1) player1Card.classList.add("active");
            else player2Card.classList.add("active");
        } else {
            if (playerNum === 1) player2Card.classList.add("active");
            else player1Card.classList.add("active");
        }
    }
}

function updateWinProbability(player1Prob, player2Prob) {
    if (player1Prob !== null && player1Prob !== undefined) {
        const p1Percent = (player1Prob * 100).toFixed(1);
        player1WinProb.textContent = `Win: ${p1Percent}%`;
    }

    if (player2Prob !== null && player2Prob !== undefined) {
        const p2Percent = (player2Prob * 100).toFixed(1);
        player2WinProb.textContent = `Win: ${p2Percent}%`;
    }
}

function applyWinnerHighlight(winnerNum) {
    player1Card.classList.remove("active");
    player2Card.classList.remove("active");

    if (winnerNum === 1) {
        player1Card.classList.add("winner");
        player2Card.classList.add("loser");
    } else {
        player2Card.classList.add("winner");
        player1Card.classList.add("loser");
    }
}

function showWinnerMessage(winnerNum) {
    const msgBox = document.getElementById("winner-message");
    console.log(winnerNum)
    msgBox.style.display = "block";
    msgBox.textContent = `Player ${winnerNum} wins!`;

    const actionsBox = document.getElementById("winner-actions");
    actionsBox.style.display = "flex";

    document.getElementById("return-button").onclick = () => {
        window.location.href = "http://localhost:5173"; // your Vite dev server
    };
}

// ------------------------------
// RENDER BOARD
// ------------------------------
function renderBoard() {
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

    if (msg.action === "win_probability_update") {
        updateWinProbability(msg.player1_win_probability, msg.player2_win_probability);
        return;
    }

    // --- update board + game state ---
    if (msg.board) {
        board = msg.board;

        // Winner from backend is 1, 2, or 0 (draw)
        // not an ID!
        const winner = msg.winner;
        gameOver = winner !== null;

        // Player IDs (strings)
        if (msg.player_ids) sessionPlayerIds = msg.player_ids;

        // Determine your own player number
        if (!playerNum && sessionPlayerIds.length === 2) {
            const [pA, pB] = sessionPlayerIds;
            // pA is Player 1, pB is Player 2
            playerNum = (playerId === pA ? 1 : 2);
        }

        // Determine whose turn it is
        if (msg.current_player_id && sessionPlayerIds.length === 2) {
            const [pA, pB] = sessionPlayerIds;
            currentPlayer = (msg.current_player_id === pA ? 1 : 2);
        }

        renderBoard();

        updateWinProbability(msg.player1_win_probability, msg.player2_win_probability);

        // --- WINNER HANDLING ---
        if (winner !== null) {
            gameOver = true;

            if (dynamicDifficultyBtn) {
                dynamicDifficultyBtn.style.display = "none";
            }

            if (winner === 0) {
                // draw
                const msgBox = document.getElementById("winner-message");
                msgBox.style.display = "block";
                msgBox.textContent = `It's a draw!`;
                player1Card.classList.remove("active");
                player2Card.classList.remove("active");
                return;
            }

            // winner is 1 or 2 directly
            const winnerNum = winner;

            applyWinnerHighlight(winnerNum);
            showWinnerMessage(winnerNum);
            returnBtn.style.display = "block";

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

returnBtn.onclick = () => {
    window.location.href = "http://localhost:5173/";
};

const dynamicDifficultyBtn = document.getElementById("dynamic-difficulty-btn");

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


// ------------------------------
// INITIALIZE
// ------------------------------
document.addEventListener("DOMContentLoaded", autoConnectFromURL);
