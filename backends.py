from openai import OpenAI
from dotenv import load_dotenv
import os

load_dotenv()


# Configuration for two backends
PROVIDERS = {
    "deepseek": {
        "base_url": os.getenv("DEEPSEEK_BASE_URL"),
        "api_key_env": os.getenv("DEEPSEEK_API_KEY"),
        "model": "deepseek-flash",
    },
    "local": {
        "base_url": "http://linux-er939:11434/v1",  # or 172.17.0.1
        "api_key_env": "local",          # Ollama can use any placeholder
        "model": "qwen4:latest",
    },
}



def initialize_provider_client(provider_name) -> OpenAI:
    client = OpenAI(
        api_key=PROVIDERS[provider_name]["api_key_env"],
        base_url=PROVIDERS[provider_name]["base_url"],
    )
    return client

def get_model_for_provider(client: OpenAI, provider_name):
    cfg = PROVIDERS.get(provider_name)
    model = cfg["model"] if cfg else None
    if model is None:
        raise RuntimeError(f"Model for provider '{provider_name}' is not configured")
    return model
