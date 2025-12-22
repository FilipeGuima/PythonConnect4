from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, field_validator
from typing import Union, Dict

from connect_four.backend.app.services.game_service import GameService
from connect_four.backend.app.game.models import GameState

router = APIRouter(prefix="/games", tags=["Games"])
games = GameService()

JavaIdType = Union[str, Dict[str, str]]


def extract_id(val: JavaIdType) -> str:
    """Extract string ID from value that might be a Java Value Object serialization."""
    if isinstance(val, dict):
        return str(val.get("value") or val.get("id") or val.get("gameId") or
                   val.get("sessionId") or val.get("playerId") or next(iter(val.values())))
    return str(val)


# -----------------------------
# Request Models
# -----------------------------
class MoveRequest(BaseModel):
    column: int


class CreateGameRequest(BaseModel):
    """
    Request model for creating a new game.
    ID fields accept both plain strings and Java Value Object serializations
    (e.g., {"gameId": "uuid-string"} or just "uuid-string").
    """
    sessionId: JavaIdType
    gameId: JavaIdType
    player1Id: JavaIdType
    player2Id: JavaIdType
    player1Type: str
    player2Type: str

    @field_validator('sessionId', 'gameId', 'player1Id', 'player2Id', mode='before')
    @classmethod
    def extract_id_value(cls, v: JavaIdType) -> str:
        return extract_id(v)


# -----------------------------
# Endpoints
# -----------------------------
@router.post("/create")
def create_game(request: CreateGameRequest):
    # IDs are already extracted by the validator
    game_id = games.create_game(session_id=request.sessionId)

    return {
        "game_id": game_id,
        "status": "created"
    }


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
        game = games.get_game(game_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Game not found")

    try:
        row = game.make_move(request.column)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    return {
        "row": row,
        "board": game.board.grid,
        "current_player": game.current_player,
        "winner": game.winner,
    }


@router.post("/{game_id}/reset")
def reset_game(game_id: str):
    try:
        games.reset_game(game_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Game not found")

    return {"status": "reset"}