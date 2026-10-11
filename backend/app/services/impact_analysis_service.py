
from app.ai.impact_agent import ImpactAgent
from app.analyzers.frontend_analyzer import analyze_frontend


class ImpactAnalysisService:
    """Connect frontend candidate detection with AI impact analysis."""

    def __init__(self):
        self.impact_agent = ImpactAgent()

    def analyze(self, frontend_path, api_change):
        """
        Analyze candidate Dart files for the supplied API change report.

        api_change must contain the 'changes' list returned by
        detect_api_changes().
        """

        frontend_result = analyze_frontend(
            frontend_path=frontend_path,
            api_changes=api_change,
        )

        # Give the AI filenames together with evidence for each candidate.
        candidate_files = [
            {
                "file": item["file"],
                "matched_changes": item["matched_changes"],
                "evidence": item["evidence"],
            }
            for item in frontend_result["affected_files"]
        ]

        if candidate_files:
            try:
                ai_analysis = self.impact_agent.analyze(
                    api_change=api_change,
                    affected_files=candidate_files,
                )
                if not isinstance(ai_analysis, str) or not ai_analysis.strip():
                    raise ValueError("AI returned an empty or invalid response.")

                ai_status = "completed"
            except Exception as exc:
                # Preserve static results if AI analysis fails.
                ai_analysis = (
                    "AI analysis could not be completed. "
                    f"Reason: {exc}"
                )
                ai_status = "unavailable"
        else:
            ai_analysis = (
                "No Dart files matched the changed endpoint paths. "
                "AI analysis was skipped because there are no "
                "candidate files. This does not guarantee that "
                "the frontend is unaffected."
            )
            ai_status = "skipped"

        return {
            "frontend_analysis": frontend_result,
            "ai_status": ai_status,
            "ai_analysis": ai_analysis,
        }
