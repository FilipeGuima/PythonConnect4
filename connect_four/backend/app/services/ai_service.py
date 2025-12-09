import httpx

AI_SERVICE_URL = "http://localhost:8080/api/gameplay/ai-move"

async def request_ai_move(ai_request: dict) -> dict:
    timeout = httpx.Timeout(30.0, connect=10.0)  # 30s read timeout, 10s connect timeout
    async with httpx.AsyncClient(timeout=timeout) as client:
        response = await client.post(AI_SERVICE_URL, json=ai_request)
        response.raise_for_status()
        return response.json()
