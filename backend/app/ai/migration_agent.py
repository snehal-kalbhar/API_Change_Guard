from app.ai.agent_manager import AgentManager


class MigrationAgent:

    def __init__(self):
        self.manager = AgentManager()

    def generate_fix(
        self,
        api_change: dict,
        source_code: str
    ) -> str:

        prompt = f"""
You are a code migration agent.

API change:

{api_change}

Source code:

{source_code}

Generate the corrected code required to
adapt the frontend to the API change.

Do not modify unrelated functionality.

Return only the proposed corrected code.
"""

        return self.manager.ask(prompt)