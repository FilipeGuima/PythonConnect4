import httpx
import os
from typing import Optional

JAVA_BACKEND_URL = os.getenv("JAVA_BACKEND_URL", "http://localhost:8083")


async def fetch_win_probability(session_id: str, move_number: int = None) -> Optional[dict]:
    try:
        async with httpx.AsyncClient(timeout=2.0) as client:
            params = {"moveNumber": move_number} if move_number is not None else {}
            response = await client.get(
                f"{JAVA_BACKEND_URL}/api/gameplay/win-probability/{session_id}",
                params=params
            )
            if response.status_code == 200:
                return response.json()
            return None
    except Exception as e:
        print(f"Failed to fetch win probability: {e}")
        return None
