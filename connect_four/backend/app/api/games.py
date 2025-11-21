from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from connect_four.backend.app.services.game_service import GameService
from connect_four.backend.app.game.models import GameState

router = APIRouter(prefix="/games", tags=["Games"])
games = GameService()


# -----------------------------
# Request Models
# -----------------------------
class MoveRequest(BaseModel):
    column: int


# -----------------------------
# Endpoints
# -----------------------------
@router.post("/create")
def create_game():
    game_id = games.create_game()
    return {"game_id": game_id}


@router.get("/{game_id}/state", response_model=GameState)
def get_game_state(game_id: str):
    try:
        game = games.get_game(game_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Game not found")

    return GameState(
        board=game.board.grid,
        current_player=game.current_player,
        winner=game.winner,
    )


@router.post("/{game_id}/move")
def make_move(game_id: str, request: MoveRequest):
    try:
        row = games.make_move(game_id, request.column)
    except KeyError:
        raise HTTPException(status_code=404, detail="Game not found")
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    engine = games.games[game_id]["engine"]

    return {
        "row": row,
        "board": engine.board.grid,
        "current_player": engine.current_player,
        "winner": engine.winner,
    }


@router.post("/{game_id}/reset")
def reset_game(game_id: str):
    try:
        games.reset_game(game_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Game not found")

    return {"status": "reset"}
