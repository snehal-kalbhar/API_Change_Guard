import pytest
from app.services import impact_analysis_service as service_module

def test_service_passes_candidate_evidence_to_ai(monkeypatch):
    frontend_result = {
        "affected_files": [
            {
                "file": "lib/api/users.dart",
                "matched_changes": ["/api/users"],
                "evidence": [
                    {
                        "line": 12,
                        "text": 'client.get("/api/users");',
                    }
                ],
            }
        ]
    }

    received = {}

    monkeypatch.setattr(
        service_module,
        "analyze_frontend",
        lambda **kwargs: frontend_result,
    )

    class FakeImpactAgent:
        def analyze(self, api_change, affected_files):
            received["api_change"] = api_change
            received["affected_files"] = affected_files
            return (
                    "Summary: Possible API impact.\n"
                    "Findings: The endpoint matches the candidate file.\n"
                    "Suggested fixes: Inspect and update the API call if needed.\n"
                    "Confidence: Medium - source evidence requires verification.\n"
                    "Limitations: Text matching does not prove runtime failure."
                )

    monkeypatch.setattr(
        service_module,
        "ImpactAgent",
        FakeImpactAgent,
    )

    api_change = {
        "changes": [
            {
                "type": "removed_endpoint",
                "path": "/api/users",
                "method": "GET",
            }
        ]
    }

    result = service_module.ImpactAnalysisService().analyze(
        frontend_path="unused-test-path",
        api_change=api_change,
    )

    assert received["api_change"] == api_change
    assert received["affected_files"] == [
        {
            "file": "lib/api/users.dart",
            "matched_changes": ["/api/users"],
            "evidence": [
                {
                    "line": 12,
                    "text": 'client.get("/api/users");',
                }
            ],
        }
    ]
    assert result["ai_status"] == "completed"
    assert result["ai_analysis"].startswith("Summary: Possible API impact.")


def test_service_reports_ai_failure_without_losing_frontend_results(
    monkeypatch,
):
    frontend_result = {
        "affected_files": [
            {
                "file": "lib/api/users.dart",
                "matched_changes": ["/api/users"],
                "evidence": [
                    {
                        "line": 12,
                        "text": 'client.get("/api/users");',
                    }
                ],
            }
        ]
    }

    monkeypatch.setattr(
        service_module,
        "analyze_frontend",
        lambda **kwargs: frontend_result,
    )

    class FailingImpactAgent:
        def analyze(self, api_change, affected_files):
            raise RuntimeError("test AI failure")

    monkeypatch.setattr(
        service_module,
        "ImpactAgent",
        FailingImpactAgent,
    )

    result = service_module.ImpactAnalysisService().analyze(
        frontend_path="unused-test-path",
        api_change={"changes": []},
    )

    assert result["ai_status"] == "unavailable"
    assert "test AI failure" in result["ai_analysis"]
    assert result["frontend_analysis"] == frontend_result


def test_service_skips_ai_when_no_candidate_files_are_found(monkeypatch):
    frontend_result = {
        "affected_files": [],
        "affected_files_count": 0,
        "analysis_note": (
            "Text-based candidate detection only. "
            "A file not listed is not guaranteed to be unaffected."
        ),
    }

    monkeypatch.setattr(
        service_module,
        "analyze_frontend",
        lambda **kwargs: frontend_result,
    )

    class UnexpectedImpactAgent:
        def analyze(self, api_change, affected_files):
            raise AssertionError(
                "AI must not be called when there are no candidates"
            )

    monkeypatch.setattr(
        service_module,
        "ImpactAgent",
        UnexpectedImpactAgent,
    )

    result = service_module.ImpactAnalysisService().analyze(
        frontend_path="unused-test-path",
        api_change={"changes": []},
    )

    assert result["ai_status"] == "skipped"
    assert "AI analysis was skipped" in result["ai_analysis"]
    assert "does not guarantee" in result["ai_analysis"]
    assert result["frontend_analysis"] == frontend_result

def test_service_reports_empty_ai_response_as_unavailable(monkeypatch):
    frontend_result = {
        "affected_files": [
            {
                "file": "lib/api/users.dart",
                "matched_changes": ["/api/users"],
                "evidence": [
                    {
                        "line": 12,
                        "text": 'client.get("/api/users");',
                    }
                ],
            }
        ]
    }

    monkeypatch.setattr(
        service_module,
        "analyze_frontend",
        lambda **kwargs: frontend_result,
    )

    class EmptyImpactAgent:
        def analyze(self, api_change, affected_files):
            return "   "

    monkeypatch.setattr(
        service_module,
        "ImpactAgent",
        EmptyImpactAgent,
    )

    result = service_module.ImpactAnalysisService().analyze(
        frontend_path="unused-test-path",
        api_change={"changes": []},
    )

    assert result["ai_status"] == "unavailable"
    assert "empty or invalid response" in result["ai_analysis"]
    assert result["frontend_analysis"] == frontend_result

def test_service_does_not_treat_uncertain_ai_report_as_confirmed_failure(
    monkeypatch,
):
    frontend_result = {
        "affected_files": [
            {
                "file": "lib/api/users.dart",
                "matched_changes": ["/api/users"],
                "evidence": [
                    {
                        "line": 12,
                        "text": 'client.get("/api/users");',
                    }
                ],
            }
        ]
    }

    uncertain_report = (
        "Summary: Impact could not be confirmed.\n"
        "Findings: The endpoint string matched, but actual usage "
        "has not been verified.\n"
        "Suggested fixes: Inspect the call site.\n"
        "Confidence: Low - evidence is insufficient.\n"
        "Limitations: Static text matching does not prove runtime failure."
    )

    monkeypatch.setattr(
        service_module,
        "analyze_frontend",
        lambda **kwargs: frontend_result,
    )

    class UncertainImpactAgent:
        def analyze(self, api_change, affected_files):
            return uncertain_report

    monkeypatch.setattr(
        service_module,
        "ImpactAgent",
        UncertainImpactAgent,
    )

    result = service_module.ImpactAnalysisService().analyze(
        frontend_path="unused-test-path",
        api_change={"changes": []},
    )

    assert result["ai_status"] == "completed"
    assert result["ai_analysis"] == uncertain_report
    assert result["frontend_analysis"] == frontend_result
    assert "could not be confirmed" in result["ai_analysis"]
    assert "has not been verified" in result["ai_analysis"]

def test_service_rejects_incomplete_ai_report(monkeypatch):
    frontend_result = {
        "affected_files": [
            {
                "file": "lib/api/users.dart",
                "matched_changes": ["/api/users"],
                "evidence": [
                    {
                        "line": 12,
                        "text": 'client.get("/api/users");',
                    }
                ],
            }
        ]
    }

    monkeypatch.setattr(
        service_module,
        "analyze_frontend",
        lambda **kwargs: frontend_result,
    )

    class IncompleteImpactAgent:
        def analyze(self, api_change, affected_files):
            return "The API may have changed. Please inspect the frontend."

    monkeypatch.setattr(
        service_module,
        "ImpactAgent",
        IncompleteImpactAgent,
    )

    result = service_module.ImpactAnalysisService().analyze(
        frontend_path="unused-test-path",
        api_change={"changes": []},
    )

    assert result["ai_status"] == "unavailable"
    assert result["frontend_analysis"] == frontend_result
    assert "incomplete" in result["ai_analysis"].lower()


def test_service_rejects_non_string_ai_response(monkeypatch):
    frontend_result = {
        "affected_files": [
            {
                "file": "lib/api/users.dart",
                "matched_changes": ["/api/users"],
                "evidence": [
                    {
                        "line": 12,
                        "text": 'client.get("/api/users");',
                    }
                ],
            }
        ]
    }

    monkeypatch.setattr(
        service_module,
        "analyze_frontend",
        lambda **kwargs: frontend_result,
    )

    class InvalidImpactAgent:
        def analyze(self, api_change, affected_files):
            return {"summary": "Possible impact"}

    monkeypatch.setattr(
        service_module,
        "ImpactAgent",
        InvalidImpactAgent,
    )

    result = service_module.ImpactAnalysisService().analyze(
        frontend_path="unused-test-path",
        api_change={"changes": []},
    )

    assert result["ai_status"] == "unavailable"
    assert result["frontend_analysis"] == frontend_result


def test_service_rejects_invalid_api_change_data(monkeypatch, tmp_path):
    """The service should reject invalid API-change data."""

    class UnusedImpactAgent:
        def analyze(self, api_change, affected_files):
            raise AssertionError("AI must not run for invalid input")

    monkeypatch.setattr(
        service_module,
        "ImpactAgent",
        UnusedImpactAgent,
    )

    with pytest.raises(
        ValueError,
        match="API changes must be a JSON object",
    ):
        service_module.ImpactAnalysisService().analyze(
            frontend_path=str(tmp_path),
            api_change=[],
        )


def test_service_rejects_ai_report_with_unsupported_filename(monkeypatch):
    frontend_result = {
        "affected_files": [
            {
                "file": "lib/api/users.dart",
                "matched_changes": ["/api/users"],
                "evidence": [
                    {
                        "line": 12,
                        "text": 'client.get("/api/users");',
                    }
                ],
            }
        ]
    }

    monkeypatch.setattr(
        service_module,
        "analyze_frontend",
        lambda **kwargs: frontend_result,
    )

    class HallucinatingImpactAgent:
        def analyze(self, api_change, affected_files):
            return (
                "Summary: Possible API impact.\n"
                "Findings: lib/admin.dart is affected by the change.\n"
                "Suggested fixes: Inspect the API call.\n"
                "Confidence: Low - requires verification.\n"
                "Limitations: Text matching cannot prove runtime failure."
            )

    monkeypatch.setattr(
        service_module,
        "ImpactAgent",
        HallucinatingImpactAgent,
    )

    result = service_module.ImpactAnalysisService().analyze(
        frontend_path="unused-test-path",
        api_change={"changes": []},
    )

    assert result["ai_status"] == "unavailable"
    assert "lib/admin.dart" in result["ai_analysis"]
    assert result["frontend_analysis"] == frontend_result


def test_service_accepts_markdown_formatted_ai_report_headings(monkeypatch):
    """Accept valid AI reports with Markdown section headings."""

    frontend_result = {
        "affected_files": [
            {
                "file": "lib/api/users.dart",
                "matched_changes": ["/api/users"],
                "evidence": [
                    {
                        "line": 12,
                        "text": 'client.get("/api/users");',
                    }
                ],
            }
        ]
    }

    monkeypatch.setattr(
        service_module,
        "analyze_frontend",
        lambda **kwargs: frontend_result,
    )

    class MarkdownImpactAgent:
        def analyze(self, api_change, affected_files):
            return (
                "## Summary\nPossible API impact.\n"
                "## Findings\nThe endpoint matches the candidate file.\n"
                "## Suggested fixes\nInspect and update the API call.\n"
                "## Confidence\nMedium - requires verification.\n"
                "## Limitations\nText matching cannot prove runtime failure."
            )

    monkeypatch.setattr(
        service_module,
        "ImpactAgent",
        MarkdownImpactAgent,
    )

    result = service_module.ImpactAnalysisService().analyze(
        frontend_path="unused-test-path",
        api_change={"changes": []},
    )

    assert result["ai_status"] == "completed"
    assert "## Summary" in result["ai_analysis"]
    assert result["frontend_analysis"] == frontend_result
