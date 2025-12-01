from typing import Dict
from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from connect_four.backend.app.game.engine import ConnectFourEngine

router = APIRouter(prefix="/ws", tags=["multiplayer"])


class Player:
    def __init__(self, player_id: str, websocket: WebSocket, player_type: str = "HUMAN"):
        self.player_id = player_id
        self.websocket = websocket
        self.player_type = player_type  # store the type: HUMAN or AI


class GameSession:
    def __init__(self, session_id: str):
        self.session_id = session_id
        self.engine = ConnectFourEngine()
        self.players: Dict[str, Player] = {}
        self.player_types: Dict[str, str] = {}  # "HUMAN", "AI_EASY", etc.
        self.current_turn_player: str = None

    def add_player(self, player_id: str, websocket: WebSocket, player_type: str = "HUMAN"):
        self.players[player_id] = Player(player_id, websocket, player_type)
        if self.current_turn_player is None:
            self.current_turn_player = player_id

    def remove_player(self, player_id: str):
        if player_id in self.players:
            del self.players[player_id]
        if self.current_turn_player == player_id:
            self.current_turn_player = next(iter(self.players), None)

    def get_opponent_ws(self, player_id: str):
        for pid, player in self.players.items():
            if pid != player_id:
                return player.websocket
        return None

    def get_player_type(self, player_id: str) -> str:
        """Return the type of a player (HUMAN or AI)"""
        player = self.players.get(player_id)
        if player:
            return player.player_type
        return "HUMAN"  # default if somehow missing

    def set_player_type(self, player_id: str, player_type: str):
        self.player_types[player_id] = player_type


class MultiplayerManager:
    def __init__(self):
        self.sessions: Dict[str, GameSession] = {}

    def create_session(self, session_id: str):
        session = GameSession(session_id)
        self.sessions[session_id] = session
        return session

    def get_session(self, session_id: str) -> GameSession:
        return self.sessions.get(session_id)


multiplayer_manager = MultiplayerManager()

async def send_to_player(player, message: dict):
    """Send a message only if the player is human (has a websocket)."""
    if getattr(player, "websocket", None) is not None:
        await player.websocket.send_json(message)


# -------------------------------
# WebSocket endpoint
# -------------------------------
@router.websocket("/connect4/{session_id}/{player_id}")
async def websocket_endpoint(websocket: WebSocket, session_id: str, player_id: str):
    await websocket.accept()

    # Create session if it doesn't exist
    session = multiplayer_manager.get_session(session_id)
    if session is None:
        session = multiplayer_manager.create_session(session_id)

    # Add player to session
    session.add_player(player_id, websocket)

    try:
        while True:
            data = await websocket.receive_json()
            # Only allow move if it's this player's turn
            if player_id != session.current_turn_player:
                await websocket.send_json({"error": "Not your turn"})
                continue

            column = data.get("column")
            try:
                row = session.engine.make_move(column)
            except ValueError as e:
                await websocket.send_json({"error": str(e)})
                continue

            # Switch turn
            players_ids = list(session.players.keys())
            next_index = (players_ids.index(player_id) + 1) % len(players_ids)
            session.current_turn_player = players_ids[next_index]

            # Prepare state to broadcast
            state = {
                "board": session.engine.board.grid,
                "current_player": session.engine.current_player,
                "winner": session.engine.winner,
                "last_move": {"player": player_id, "row": row, "column": column}
            }

            # Broadcast to all players
            for p in session.players.values():
                await p.websocket.send_json(state)

    except WebSocketDisconnect:
        session.remove_player(player_id)
        # Notify remaining players
        for p in session.players.values():
            await p.websocket.send_json({"info": f"Player {player_id} disconnected"})
