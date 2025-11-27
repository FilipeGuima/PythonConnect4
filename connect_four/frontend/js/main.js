// ------------------------------
// MULTIPLAYER CONNECT 4 FRONTEND
// ------------------------------

const boardDiv = document.getElementById("board");
const statusText = document.getElementById("status-text");
const errorBox = document.getElementById("error-message");
const player1Card = document.getElementById("player1");
const player2Card = document.getElementById("player2");
const newGameBtn = document.getElementById("new-game-btn");

// ------------------------------
// GAME STATE
// ------------------------------
let board = createEmptyBoard();
let currentPlayer = 1;
let gameOver = false;
let playerId = null;
let playerNum = null;
let sessionId = null;
let ws = null;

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
    player1Card.classList.remove("active", "winner", "loser");
    player2Card.classList.remove("active", "winner", "loser");

    if (!gameOver) {
        if (currentPlayer === 1) player1Card.classList.add("active");
        else player2Card.classList.add("active");
    }
}

function applyWinnerHighlight(winner) {
    player1Card.classList.remove("active");
    player2Card.classList.remove("active");

    if (winner === 1) {
        player1Card.classList.add("winner");
        player2Card.classList.add("loser");
    } else if (winner === 2) {
        player2Card.classList.add("winner");
        player1Card.classList.add("loser");
    }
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

        if (msg.board) {
            board = msg.board;
            currentPlayer = msg.current_player;
            gameOver = msg.winner !== null;

            renderBoard();

            if (msg.winner === 0) {
                statusText.textContent = "Draw! 🤝";
                player1Card.classList.remove("active");
                player2Card.classList.remove("active");
            } else if (msg.winner) {
                applyWinnerHighlight(msg.winner);
                statusText.textContent = `Player ${msg.winner} wins! 🎉`;
            } else {
                statusText.textContent = `Player ${currentPlayer}'s turn`;
            }

            updatePlayerHighlight();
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
    playerNum = playerId === "player1" ? 1 : 2;

    if (sessionId && playerId) {
        board = createEmptyBoard();
        currentPlayer = 1;
        gameOver = false;
        renderBoard();
        updatePlayerHighlight();
        connectWebSocket();
    } else {
        showError("Missing sessionId or playerId in URL");
    }
}

// ------------------------------
// NEW GAME BUTTON (optional for local testing)
// ------------------------------
newGameBtn.addEventListener("click", () => {
    const randomSession = `session_${Math.floor(Math.random() * 10000)}`;
    const randomPlayer = prompt("Enter your player ID (player1/player2):");
    if (!["player1", "player2"].includes(randomPlayer)) return showError("Invalid player ID!");

    sessionId = randomSession;
    playerId = randomPlayer;
    playerNum = playerId === "player1" ? 1 : 2;

    board = createEmptyBoard();
    currentPlayer = 1;
    gameOver = false;

    player1Card.classList.remove("winner", "loser");
    player2Card.classList.remove("winner", "loser");

    renderBoard();
    updatePlayerHighlight();
    connectWebSocket();
});

// ------------------------------
// INITIALIZE
// ------------------------------
document.addEventListener("DOMContentLoaded", autoConnectFromURL);
