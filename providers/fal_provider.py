import httpx
import os
import uuid

async def generate(prompt: str, duration: int = 5,
                   tier: str = "standard") -> dict:
    """
    Auto-detects best available video API.
    Priority: Kling → Fal.ai → Pollinations (free)
    """
    kling_key = os.getenv("KLING_API_KEY", "")
    fal_key = os.getenv("FAL_API_KEY", "")

    if kling_key:
        from providers.kling import generate as kling_gen
        return await kling_gen(prompt, duration, tier)

    elif fal_key:
        return await use_fal(prompt, duration)

    else:
        return await use_pollinations(prompt)


async def use_fal(prompt: str, duration: int = 5) -> dict:
    """Fal.ai — Wan 2.2 real video generation."""
    try:
        import fal_client
        os.environ["FAL_KEY"] = os.getenv("FAL_API_KEY", "")

        result = await fal_client.run_async(
            "fal-ai/wan/v2.2/text-to-video",
            arguments={
                "prompt": prompt,
                "duration": duration,
                "aspect_ratio": "16:9",
                "num_inference_steps": 30
            }
        )

        video_url = ""
        if isinstance(result, dict):
            video_url = (
                result.get("video", {}).get("url", "") or
                result.get("video_url", "") or
                result.get("url", "")
            )

        return {
            "job_id": f"fal_{uuid.uuid4().hex[:8]}",
            "status": "completed",
            "model": "wan2.2",
            "provider": "fal",
            "video_url": video_url,
            "prompt": prompt,
            "duration": duration
        }

    except Exception as e:
        # Fal failed — fall back to pollinations
        return await use_pollinations(prompt)


async def use_pollinations(prompt: str) -> dict:
    """
    Pollinations — completely free, no API key.
    Returns image URL — good for testing pipeline.
    """
    try:
        encoded = prompt.replace(" ", "%20")
        url = (f"https://image.pollinations.ai/prompt/"
               f"{encoded}?width=1280&height=720&nologo=true")

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(url)
            if response.status_code == 200:
                return {
                    "job_id": f"poll_{uuid.uuid4().hex[:8]}",
                    "status": "completed",
                    "model": "pollinations",
                    "provider": "pollinations_free",
                    "video_url": url,
                    "prompt": prompt,
                    "note": "Free image — add API key for real video"
                }
            else:
                raise Exception(f"Status {response.status_code}")

    except Exception as e:
        return {
            "job_id": "failed",
            "status": "error",
            "error": str(e),
            "video_url": ""
        }


async def animate_image(image_base64: str, prompt: str,
                        duration: int = 5) -> dict:
    """
    Auto-detects best image-to-video API.
    Priority: Kling → Fal.ai → mock
    """
    kling_key = os.getenv("KLING_API_KEY", "")
    fal_key = os.getenv("FAL_API_KEY", "")

    if kling_key:
        from providers.kling import animate_image as kling_animate
        return await kling_animate(image_base64, prompt, duration)

    elif fal_key:
        try:
            import fal_client
            os.environ["FAL_KEY"] = fal_key

            result = await fal_client.run_async(
                "fal-ai/wan/v2.2/image-to-video",
                arguments={
                    "prompt": prompt,
                    "image_url": f"data:image/jpeg;base64,{image_base64}",
                    "duration": duration
                }
            )

            video_url = ""
            if isinstance(result, dict):
                video_url = (
                    result.get("video", {}).get("url", "") or
                    result.get("video_url", "")
                )

            return {
                "status": "completed",
                "model": "wan2.2",
                "provider": "fal",
                "video_url": video_url,
                "type": "image_to_video"
            }

        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "video_url": ""
            }

    else:
        return {
            "status": "mock",
            "video_url": "https://example.com/mock_animated.mp4",
            "note": "Add KLING_API_KEY or FAL_API_KEY for real animation"
        }