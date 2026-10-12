
from app.ai import verification_agent as verification_module


def test_verification_agent_returns_verified_response(monkeypatch):
    monkeypatch.setattr(
        verification_module.AgentManager,
        "ask",
        lambda self, prompt: (
            "VERIFIED\nThe proposed fix addresses the API change."
        ),
    )

    agent = verification_module.VerificationAgent()

    result = agent.verify(
        api_change={"changes": []},
        original_code='client.get("/api/users")',
        fixed_code='client.get("/api/v2/users")',
    )

    assert result.startswith("VERIFIED")
    assert "addresses the API change" in result


def test_verification_agent_returns_rejected_response(monkeypatch):
    monkeypatch.setattr(
        verification_module.AgentManager,
        "ask",
        lambda self, prompt: (
            "REJECTED\nThe proposed fix does not address the change."
        ),
    )

    agent = verification_module.VerificationAgent()

    result = agent.verify(
        api_change={"changes": []},
        original_code='client.get("/api/users")',
        fixed_code='client.get("/api/users")',
    )

    assert result.startswith("REJECTED")
    assert "does not address the change" in result


def test_verification_agent_rejects_invalid_response(monkeypatch):
    monkeypatch.setattr(
        verification_module.AgentManager,
        "ask",
        lambda self, prompt: "Maybe the code is correct.",
    )

    agent = verification_module.VerificationAgent()

    result = agent.verify(
        api_change={"changes": []},
        original_code="original code",
        fixed_code="proposed code",
    )

    assert result.startswith("REJECTED")
    assert "not verified" in result

def test_verification_agent_rejects_when_ai_service_fails(monkeypatch):
    def fail_ask(self, prompt):
        raise ConnectionError("AI service unavailable")

    monkeypatch.setattr(
        verification_module.AgentManager,
        "ask",
        fail_ask,
    )

    agent = verification_module.VerificationAgent()

    result = agent.verify(
        api_change={"changes": []},
        original_code='client.get("/api/users")',
        fixed_code='client.get("/api/v2/users")',
    )

    assert result.startswith("REJECTED")
    assert "AI service unavailable" in result
    