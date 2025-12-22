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
        self.dynamic_difficulty: bool = False

    def add_player(self, player_id: str, websocket: WebSocket, player_type: str = None):
        if player_id in self.players:
            # Update websocket only, preserve existing player_type
            self.players[player_id].websocket = websocket
            # Only update player_type if explicitly provided (not None)
            if player_type is not None:
                self.players[player_id].player_type = player_type
        else:
            # New player - check player_types dict first (for reconnecting players)
            # Then use provided type, then default to HUMAN
            if player_type is not None:
                actual_type = player_type
            elif player_id in self.player_types:
                # Player was previously registered (e.g., via /game/create)
                actual_type = self.player_types[player_id]
            else:
                actual_type = "HUMAN"

            self.players[player_id] = Player(player_id, websocket, actual_type)
            # Also store in player_types for persistence
            self.player_types[player_id] = actual_type

            # Only set turn if not already set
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
