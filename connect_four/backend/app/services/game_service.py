import uuid
from typing import Dict, Optional
# Ensure this import matches your actual engine filename/class
from connect_four.backend.app.game.engine import ConnectFourEngine


class GameService:
    def __init__(self):
        # Dictionary to store active games mapping game_id to ConnectFourEngine
        self.games: Dict[str, ConnectFourEngine] = {}

    def create_game(self, session_id: Optional[str] = None) -> str:
        # Use the provided session_id (from Java/Platform) or generate a new UUID
        game_id = str(session_id) if session_id else str(uuid.uuid4())

        # Initialize a new engine for this specific session
        self.games[game_id] = ConnectFourEngine()

        return game_id

    def get_game(self, game_id: str) -> ConnectFourEngine:
        if game_id not in self.games:
            # Fallback check: if the game_id is missing, it might be
            # because the service restarted.
            raise KeyError(f"Game session {game_id} not found.")
        return self.games[game_id]

    def reset_game(self, game_id: str):
        if game_id not in self.games:
            raise KeyError(f"Game session {game_id} not found.")
        # Re-initialize the engine for the existing ID
        self.games[game_id] = ConnectFourEngine()

    def delete_game(self, game_id: str):
        if game_id in self.games:
            del self.games[game_id]