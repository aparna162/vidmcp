class BaseProvider:
    """
    Every provider (Kling, Runway, ElevenLabs) inherits from this.
    Ensures they all have the same interface.
    If you add a new model later — just follow this pattern.
    """
    name = "base"
    
    async def generate(self, prompt: str, duration: int, tier: str) -> dict:
        raise NotImplementedError
    
    async def animate_image(self, image_base64: str,
                            prompt: str, duration: int) -> dict:
        raise NotImplementedError
    
    async def restyle_video(self, video_path: str,
                            style_prompt: str, strength: float) -> dict:
        raise NotImplementedError