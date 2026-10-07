from app.ai.agent_manager import AgentManager


class ContractAgent:

    def __init__(self):
        self.manager = AgentManager()

    def analyze(self, api_change: dict) -> str:

        prompt = f"""
You are an API contract analysis agent.

Analyze the following API change:

{api_change}

Identify:
1. What changed?
2. Is it potentially breaking?
3. Why?
4. What frontend behavior may be affected?

Return a concise technical analysis.
"""

        return self.manager.ask(prompt)