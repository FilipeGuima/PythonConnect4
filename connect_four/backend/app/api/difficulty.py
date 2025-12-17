# app/api/games.py
from fastapi import APIRouter, HTTPException
from connect_four.backend.app.services.multiplayer import multiplayer_manager

router = APIRouter()

@router.post("/api/sessions/{session_id}/toggle_dynamic_difficulty")
async def toggle_dynamic_difficulty(session_id: str):
    """
    Toggle dynamic difficulty for a game session.
    """
    session = multiplayer_manager.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Toggle the dynamic difficulty flag
    session.dynamic_difficulty = not session.dynamic_difficulty
    print(session.dynamic_difficulty)

    return {"session_id": session_id, "dynamic_difficulty": session.dynamic_difficulty}
