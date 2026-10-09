from app.ai.agent_manager import AgentManager


class ImpactAgent:

    def __init__(self):
        self.manager = AgentManager()

    def analyze(self, api_change: dict, affected_files: list) -> str:

        prompt = f"""
You are a frontend impact analysis agent.

API change:

{api_change}

Potentially affected files:

{affected_files}

Explain which frontend components are likely affected
and why.

Return a concise technical analysis.
"""

        return self.manager.ask(prompt)
        