import httpx

AI_SERVICE_URL = "http://localhost:8080/ai"  # TODO: move to env var later

async def request_ai_move(ai_request: dict) -> dict:
    async with httpx.AsyncClient() as client:
        response = await client.post(AI_SERVICE_URL, json=ai_request)
        response.raise_for_status()
        return response.json()
