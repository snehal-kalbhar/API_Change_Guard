
from app.ai.agent_manager import AgentManager


class VerificationAgent:
    def __init__(self):
        self.manager = AgentManager()

    def verify(
        self,
        api_change: dict,
        original_code: str,
        fixed_code: str,
    ) -> str:
        prompt = f"""
You are a code verification agent.

API change:
{api_change}

Original code:
{original_code}

Proposed fixed code:
{fixed_code}

Check whether the proposed fix addresses the API change
without introducing obvious unrelated problems.

Return exactly one of these verdicts on the first line:
VERIFIED
REJECTED

Follow it with a short explanation.
Do not use VERIFIED if you are uncertain.
"""

        try:
            response = self.manager.ask(prompt)
        except Exception as exc:
            return (
                "REJECTED\n"
                f"AI service unavailable: {exc}. "
                "The fix was not verified."
            )

        if not isinstance(response, str) or not response.strip():
            return "REJECTED\nInvalid or empty verification response."

        lines = response.strip().splitlines()
        verdict = lines[0].strip().upper()

        if verdict not in {"VERIFIED", "REJECTED"}:
            return (
                "REJECTED\n"
                "Invalid verification response; the fix was not verified."
            )

        explanation = "\n".join(lines[1:]).strip()

        if not explanation:
            return (
                "REJECTED\n"
                "Verification response did not include an explanation."
            )

        return f"{verdict}\n{explanation}"
