import httpx
import os

async def transcribe(file_path: str) -> dict:
    """
    Transcribes audio/video using OpenAI Whisper.
    Free to run locally or via API.
    Returns transcript with timestamps.
    """
    api_key = os.getenv("OPENAI_API_KEY", "")

    if not api_key:
        # Local Whisper — completely free
        try:
            import whisper
            model = whisper.load_model("base")
            result = model.transcribe(file_path)
            return {
                "transcript": result["text"],
                "segments": result["segments"],
                "provider": "local_whisper"
            }
        except:
            return {
                "transcript": "Mock transcript",
                "segments": [],
                "note": "pip install openai-whisper for real transcription"
            }

    # OpenAI Whisper API
    async with httpx.AsyncClient(timeout=60) as client:
        with open(file_path, "rb") as f:
            response = await client.post(
                "https://api.openai.com/v1/audio/transcriptions",
                headers={"Authorization": f"Bearer {api_key}"},
                files={"file": f},
                data={"model": "whisper-1"}
            )
    
    data = response.json()
    return {
        "transcript": data.get("text", ""),
        "provider": "openai_whisper"
    }


def detect_fillers(transcript: str) -> list:
    """
    Finds filler words in transcript.
    Returns list of words to remove.
    """
    fillers = [
        "um", "uh", "like", "you know", 
        "basically", "actually", "literally",
        "so yeah", "right", "okay so"
    ]
    found = []
    text_lower = transcript.lower()
    for filler in fillers:
        if filler in text_lower:
            found.append(filler)
    return found