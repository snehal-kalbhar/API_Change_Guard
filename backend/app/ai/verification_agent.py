from app.ai.agent_manager import AgentManager

class VerificationAgent:
    def __init__(self):
        self.manager = AgentManager()

    def verify(self, api_change: dict, original_code: str, fixed_code: str) -> str:
        prompt = f"""
You are a code verification agent.

API change:

{api_change}

Original code:

{original_code}

Proposed fixed code:

{fixed_code}

Check whether the proposed fix correctly addresses
the API change without introducing obvious unrelated
problems.

Return:

VERIFIED
or
REJECTED

followed by a short explanation.
"""
        return self.manager.ask(prompt)