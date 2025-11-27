# connect_four/backend/app/api/lobby.py
from fastapi import APIRouter
from pydantic import BaseModel
from connect_four.backend.app.services.multiplayer import multiplayer_manager

router = APIRouter(prefix="/lobby", tags=["Lobby"])

class GameCreateRequest(BaseModel):
    sessionId: str
    player1Id: str | None = None
    player2Id: str | None = None
    player1Type: str  # "human" or "AI"
    player2Type: str

@router.post("/create-game")
async def create_game(req: GameCreateRequest):
    # Create session
    session = multiplayer_manager.get_session(req.sessionId)
    if not session:
        session = multiplayer_manager.create_session(req.sessionId)

    # Add players if provided
    if req.player1Id:
        session.add_player(req.player1Id, None)  # None for websocket, will connect later
    if req.player2Id:
        session.add_player(req.player2Id, None)

    return {
        "message": "Game created successfully",
        "sessionId": req.sessionId,
        "player1Id": req.player1Id,
        "player2Id": req.player2Id
    }
