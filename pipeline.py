import sqlite3
import uuid
import json
import asyncio
from datetime import datetime
from config import DB_PATH, MAX_RETRIES, QUALITY_THRESHOLD
from memory import save_generation
import os


def init_pipeline_db():
    """Creates pipeline table on startup."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS pipelines (
        id TEXT PRIMARY KEY,
        steps TEXT,
        current_step INTEGER DEFAULT 0,
        status TEXT DEFAULT 'pending',
        results TEXT DEFAULT '{}',
        error TEXT,
        created_at TEXT,
        updated_at TEXT
    )''')
    conn.commit()
    conn.close()


def create_pipeline(steps: list) -> dict:
    """
    Define a multi-step pipeline.
    Returns pipeline_id you use to run and track it.
    """
    pipe_id = f"pipe_{uuid.uuid4().hex[:8]}"
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''INSERT INTO pipelines 
                 (id, steps, status, results, created_at, updated_at)
                 VALUES (?, ?, 'pending', '{}', ?, ?)''',
              (pipe_id, json.dumps(steps),
               datetime.now().isoformat(),
               datetime.now().isoformat()))
    conn.commit()
    conn.close()
    return {
        "pipeline_id": pipe_id,
        "steps": len(steps),
        "status": "pending"
    }


def get_pipeline_status(pipeline_id: str) -> dict:
    """Poll this to check progress."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''SELECT id, steps, current_step, status, results, error 
                 FROM pipelines WHERE id = ?''', (pipeline_id,))
    row = c.fetchone()
    conn.close()

    if not row:
        return {"error": "Pipeline not found"}

    steps = json.loads(row[1])
    results = json.loads(row[4])

    return {
        "pipeline_id": row[0],
        "total_steps": len(steps),
        "current_step": row[2],
        "status": row[3],
        "results": results,
        "error": row[5],
        "progress": f"{row[2]}/{len(steps)}"
    }


def update_pipeline(pipeline_id: str, step: int, status: str,
                    results: dict = None, error: str = None):
    """Internal — updates pipeline state after each step."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''UPDATE pipelines 
                 SET current_step=?, status=?,
                 results=?, error=?, updated_at=? 
                 WHERE id=?''',
              (step, status,
               json.dumps(results or {}), error,
               datetime.now().isoformat(), pipeline_id))
    conn.commit()
    conn.close()


async def run_pipeline(pipeline_id: str,
                       routing_decision: dict) -> dict:
    """
    Executes all steps in sequence.
    Auto retries failed steps up to MAX_RETRIES times.
    State persists between steps in SQLite.
    """
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT steps FROM pipelines WHERE id = ?',
              (pipeline_id,))
    row = c.fetchone()
    conn.close()

    if not row:
        return {"error": "Pipeline not found"}

    steps = json.loads(row[0])
    results = {}

    update_pipeline(pipeline_id, 0, "running", results)

    for i, step in enumerate(steps):
        step_type = step.get("type")
        params = step.get("params", {})
        retries = 0
        success = False

        while retries < MAX_RETRIES and not success:
            try:
                if step_type == "generate":
                    result = await execute_generate(
                        params, routing_decision, results
                    )
                elif step_type == "quality_check":
                    result = await execute_quality_check(
                        results.get("video_url", ""), params
                    )
                    if result.get("score", 0) < QUALITY_THRESHOLD:
                        retries += 1
                        continue
                elif step_type == "audio":
                    result = await execute_audio(params, results)
                elif step_type == "merge":
                    result = await execute_merge(params, results)
                else:
                    result = {
                        "skipped": True,
                        "step_type": step_type
                    }

                results[f"step_{i}_{step_type}"] = result

                if "video_url" in result:
                    results["video_url"] = result["video_url"]
                if "audio_url" in result:
                    results["audio_url"] = result["audio_url"]

                success = True
                update_pipeline(pipeline_id, i + 1,
                                "running", results)

            except Exception as e:
                retries += 1
                if retries >= MAX_RETRIES:
                    update_pipeline(pipeline_id, i,
                                    "failed", results,
                                    error=str(e))
                    return {
                        "error": str(e),
                        "step": i,
                        "results": results
                    }

    # Save completed generation to memory
    gen_id = f"gen_{uuid.uuid4().hex[:8]}"
    save_generation(
        gen_id,
        routing_decision.get("prompt", ""),
        routing_decision.get("model", ""),
        routing_decision.get("tier", ""),
        routing_decision.get("intent", ""),
        routing_decision.get("price", 0),
        results.get("video_url", "")
    )

    results["generation_id"] = gen_id
    update_pipeline(pipeline_id, len(steps), "completed", results)

    return {
        "pipeline_id": pipeline_id,
        "status": "completed",
        "generation_id": gen_id,
        "video_url": results.get("video_url", ""),
        "audio_url": results.get("audio_url", ""),
        "results": results
    }


async def execute_generate(params: dict, routing: dict,
                           prev: dict) -> dict:
    """
    Always uses Fal.ai — free tier with Wan 2.2.
    Swap this later for Kling/Runway when you have API keys.
    """
    prompt = params.get("prompt", routing.get("prompt", ""))
    duration = params.get("duration", 5)

    from providers.fal_provider import generate
    return await generate(
        prompt, duration, routing.get("tier", "standard")
    )


async def execute_quality_check(video_url: str,
                                params: dict) -> dict:
    """
    Scores a generated clip.
    Returns mock 4.0 for now.
    In v2 — calls Claude Vision API here.
    """
    if not video_url:
        return {
            "score": 0,
            "passed": False,
            "reason": "No video URL"
        }
    return {
        "score": 4.0,
        "passed": True,
        "reason": "Basic check passed"
    }


async def execute_audio(params: dict, prev: dict) -> dict:
    """Free audio via Microsoft Edge TTS."""
    from providers.elevenlabs import generate_audio
    text = params.get("text", "")
    voice = params.get("voice", "en-IN-NeerjaNeural")
    return await generate_audio(text, voice)


async def execute_merge(params: dict, prev: dict) -> dict:
    """
    Merges clips.
    Placeholder for now — FFmpeg integration in v2.
    """
    return {
        "merged": True,
        "video_url": prev.get("video_url", "")
    }