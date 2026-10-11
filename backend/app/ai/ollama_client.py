
import os

import requests
from dotenv import load_dotenv

load_dotenv()


class OllamaClient:
    def __init__(self):
        self.base_url = os.getenv(
            "OLLAMA_BASE_URL",
            "http://localhost:11434",
        )
        self.model = os.getenv(
            "OLLAMA_MODEL",
            "qwen2.5-coder:3b",
        )

    def generate(self, prompt: str) -> str:
        url = f"{self.base_url}/api/generate"

        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
        }

        response = requests.post(
            url,
            json=payload,
            timeout=120,
        )
        response.raise_for_status()

        data = response.json()
        return data.get("response", "")
