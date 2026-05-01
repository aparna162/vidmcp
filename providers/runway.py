import httpx
from config import RUNWAY_API_KEY


async def generate(prompt: str, duration: int = 5,
                   tier: str = "standard") -> dict:
    """Calls Runway Gen-4.5 API for text-to-video."""
    if not RUNWAY_API_KEY:
        return {
            "job_id": "mock_runway_job_789",
            "status": "submitted",
            "model": "runway",
            "tier": tier,
            "prompt": prompt,
            "video_url": "https://example.com/mock_runway.mp4",
            "note": "Mock response — add RUNWAY_API_KEY to .env"
        }
    
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            "https://api.dev.runwayml.com/v1/image_to_video",
            headers={
                "Authorization": f"Bearer {RUNWAY_API_KEY}",
                "X-Runway-Version": "2024-11-06",
                "Content-Type": "application/json"
            },
            json={
                "model": "gen4_turbo",
                "promptText": prompt,
                "duration": duration,
                "ratio": "1280:720"
            }
        )
        data = response.json()
    
    return {
        "job_id": data.get("id", ""),
        "status": "submitted",
        "model": "runway",
        "tier": tier,
        "prompt": prompt,
        "duration": duration
    }