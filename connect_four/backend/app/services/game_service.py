
import uuid
from typing import Dict

from connect_four.backend.app.game.engine import ConnectFourEngine

class GameService:
    def __init__(self):
        self.games: Dict[str, ConnectFourEngine] = {}

    def create_game(self) -> str:
        game_id = str(uuid.uuid4())
        self.games[game_id] = ConnectFourEngine()
        return game_id

    def get_game(self, game_id: str) -> ConnectFourEngine:
        if game_id not in self.games:
            raise KeyError("Game not found.")
        return self.games[game_id]

    def reset_game(self, game_id: str):
        if game_id not in self.games:
            raise KeyError("Game not found.")
        self.games[game_id] = ConnectFourEngine()
