from app.ai.ollama_client import OllamaClient


class AgentManager:

    def __init__(self):
        self.client = OllamaClient()

    def ask(self, prompt: str) -> str:
        return self.client.generate(prompt)