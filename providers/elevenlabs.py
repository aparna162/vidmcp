import os
import edge_tts
import uuid

ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")

async def generate_audio(text: str, voice: str = "en-IN-NeerjaNeural") -> dict:
    """
    Auto-detects available audio API.
    ElevenLabs if key exists → best quality
    Edge TTS if no key → free fallback
    """
    
    if ELEVENLABS_API_KEY:
        # Developer has ElevenLabs key — use it
        return await use_elevenlabs(text, voice)
    else:
        # No key — fall back to free Edge TTS
        return await use_edge_tts(text)


async def use_elevenlabs(text: str, voice: str) -> dict:
    """Real ElevenLabs — only runs if API key present."""
    import httpx
    
    voice_ids = {
        "Rachel": "21m00Tcm4TlvDq8ikWAM",
        "Adam":   "pNInz6obpgDQGcFmaJgB",
        "Bella":  "EXAVITQu4vr4xnSDxMaL",
    }
    voice_id = voice_ids.get(voice, voice_ids["Rachel"])
    
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}",
            headers={
                "xi-api-key": ELEVENLABS_API_KEY,
                "Content-Type": "application/json"
            },
            json={
                "text": text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {
                    "stability": 0.5,
                    "similarity_boost": 0.75
                }
            }
        )
        
        os.makedirs("db", exist_ok=True)
        audio_path = f"db/audio_{uuid.uuid4().hex[:8]}.mp3"
        with open(audio_path, "wb") as f:
            f.write(response.content)
    
    return {
        "audio_url": audio_path,
        "voice": voice,
        "provider": "elevenlabs",
        "quality": "high"
    }


async def use_edge_tts(text: str) -> dict:
    """Free Edge TTS — fallback when no ElevenLabs key."""
    os.makedirs("db", exist_ok=True)
    audio_path = f"db/audio_{uuid.uuid4().hex[:8]}.mp3"
    
    communicate = edge_tts.Communicate(
        text, "en-IN-NeerjaNeural"
    )
    await communicate.save(audio_path)
    
    return {
        "audio_url": audio_path,
        "voice": "en-IN-NeerjaNeural",
        "provider": "edge_tts",
        "quality": "standard"
    }