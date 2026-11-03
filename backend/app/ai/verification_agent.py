
import re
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
You are a strict but fair code verification agent.

Review the proposed code carefully.

API changes:
{api_change}

Original code:
{original_code}

Proposed fixed code:
{fixed_code}

Check:
1. Does the proposed code address the API changes?
2. Is the code logically correct?
3. Does it introduce obvious unrelated problems?

Return your answer in EXACTLY this format:

VERIFIED
Explanation: Briefly explain why the fix is acceptable.

OR

REJECTED
Explanation: Briefly explain why the fix is not acceptable.

IMPORTANT:
- The first line must be exactly VERIFIED or REJECTED.
- Always provide an explanation on the next line.
- Do not return only a verdict.
- Do not use Markdown code fences.
- Do not claim VERIFIED if you are uncertain.
"""

        try:
            response = self.manager.ask(prompt)

            if not isinstance(response, str) or not response.strip():
                return (
                    "REJECTED\n"
                    "Explanation: AI returned an empty verification response."
                )

            response = response.strip()

            # Remove Markdown code fences if the AI adds them.
            response = re.sub(
                r"```(?:text)?|```",
                "",
                response,
                flags=re.IGNORECASE
            ).strip()

            lines = response.splitlines()

            # Find the verdict line.
            verdict = None
            verdict_index = -1

            for index, line in enumerate(lines):
                cleaned = line.strip().upper()

                if cleaned in ("VERIFIED", "REJECTED"):
                    verdict = cleaned
                    verdict_index = index
                    break

            if verdict is None:
                return (
                    "REJECTED\n"
                    "Explanation: AI returned an invalid verification verdict."
                )

            explanation = "\n".join(
                lines[verdict_index + 1:]
            ).strip()

            if not explanation:
                return (
                    "REJECTED\n"
                    "Explanation: AI did not provide a reason for its verdict. "
                    "Manual review is required."
                )

            return f"{verdict}\n{explanation}"

        except Exception as exc:
            print("Verification Agent Error:", repr(exc), flush=True)

            return (
                "REJECTED\n"
                "Explanation: Verification could not be completed. "
                "Check AI service availability."
            )
