import httpx
import asyncio
from config import KLING_API_KEY
from providers.base import BaseProvider


async def generate(prompt: str, duration: int = 5,
                   tier: str = "standard") -> dict:
    """
    Calls Kling API to generate a video from text.
    Returns job_id — you poll for result separately.
    Kling takes 60-120s so we return immediately with job ID.
    """
    if not KLING_API_KEY:
        # Mock response for testing without API key
        return {
            "job_id": "mock_kling_job_123",
            "status": "submitted",
            "model": "kling",
            "tier": tier,
            "prompt": prompt,
            "duration": duration,
            "video_url": "https://example.com/mock_video.mp4",
            "note": "Mock response — add KLING_API_KEY to .env for real generation"
        }
    
    model_id = "kling-v1-5-pro" if tier == "pro" else "kling-v1-5"
    
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            "https://api.klingai.com/v1/videos/text2video",
            headers={
                "Authorization": f"Bearer {KLING_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model_name": model_id,
                "prompt": prompt,
                "duration": str(duration),
                "aspect_ratio": "16:9"
            }
        )
        data = response.json()
        
    return {
        "job_id": data.get("data", {}).get("task_id", ""),
        "status": "submitted",
        "model": "kling",
        "tier": tier,
        "prompt": prompt,
        "duration": duration
    }


async def animate_image(image_base64: str, prompt: str,
                        duration: int = 5) -> dict:
    """Animates a static image into video using Kling image-to-video."""
    if not KLING_API_KEY:
        return {
            "job_id": "mock_animate_job_456",
            "status": "submitted",
            "video_url": "https://example.com/mock_animated.mp4",
            "note": "Mock response — add KLING_API_KEY to .env"
        }
    
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            "https://api.klingai.com/v1/videos/image2video",
            headers={
                "Authorization": f"Bearer {KLING_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model_name": "kling-v1-5",
                "image": image_base64,
                "prompt": prompt,
                "duration": str(duration)
            }
        )
        data = response.json()
    
    return {
        "job_id": data.get("data", {}).get("task_id", ""),
        "status": "submitted",
        "model": "kling",
        "type": "image_to_video"
    }