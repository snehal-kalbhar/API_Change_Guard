# API Change Guard

API Change Guard helps developers identify API specification changes and investigate their potential impact on frontend source code. It also supports AI-assisted fix proposals and verification.

## Features

- Compare OpenAPI specifications to identify API changes.
- Detect potentially affected frontend source files.
- Generate AI-assisted source-code fix proposals.
- Verify proposed fixes and return a verdict with an explanation.
- Run automated backend tests for API behavior and error handling.

## Project Structure

- `backend/` — Flask application, API routes, analyzers, AI agents, services, and tests.
- `frontend/` — Flutter application.
- `backend/docs/` — AI integration and impact-analysis documentation.
- `docs/` — Additional project documentation.
- `.github/workflows/` — GitHub Actions validation workflow.

## Backend Setup

Use Python 3.12.

Create a virtual environment from the repository root:

```powershell
py -3.12 -m venv backend\.venv
.\backend\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
```

Run the backend tests:

```powershell
$env:PYTHONPATH = (Resolve-Path .\backend).Path
py -3.12 -m pytest .\backend\tests -v
```

Check Python syntax:

```powershell
py -3.12 -m compileall .\backend\app
```

## Flutter Setup

Install Flutter and ensure `flutter` is available in your terminal.

```powershell
cd frontend
flutter pub get
flutter analyze
flutter test
```

Return to the repository root using `cd ..`.

## Typical Workflow

1. Register a project and provide its frontend source.
2. Upload or select API specifications and compare them.
3. Review the breaking-change report and potential frontend impact.
4. Inspect source evidence for candidate files.
5. Request a fix proposal for the relevant API change and source code.
6. Review the proposed code, verification verdict, and explanation.
7. Run the appropriate formatter, analyzer, and tests before applying a fix.

## AI Limitations and Safety

- Frontend impact detection uses text-based matching and may miss indirect or dynamic API calls.
- A candidate file is evidence of a possible relationship, not proof of a breaking change.
- An AI analysis marked `completed` does not mean its conclusions are verified.
- A `VERIFIED` verdict is advisory; it does not prove compilation, passing tests, or correct runtime behavior.
- Generated fixes are proposals and are not automatically applied to the original source file.
- Review and test proposed changes before applying them.

## Documentation

- `backend/docs/ai_agent_integration.md`
- `backend/docs/impact_analysis.md`
- `docs/ai-impact-analysis.md`

## Continuous Integration

The GitHub Actions workflow in `.github/workflows/api-change-guard.yml` installs backend dependencies, runs backend tests, checks Python syntax, and validates required repository directories.

## Current Validation

The backend test suite most recently completed locally with 79 passing tests. Python syntax compilation also completed successfully. Flutter analysis passed, but the Flutter widget test failed and requires investigation. Re-run checks against your current checkout before relying on these results.
