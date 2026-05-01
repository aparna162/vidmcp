from config import BENCHMARKS, PRICING, CURRENCY_SYMBOL

# ── Intent keywords ───────────────────────────────────────────
# Each category maps to words that signal that kind of video
INTENT_KEYWORDS = {
    "human_motion":   ["person", "people", "dancer", "walking", "running",
                       "human", "man", "woman", "crowd", "actor", "face"],
    "cinematic":      ["cinematic", "film", "dramatic", "epic", "movie",
                       "golden hour", "sunset", "atmosphere", "dark"],
    "product":        ["product", "brand", "ad", "advertisement", "item",
                       "showcase", "marketing", "commercial", "shoot"],
    "physics":        ["water", "fire", "smoke", "explosion", "liquid",
                       "rain", "snow", "physics", "simulation", "wave"],
    "text_rendering": ["text", "title", "logo", "sign", "label", "price",
                       "caption", "word", "brand name", "typography"],
    "short_form":     ["tiktok", "reel", "short", "vertical", "9:16",
                       "social", "trending", "hook", "quick"],
    "animation":      ["animated", "cartoon", "anime", "illustration",
                       "2d", "3d", "stylized", "art style"],
    "landscape":      ["landscape", "nature", "city", "aerial", "drone",
                       "building", "sky", "forest", "ocean", "mountain"],
}


def classify_intent(prompt: str) -> str:
    """
    Reads the prompt and returns the best matching category.
    Simple keyword scoring — no AI needed for this.
    Each matching word adds 1 point to that category.
    Category with highest score wins.
    """
    prompt_lower = prompt.lower()
    scores = {category: 0 for category in INTENT_KEYWORDS}

    for category, keywords in INTENT_KEYWORDS.items():
        for keyword in keywords:
            if keyword in prompt_lower:
                scores[category] += 1

    # Return category with highest score
    # Default to "cinematic" if nothing matches
    best = max(scores, key=scores.get)
    return best if scores[best] > 0 else "cinematic"


def pick_model(intent: str, budget: float, quality: str) -> dict:
    """
    Given intent + budget + quality target — picks the best model.
    quality options: "draft", "good", "best"
    Returns a dict with model name, cost, score, and reasoning.
    """

    # Quality multiplier — higher quality = willing to spend more
    quality_floor = {
        "draft": 0.0,   # any score acceptable
        "good":  6.5,   # only models scoring 6.5+
        "best":  7.5,   # only models scoring 7.5+
    }.get(quality, 6.5)

    # Get scores for this intent category
    category_scores = BENCHMARKS.get(intent, BENCHMARKS["cinematic"])

    candidates = []

    for model, score in category_scores.items():
        # Check quality floor
        if score < quality_floor:
            continue

        # Find cheapest pricing tier for this model
        standard_key = f"{model}_standard"
        pro_key = f"{model}_pro"

        # Pick pro if budget allows and quality is "best"
        if quality == "best" and pro_key in PRICING:
            price = PRICING[pro_key]
            tier = "pro"
        else:
            price = PRICING.get(standard_key, PRICING.get(pro_key, 999))
            tier = "standard"

        # Skip if over budget
        if price > budget:
            continue

        candidates.append({
            "model": model,
            "tier": tier,
            "score": score,
            "price": price,
        })

    # No candidates within budget — relax and pick cheapest
    if not candidates:
        cheapest_model = min(PRICING, key=PRICING.get)
        model_name = cheapest_model.replace("_standard", "").replace("_pro", "")
        return {
            "model": model_name,
            "tier": "standard",
            "score": category_scores.get(model_name, 6.0),
            "price": PRICING[cheapest_model],
            "intent": intent,
            "confidence": 60,
            "reasoning": f"Budget too low for ideal model. Picked cheapest option.",
            "currency": CURRENCY_SYMBOL,
        }

    # Sort by score descending — best quality that fits budget
    candidates.sort(key=lambda x: x["score"], reverse=True)
    winner = candidates[0]

    # Confidence = how much better winner is vs second best
    confidence = 85
    if len(candidates) > 1:
        gap = winner["score"] - candidates[1]["score"]
        confidence = min(95, int(85 + gap * 5))

    return {
        "model": winner["model"],
        "tier": winner["tier"],
        "score": winner["score"],
        "price": winner["price"],
        "intent": intent,
        "confidence": confidence,
        "reasoning": (
            f"Detected intent: {intent}. "
            f"{winner['model'].capitalize()} scores {winner['score']}/10 "
            f"for this category. "
            f"Estimated cost: {CURRENCY_SYMBOL}{winner['price']}."
        ),
        "currency": CURRENCY_SYMBOL,
    }


def route(prompt: str, budget: float = 50.0, quality: str = "good") -> dict:
    """
    Main routing function.
    This is what your MCP tool calls.
    Give it a prompt → get back a routing decision.
    """
    intent = classify_intent(prompt)
    decision = pick_model(intent, budget, quality)
    return decision