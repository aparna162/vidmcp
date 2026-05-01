import os
import uuid
import base64
import sqlite3
from datetime import datetime
from config import DB_PATH

SUPPORTED_IMAGE = [".jpg", ".jpeg", ".png", ".webp"]
SUPPORTED_VIDEO = [".mp4", ".mov", ".avi", ".webm"]
SUPPORTED_AUDIO = [".mp3", ".wav", ".m4a", ".ogg"]


def init_assets_db():
    """Creates assets table on startup."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS assets (
        id TEXT PRIMARY KEY,
        file_path TEXT,
        asset_type TEXT,
        file_name TEXT,
        size_kb REAL,
        created_at TEXT
    )''')
    conn.commit()
    conn.close()


def upload_asset(file_path: str) -> dict:
    """
    Reads a local file, validates it, caches it with an asset ID.
    Supports images, video, and audio.
    Returns asset_id you use in animate_image or restyle_video.
    """
    if not os.path.exists(file_path):
        return {"error": f"File not found: {file_path}"}
    
    ext = os.path.splitext(file_path)[1].lower()
    
    # Detect asset type
    if ext in SUPPORTED_IMAGE:
        asset_type = "image"
    elif ext in SUPPORTED_VIDEO:
        asset_type = "video"
    elif ext in SUPPORTED_AUDIO:
        asset_type = "audio"
    else:
        return {"error": f"Unsupported format: {ext}"}
    
    # Generate asset ID
    asset_id = f"ast_{uuid.uuid4().hex[:8]}"
    file_size = os.path.getsize(file_path) / 1024  # KB
    file_name = os.path.basename(file_path)
    
    # Save to DB
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''INSERT INTO assets (id, file_path, asset_type, file_name, size_kb, created_at)
                 VALUES (?, ?, ?, ?, ?, ?)''',
              (asset_id, file_path, asset_type,
               file_name, round(file_size, 2),
               datetime.now().isoformat()))
    conn.commit()
    conn.close()
    
    return {
        "asset_id": asset_id,
        "type": asset_type,
        "file": file_name,
        "size_kb": round(file_size, 2),
        "ready": True
    }


def get_asset(asset_id: str) -> dict:
    """Fetches asset info from DB by ID."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('SELECT * FROM assets WHERE id = ?', (asset_id,))
    row = c.fetchone()
    conn.close()
    
    if not row:
        return {"error": "Asset not found"}
    
    return {
        "asset_id": row[0],
        "file_path": row[1],
        "type": row[2],
        "file_name": row[3],
        "size_kb": row[4]
    }


def encode_to_base64(file_path: str) -> str:
    """Encodes a file to base64 string for API uploads."""
    with open(file_path, "rb") as f:
        return base64.b64encode(f.read()).decode("utf-8")