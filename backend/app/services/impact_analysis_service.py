import re
from app.ai.impact_agent import ImpactAgent
from app.analyzers.frontend_analyzer import analyze_frontend


class ImpactAnalysisService:
    """Connect frontend candidate detection with AI impact analysis."""

    REQUIRED_SECTIONS = [
        "Summary",
        "Findings",
        "Suggested fixes",
        "Confidence",
        "Limitations",
    ]

    def __init__(self):
        self.impact_agent = ImpactAgent()


    def _validate_ai_report(self, report, candidate_files=None):
        """Validate report sections and references to source files."""
        if not isinstance(report, str) or not report.strip():
            raise ValueError("AI returned an empty or invalid response.")


        def normalize_heading(line):
            line = line.strip()
            line = re.sub(r"^#{1,6}\s*", "", line)
            line = line.strip("*").strip()
            return line.lower()

        normalized_lines = [
            normalize_heading(line)
            for line in report.splitlines()
        ]

        missing_sections = [
            section
            for section in self.REQUIRED_SECTIONS
            if not any(
                line == section.lower()
                or line.startswith(section.lower() + ":")
                for line in normalized_lines
            )
        ]


        if missing_sections:
            raise ValueError(
                "AI report is incomplete. Missing sections: "
                + ", ".join(missing_sections)
            )

        # Reject source-file paths not supplied by the frontend analyzer.
        allowed_files = {
            item["file"].replace("\\", "/").removeprefix("./").lower()
            for item in (candidate_files or [])
        }

        reported_files = set(
            re.findall(
                r"(?<![\w.-])(?:[\w.-]+[\\/])*[\w.-]+\."
                r"(?:dart|js|jsx|mjs|cjs|ts|tsx|mts|cts|py)\b",
                report,
                flags=re.IGNORECASE,
            )
        )

        unsupported_files = {
            path.replace("\\", "/").removeprefix("./").lower()
            for path in reported_files
        } - allowed_files

        if unsupported_files:
            raise ValueError(
                "AI report mentions files not identified by the "
                "frontend analyzer: "
                + ", ".join(sorted(unsupported_files))
            )

    def analyze(self, frontend_path, api_change):
        frontend_result = analyze_frontend(
            frontend_path=frontend_path,
            api_changes=api_change,
        )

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

                self._validate_ai_report(ai_analysis, candidate_files)
                ai_status = "completed"

            except Exception as exc:
                ai_analysis = (
                    "AI analysis could not be completed. "
                    f"Reason: {exc}"
                )
                ai_status = "unavailable"
        else:
            ai_analysis = (
                "No supported source files matched the changed endpoint paths. "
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
