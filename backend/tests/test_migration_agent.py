
import pytest

from app.ai import migration_agent as migration_module


API_CHANGE = {"removed_endpoint": "/api/users"}
SOURCE_CODE = 'client.get("/api/users")'
PROPOSED_CODE = 'client.get("/api/v2/users")'


def make_agent(monkeypatch, response=None, error=None, prompts=None):
    def fake_ask(self, prompt):
        if prompts is not None:
            prompts.append(prompt)
        if error is not None:
            raise error
        return response

    monkeypatch.setattr(
        migration_module.AgentManager,
        "ask",
        fake_ask,
    )
    return migration_module.MigrationAgent()


def test_generate_fix_returns_proposed_code(monkeypatch):
    agent = make_agent(monkeypatch, response=PROPOSED_CODE)

    result = agent.generate_fix(API_CHANGE, SOURCE_CODE)

    assert result == PROPOSED_CODE


@pytest.mark.parametrize("response", ["", "   ", "\n\t"])
def test_generate_fix_rejects_empty_response(monkeypatch, response):
    agent = make_agent(monkeypatch, response=response)

    with pytest.raises(ValueError, match="empty"):
        agent.generate_fix(API_CHANGE, SOURCE_CODE)


@pytest.mark.parametrize("response", [None, 123, [], {}])
def test_generate_fix_rejects_non_string_response(monkeypatch, response):
    agent = make_agent(monkeypatch, response=response)

    with pytest.raises(ValueError, match="string"):
        agent.generate_fix(API_CHANGE, SOURCE_CODE)


@pytest.mark.parametrize(
    "response",
    [
        "```python\nprint('hello')\n```",
        "print('hello')\n```",
    ],
)
def test_generate_fix_rejects_markdown_fences(monkeypatch, response):
    agent = make_agent(monkeypatch, response=response)

    with pytest.raises(ValueError, match="Markdown"):
        agent.generate_fix(API_CHANGE, SOURCE_CODE)


def test_generate_fix_wraps_ai_service_failure(monkeypatch):
    agent = make_agent(
        monkeypatch,
        error=ConnectionError("Ollama is unavailable"),
    )

    with pytest.raises(RuntimeError, match="AI service failed") as exc_info:
        agent.generate_fix(API_CHANGE, SOURCE_CODE)

    assert isinstance(exc_info.value.__cause__, ConnectionError)


def test_generate_fix_rejects_empty_source_code(monkeypatch):
    agent = make_agent(monkeypatch, response=PROPOSED_CODE)

    with pytest.raises(ValueError, match="Source code"):
        agent.generate_fix(API_CHANGE, "")


def test_prompt_requests_minimal_changes_and_no_file_writes(monkeypatch):
    prompts = []
    agent = make_agent(
        monkeypatch,
        response=PROPOSED_CODE,
        prompts=prompts,
    )

    agent.generate_fix(API_CHANGE, SOURCE_CODE)

    assert len(prompts) == 1
    prompt = prompts[0].lower()
    assert "smallest code change necessary" in prompt
    assert "modify only code directly necessary" in prompt
    assert "do not write, overwrite, or modify any files" in prompt
    assert "return only the proposed complete source code" in prompt
