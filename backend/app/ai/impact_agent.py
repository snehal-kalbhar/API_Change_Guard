
from app.ai.agent_manager import AgentManager


class ImpactAgent:
    def __init__(self):
        self.manager = AgentManager()

    def analyze(self, api_change: dict, affected_files: list) -> str:
        prompt = f"""
You are a cautious API compatibility analyst reviewing a Dart frontend.

API changes:
{api_change}

Candidate frontend files and available evidence:
{affected_files}

Analyze the evidence and explain possible API compatibility risks.

Rules:
1. Treat each file as a candidate, not a confirmed breakage.
2. An endpoint string match alone does not prove that a file calls the endpoint.
3. Use only the supplied API changes and evidence. Do not invent source code,
   functions, widgets, API contracts, or runtime behavior.
4. Explain which specific API change may affect which candidate file and why.
5. Distinguish observed evidence from assumptions and uncertainty.
6. If evidence is insufficient, say so explicitly and recommend what to inspect.
7. Suggest a practical fix only when supported by the available information.
8. Never claim that an API change definitely breaks a file without sufficient
   evidence.
9. Quote source evidence exactly as supplied, including punctuation and
   capitalization. Never rewrite or fabricate a source line.
10. If evidence is only an endpoint string match, describe it as a text match,
    not proof of an actual API call.
11. Return only one report. Do not add a second report or repeat the findings.

Return a concise technical report with these sections:
- Summary
- Findings (file, API change, exact evidence, possible impact)
- Suggested fixes
- Confidence (High, Medium, or Low, with a reason)
- Limitations

If no candidates or useful evidence are provided, report that the impact
could not be determined. Do not claim that the frontend is unaffected.
"""
        return self.manager.ask(prompt)
