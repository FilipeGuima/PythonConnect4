
import uuid
from typing import Dict
from .rabbitmq_publisher import rabbitmq
from .events import game_created_event, move_made_event

from connect_four.backend.app.game.engine import ConnectFourEngine

class GameService:
    def __init__(self):
        self.games: Dict[str, ConnectFourEngine] = {}

    def create_game(self, player1_type="HUMAN", player2_type="HUMAN"):
        game_id = str(uuid.uuid4())
        session_id = game_id  # or generate another

        game = ConnectFourEngine()
        self.games[game_id] = {
            "engine": game,
            "session_id": session_id,
            "move_number": 0,
            "player1_type": player1_type,
            "player2_type": player2_type
        }

        # ---- publish event ----
        evt = game_created_event(
            game_id=game_id,
            session_id=session_id,
            player1=player1_type,
            player2=player2_type
        )
        rabbitmq.publish("connect4.game.created.python", evt)

        return game_id

    def get_game(self, game_id: str) -> ConnectFourEngine:
        if game_id not in self.games:
            raise KeyError("Game not found.")
        return self.games[game_id]

    def reset_game(self, game_id: str):
        if game_id not in self.games:
            raise KeyError("Game not found.")
        self.games[game_id] = ConnectFourEngine()

    def make_move(self, game_id: str, column: int):
        if game_id not in self.games:
            raise KeyError("Game not found.")

        game_data = self.games[game_id]
        engine: ConnectFourEngine = game_data["engine"]

        # Make move in engine
        row = engine.make_move(column)

        # Increase move count
        game_data["move_number"] += 1
        move_number = game_data["move_number"]

        # Determine player side (A or B)
        player_that_moved = 3 - engine.current_player
        player_side = "A" if player_that_moved == 1 else "B"
        # Because after engine.make_move, current_player has already switched

        # Determine player type
        if player_side == "A":
            player_type = game_data["player1_type"]
        else:
            player_type = game_data["player2_type"]

        # Legal moves = columns that are NOT full
        legal_moves = [
            c for c in range(engine.board.COLS)
            if engine.board.grid[0][c] == 0
        ]

        # Publish event
        evt = move_made_event(
            game_id=game_id,
            session_id=game_data["session_id"],
            player_type=player_type,
            player_side=player_side,
            move_number=move_number,
            board=engine.board.grid,
            legal_moves=legal_moves,
        )

        rabbitmq.publish("connect4.move.made.python", evt)

        return row
