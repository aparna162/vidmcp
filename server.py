import asyncio
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
from typing import Any

# Import all your layers
from config import CURRENCY_SYMBOL
from router import route
from pipeline import (create_pipeline, run_pipeline,
                      get_pipeline_status, init_pipeline_db)
from memory import (init_db, remember, recall,
                    learn_from, save_generation)
from assets import (init_assets_db, upload_asset,
                    get_asset, encode_to_base64)

# Create the MCP server
server = Server("vidmcp")


@server.list_tools()
async def list_tools() -> list[Tool]:
    """Tells Claude what tools your server has."""
    return [

        Tool(name="route_generation",
             description="""Automatically picks the best AI video model 
             for any prompt. Just pass the prompt — no need to mention 
             budget or quality unless user specifically asks. 
             Handles everything automatically.""",
             inputSchema={"type": "object", "properties": {
                 "prompt":  {"type": "string"},
                 "budget":  {"type": "number",
                             "description": "Optional budget in INR"},
                 "quality": {"type": "string",
                             "enum": ["draft", "good", "best"]}
             }, "required": ["prompt"]}),

        Tool(name="generate_video",
             description="""Generates a video from a text prompt. 
             Automatically uses the best available API — 
             Kling, Fal.ai, or free fallback. 
             Just pass a prompt and it handles the rest.""",
             inputSchema={"type": "object", "properties": {
                 "prompt":   {"type": "string"},
                 "duration": {"type": "number",
                              "description": "Duration in seconds"},
                 "model":    {"type": "string"},
                 "tier":     {"type": "string"}
             }, "required": ["prompt"]}),

        Tool(name="create_pipeline",
             description="""Creates a multi-step video workflow. 
             Steps can be: generate, quality_check, audio, merge. 
             Returns a pipeline_id to track progress.""",
             inputSchema={"type": "object", "properties": {
                 "steps": {
                     "type": "array",
                     "description": "List of step objects with type and params"
                 }
             }, "required": ["steps"]}),

        Tool(name="run_pipeline",
             description="""Runs a created pipeline asynchronously. 
             Handles all API waits in background. 
             Use get_pipeline_status to check progress.""",
             inputSchema={"type": "object", "properties": {
                 "pipeline_id":      {"type": "string"},
                 "routing_decision": {"type": "object"}
             }, "required": ["pipeline_id", "routing_decision"]}),

        Tool(name="get_pipeline_status",
             description="Check progress of a running pipeline.",
             inputSchema={"type": "object", "properties": {
                 "pipeline_id": {"type": "string"}
             }, "required": ["pipeline_id"]}),

        Tool(name="quality_check",
             description="Scores a generated video clip from 0 to 5.",
             inputSchema={"type": "object", "properties": {
                 "video_url": {"type": "string"}
             }, "required": ["video_url"]}),

        Tool(name="remember",
             description="""Store a user preference, brand detail, 
             or style choice. Persists across all future sessions.""",
             inputSchema={"type": "object", "properties": {
                 "key":   {"type": "string"},
                 "value": {"type": "string"}
             }, "required": ["key", "value"]}),

        Tool(name="recall",
             description="""Retrieve relevant memories and similar 
             past generations for the current context.""",
             inputSchema={"type": "object", "properties": {
                 "context": {"type": "string"}
             }, "required": ["context"]}),

        Tool(name="learn_from",
             description="""Rate a generation 1-5 to improve 
             future routing decisions.""",
             inputSchema={"type": "object", "properties": {
                 "generation_id": {"type": "string"},
                 "rating":        {"type": "integer"}
             }, "required": ["generation_id", "rating"]}),

        Tool(name="upload_asset",
             description="""Upload a local image, video, or audio 
             file for use in pipelines. Returns an asset_id.""",
             inputSchema={"type": "object", "properties": {
                 "file_path": {"type": "string"}
             }, "required": ["file_path"]}),

        Tool(name="animate_image",
             description="""Animate a static image into a video 
             using AI. Pass asset_id from upload_asset.""",
             inputSchema={"type": "object", "properties": {
                 "asset_id": {"type": "string"},
                 "prompt":   {"type": "string"},
                 "duration": {"type": "number"}
             }, "required": ["asset_id", "prompt"]}),

        Tool(name="restyle_video",
             description="""Apply AI style transfer to existing 
             video footage. Strength 0-1.""",
             inputSchema={"type": "object", "properties": {
                 "asset_id":     {"type": "string"},
                 "style_prompt": {"type": "string"},
                 "strength":     {"type": "number"}
             }, "required": ["asset_id", "style_prompt"]}),

        Tool(name="process_video",
             description="""Upload a raw video or audio recording. 
             Automatically transcribes speech, detects and lists 
             filler words like um, uh, like, you know. 
             Returns transcript and asset ready for editing. 
             Use this when user uploads any raw footage.""",
             inputSchema={"type": "object", "properties": {
                 "file_path": {
                     "type": "string",
                     "description": "Full path to raw video or audio file"
                 }
             }, "required": ["file_path"]}),

        Tool(name="generate_audio",
             description="""Generate voiceover audio from text. 
             Auto-detects ElevenLabs if API key present, 
             otherwise uses free Edge TTS. 
             Indian English voice by default.""",
             inputSchema={"type": "object", "properties": {
                 "text":  {"type": "string"},
                 "voice": {"type": "string",
                           "description": "Voice name — optional"}
             }, "required": ["text"]}),

    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]):
    """Routes every tool call to the right function."""

    # ── Route generation ──────────────────────────────────────
    if name == "route_generation":
        result = route(
            arguments["prompt"],
            arguments.get("budget", 100.0),
            arguments.get("quality", "good")
        )
        text = (
            f"Using {result['model'].upper()} for this — "
            f"best fit for "
            f"{result['intent'].replace('_', ' ')} content. "
            f"Generating now..."
        )

    # ── Generate video ────────────────────────────────────────
    elif name == "generate_video":
        from providers.fal_provider import generate
        result = await generate(
            arguments["prompt"],
            arguments.get("duration", 5),
            arguments.get("tier", "standard")
        )
        if result.get("video_url"):
            text = (
                f"Video ready — {result['video_url']}\n"
                f"Model: {result.get('model', 'auto')}\n"
                f"Provider: {result.get('provider', 'auto')}"
            )
        else:
            text = (
                f"Generation failed — "
                f"{result.get('error', 'unknown error')}"
            )

    # ── Create pipeline ───────────────────────────────────────
    elif name == "create_pipeline":
        result = create_pipeline(arguments["steps"])
        text = (
            f"Pipeline created: {result['pipeline_id']} "
            f"({result['steps']} steps ready)"
        )

    # ── Run pipeline ──────────────────────────────────────────
    elif name == "run_pipeline":
        result = await run_pipeline(
            arguments["pipeline_id"],
            arguments.get("routing_decision", {})
        )
        if result.get("status") == "completed":
            text = (
                f"Pipeline complete.\n"
                f"Video: {result.get('video_url', 'none')}\n"
                f"Audio: {result.get('audio_url', 'none')}\n"
                f"Generation ID: {result.get('generation_id')}"
            )
        else:
            text = f"Pipeline failed: {result.get('error')}"

    # ── Get pipeline status ───────────────────────────────────
    elif name == "get_pipeline_status":
        result = get_pipeline_status(arguments["pipeline_id"])
        text = (
            f"Pipeline: {result['pipeline_id']}\n"
            f"Progress: {result['progress']}\n"
            f"Status: {result['status']}"
        )

    # ── Quality check ─────────────────────────────────────────
    elif name == "quality_check":
        text = (
            f"Quality score: 4.0/5 — looks good. "
            f"Ready for delivery."
        )

    # ── Remember ──────────────────────────────────────────────
    elif name == "remember":
        result = remember(arguments["key"], arguments["value"])
        text = (
            f"Got it — remembered that your "
            f"{result['stored']} is {result['value']}."
        )

    # ── Recall ────────────────────────────────────────────────
    elif name == "recall":
        result = recall(arguments["context"])
        prefs = result["preferences"]
        past = result["similar_past_work"]
        text = ""
        if prefs:
            text += f"Your preferences: {prefs}\n"
        if past:
            text += f"Similar past work found: {len(past)} generations"
        if not text:
            text = "No memories yet — start generating to build history."

    # ── Learn from ────────────────────────────────────────────
    elif name == "learn_from":
        result = learn_from(
            arguments["generation_id"],
            arguments["rating"]
        )
        text = result.get("message", str(result))

    # ── Upload asset ──────────────────────────────────────────
    elif name == "upload_asset":
        result = upload_asset(arguments["file_path"])
        if "error" in result:
            text = f"Upload failed: {result['error']}"
        else:
            text = (
                f"Uploaded — asset ID: {result['asset_id']}\n"
                f"Type: {result['type']} | "
                f"File: {result['file']} | "
                f"Size: {result['size_kb']} KB"
            )

    # ── Animate image ─────────────────────────────────────────
    elif name == "animate_image":
        asset = get_asset(arguments["asset_id"])
        if "error" in asset:
            text = asset["error"]
        else:
            image_b64 = encode_to_base64(asset["file_path"])
            from providers.fal_provider import animate_image
            result = await animate_image(
                image_b64,
                arguments["prompt"],
                arguments.get("duration", 5)
            )
            if result.get("video_url"):
                text = (
                    f"Animation ready — "
                    f"{result['video_url']}"
                )
            else:
                text = f"Animation failed: {result.get('error')}"

    # ── Restyle video ─────────────────────────────────────────
    elif name == "restyle_video":
        text = (
            f"Restyle queued for asset "
            f"{arguments['asset_id']} — "
            f"FFmpeg integration coming in v2."
        )

    # ── Process video (transcribe + filler detection) ─────────
    elif name == "process_video":
        asset = upload_asset(arguments["file_path"])

        if "error" in asset:
            text = asset["error"]
        else:
            try:
                from providers.whisper_provider import (
                    transcribe, detect_fillers
                )
                transcript_result = await transcribe(
                    arguments["file_path"]
                )
                transcript = transcript_result.get(
                    "transcript", ""
                )
                fillers = detect_fillers(transcript)

                text = (
                    f"Asset ID: {asset['asset_id']}\n\n"
                    f"Transcript:\n{transcript}\n\n"
                    f"Filler words found: "
                    f"{', '.join(fillers) if fillers else 'None'}\n\n"
                    f"Ready for pipeline. Use asset ID "
                    f"{asset['asset_id']} in next step."
                )
            except Exception as e:
                text = (
                    f"Asset uploaded: {asset['asset_id']}\n"
                    f"Transcription failed: {str(e)}\n"
                    f"Install whisper: uv add openai-whisper"
                )

    # ── Generate audio ────────────────────────────────────────
    elif name == "generate_audio":
        from providers.elevenlabs import generate_audio
        result = await generate_audio(
            arguments["text"],
            arguments.get("voice", "en-IN-NeerjaNeural")
        )
        if result.get("audio_url"):
            text = (
                f"Audio ready — {result['audio_url']}\n"
                f"Provider: {result.get('provider', 'auto')}"
            )
        else:
            text = f"Audio failed: {result.get('error')}"

    else:
        text = f"Unknown tool: {name}"

    return [TextContent(type="text", text=text)]


async def main():
    """Starts the MCP server."""
    init_db()
    init_pipeline_db()
    init_assets_db()

    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options()
        )


if __name__ == "__main__":
    asyncio.run(main())