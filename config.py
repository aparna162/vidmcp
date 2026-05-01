import os
from dotenv import load_dotenv

load_dotenv()

# API Keys — reads from your .env file
KLING_API_KEY = os.getenv("KLING_API_KEY", "")
RUNWAY_API_KEY = os.getenv("RUNWAY_API_KEY", "")
ELEVENLABS_API_KEY = os.getenv("ELEVENLABS_API_KEY", "")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")

# Router settings
QUALITY_THRESHOLD = float(os.getenv("QUALITY_THRESHOLD", "3.5"))
MAX_RETRIES = int(os.getenv("MAX_RETRIES", "3"))

# Database
DB_PATH = os.path.join(os.path.dirname(__file__), "db", "vidmcp.db")

# Model benchmark scores per category
# You update these as you test models yourself
BENCHMARKS = {
    "human_motion":     {"kling": 8.4, "runway": 7.2, "wan": 6.1},
    "cinematic":        {"kling": 7.8, "runway": 8.1, "wan": 6.5},
    "product":          {"kling": 8.0, "runway": 7.5, "wan": 6.8},
    "physics":          {"kling": 6.2, "runway": 7.0, "wan": 7.9},
    "text_rendering":   {"kling": 8.1, "runway": 6.5, "wan": 5.9},
    "short_form":       {"kling": 7.5, "runway": 6.8, "wan": 8.0},
    "animation":        {"kling": 7.0, "runway": 7.8, "wan": 7.2},
    "landscape":        {"kling": 7.6, "runway": 7.9, "wan": 7.4},
}

PRICING = {
    "kling_standard":  9.0,
    "kling_pro":       29.0,
    "runway_standard": 21.0,
    "runway_pro":      42.0,
    "wan_standard":    4.0,
    "wan_pro":         10.0,
}

# Currency
CURRENCY = "INR"
CURRENCY_SYMBOL = "₹"