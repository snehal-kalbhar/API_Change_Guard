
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
            return "Mock AI report"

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
    assert result["ai_analysis"] == "Mock AI report"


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
