
from app.ai.agent_manager import AgentManager


class MigrationAgent:
    def __init__(self):
        self.manager = AgentManager()

    def generate_fix(
        self,
        api_change: dict,
        source_code: str,
    ) -> str:
        if not isinstance(source_code, str) or not source_code.strip():
            raise ValueError("Source code must be a non-empty string.")

        prompt = f"""
You are a careful code migration agent.

API change:
{api_change}

Original source code:
{source_code}

Task:
Propose the smallest code change necessary to adapt the source code
to the specified API change.

Rules:
1. Modify only code directly necessary for this API change.
2. Preserve unrelated functionality, naming, formatting, and structure
   wherever possible.
3. Do not rewrite the entire file when a smaller change is sufficient.
4. Do not invent APIs, functions, fields, or requirements.
5. Preserve existing behavior unrelated to the API change.
6. Return only the proposed complete source code.
7. Do not include Markdown fences, explanations, or commentary.
8. Do not write, overwrite, or modify any files. This is a proposal only.

If the supplied information is insufficient to make a safe change,
do not invent a fix.

Return only the proposed source code.
"""

        try:
            response = self.manager.ask(prompt)
        except Exception as exc:
            raise RuntimeError(
                "AI service failed while generating a migration fix."
            ) from exc

        if not isinstance(response, str):
            raise ValueError(
                "Invalid AI response: expected source code as a string."
            )

        proposed_code = response.strip()

        if not proposed_code:
            raise ValueError(
                "Invalid AI response: generated source code is empty."
            )
        lines = proposed_code.splitlines()

        if lines and lines[0].strip().startswith("```"):
            lines = lines[1:]

        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]

        proposed_code = "\n".join(lines).strip()

        if not proposed_code:
            raise ValueError(
                "Invalid AI response: generated source code is empty."
            )

        return proposed_code
