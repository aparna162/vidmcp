import sqlite3
import json
import os
from datetime import datetime
from config import DB_PATH


def init_db():
    """Creates tables if they don't exist. Runs on startup."""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute('''CREATE TABLE IF NOT EXISTS generations (
        id TEXT PRIMARY KEY,
        prompt TEXT,
        model TEXT,
        tier TEXT,
        intent TEXT,
        price REAL,
        score REAL,
        rating INTEGER,
        output_url TEXT,
        created_at TEXT
    )''')

    c.execute('''CREATE TABLE IF NOT EXISTS preferences (
        key TEXT PRIMARY KEY,
        value TEXT,
        updated_at TEXT
    )''')

    conn.commit()
    conn.close()


def remember(key: str, value: str) -> dict:
    """Store a user preference."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        '''INSERT OR REPLACE INTO preferences 
           (key, value, updated_at) VALUES (?, ?, ?)''',
        (key, value, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()
    return {"stored": key, "value": value}


def recall(context: str) -> dict:
    """
    Find relevant memories for current context.
    Searches preferences + past generations.
    Fixed — now includes unrated generations too.
    """
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    # Get all preferences
    c.execute('SELECT key, value FROM preferences')
    prefs = {row[0]: row[1] for row in c.fetchall()}

    # Find similar past generations
    # Fixed — removed rating >= 4 filter
    words = context.lower().split()
    similar = []

    for word in words[:5]:
        c.execute(
            '''SELECT id, prompt, model, tier, 
                      score, rating, output_url
               FROM generations
               WHERE prompt LIKE ?
               ORDER BY 
                 CASE WHEN rating IS NOT NULL 
                      THEN rating ELSE 0 END DESC
               LIMIT 3''',
            (f'%{word}%',)
        )
        rows = c.fetchall()
        for row in rows:
            entry = {
                "id": row[0],
                "prompt": row[1],
                "model": row[2],
                "tier": row[3],
                "score": row[4],
                "rating": row[5],
                "output_url": row[6]
            }
            if entry not in similar:
                similar.append(entry)

    conn.close()
    return {
        "preferences": prefs,
        "similar_past_work": similar[:3]
    }


def save_generation(gen_id: str, prompt: str, model: str,
                    tier: str, intent: str, price: float,
                    output_url: str = "") -> None:
    """Save a completed generation to history."""
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        '''INSERT OR REPLACE INTO generations
           (id, prompt, model, tier, intent, 
            price, output_url, created_at)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
        (gen_id, prompt, model, tier, intent,
         price, output_url, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()


def learn_from(gen_id: str, rating: int) -> dict:
    """User rates output 1-5. Router gets smarter."""
    if not 1 <= rating <= 5:
        return {"error": "Rating must be between 1 and 5"}

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        'UPDATE generations SET rating = ? WHERE id = ?',
        (rating, gen_id)
    )
    c.execute(
        'SELECT model, intent, score FROM generations WHERE id = ?',
        (gen_id,)
    )
    row = c.fetchone()
    conn.commit()
    conn.close()

    if row:
        return {
            "gen_id": gen_id,
            "rating": rating,
            "model": row[0],
            "intent": row[1],
            "message": (
                f"Learned — {row[0]} rated "
                f"{rating}/5 for {row[1]} videos."
            )
        }
    return {"error": "Generation not found"}