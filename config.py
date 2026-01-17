import os
from typing import List
from pydantic import BaseModel


class Settings(BaseModel):
    # Service Configuration
    service_name: str = "revunion-ai-service"
    version: str = "0.1.0"
    debug: bool = False
    host: str = "0.0.0.0"
    port: int = 8000

    # AI Provider Configuration
    max_timeout: int = 10
    temperature: float = 0.3
    max_tokens: int = 4000

    # Provider Priority Order
    providers: List[str] = [
        "huggingface/sambanova/Qwen/Qwen2.5-72B-Instruct",
        "huggingface/together/deepseek-ai/DeepSeek-R1",
        "huggingface/zai-org/GLM-4.7:zai-org",
        "huggingface/openai/gpt-oss-20b:groq",
        "huggingface/sambanova/meta-llama/Llama-3.3-70B-Instruct",
    ]

    # API Keys (loaded from environment)
    huggingface_api_key: str = ""
    groq_api_key: str = ""
    together_api_key: str = ""
    openrouter_api_key: str = ""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # Load environment variables
        self.huggingface_api_key = os.getenv("HUGGINGFACE_API_KEY", "")
        self.groq_api_key = os.getenv("GROQ_API_KEY", "")
        self.together_api_key = os.getenv("TOGETHER_API_KEY", "")
        self.openrouter_api_key = os.getenv("OPENROUTER_API_KEY", "")
        self.debug = os.getenv("DEBUG", "false").lower() == "true"


# Global settings instance
settings = Settings()

# Set environment variables for LiteLLM
if settings.huggingface_api_key:
    os.environ["HUGGINGFACE_API_KEY"] = settings.huggingface_api_key
if settings.groq_api_key:
    os.environ["GROQ_API_KEY"] = settings.groq_api_key
if settings.together_api_key:
    os.environ["TOGETHER_API_KEY"] = settings.together_api_key
if settings.openrouter_api_key:
    os.environ["OPENROUTER_API_KEY"] = settings.openrouter_api_key
