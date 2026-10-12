# AI Agent Integration Status

## Current workflow

The backend provides separate stages for API comparison, frontend impact analysis, fix proposal generation, and fix verification.

1. **API comparison:** `POST /api/projects/<project_id>/compare` compares an uploaded OpenAPI specification with the saved baseline. It returns a change report and attempts frontend impact analysis.
2. **Frontend impact analysis:** `POST /api/projects/<project_id>/impact-analysis` analyzes Dart source files against a supplied API-change report.
3. **Fix generation:** `POST /api/projects/<project_id>/generate-fix` passes the API change and original source code to `MigrationAgent.generate_fix()`.
4. **Verification:** The fix-generation route passes the original and proposed source code to `VerificationAgent.verify()` and returns a verdict and explanation.

These are separate API operations. The comparison route does not automatically generate, verify, or apply a source-code fix. The generated proposal is returned for review and does not modify the original source file.

## Impact-analysis behavior

`ImpactAnalysisService` uses `analyze_frontend()` to identify candidate Dart files by matching API paths and, when supplied, HTTP methods.

The analyzer provides candidate file matches and source-line evidence. It uses text-based detection rather than a full Dart parser. Consequently, a file that is not listed is not guaranteed to be unaffected, and matches should be reviewed in context.

When candidate files exist, the service requests an AI report containing these sections:

- Summary
- Findings
- Suggested fixes
- Confidence
- Limitations

If the AI report is empty, invalid, incomplete, or raises an exception, the service marks AI analysis as unavailable while preserving the frontend analysis results. When no candidate files are found, AI analysis is skipped and the absence of matches should not be treated as proof that no impact exists.

## Fix-generation and verification safeguards

`MigrationAgent.generate_fix()`:

- Requires non-empty source code.
- Requests the smallest relevant code change.
- Rejects empty responses and responses wrapped in Markdown code fences.
- Returns a proposal rather than modifying project files.
- Does not independently parse or compile proposed Dart code.

`VerificationAgent.verify()`:

- Accepts only `VERIFIED` or `REJECTED` as the first response line.
- Requires a non-empty explanation.
- Rejects malformed responses and reports AI-service failures as rejected verification.

The `/generate-fix` route validates request data and handles generation or verification failures. It returns proposed code separately and reports `original_code_modified: false`.

A `REJECTED` verification verdict means the proposal was not accepted by the verification step. A `VERIFIED` verdict is advisory and does not establish that the code compiles, passes tests, or works at runtime.

## Limitations and recommended review

Before applying a generated proposal:

1. Review the proposed changes against the original source.
2. Run the appropriate Dart formatter and analyzer.
3. Run relevant automated tests.
4. Verify the affected API behavior.
5. Have a developer review the change before applying it.

The current workflow does not automatically apply generated fixes or independently prove their correctness.

## Reproducible demo scenario

Use the provided API test cases to demonstrate removal of an endpoint:

1. Create a project and upload the baseline OpenAPI specification, which includes `GET /users`.
2. Upload the updated specification, which removes `GET /users`, using the comparison endpoint.
3. Review the breaking-change report and the frontend impact-analysis results.
4. Inspect the candidate Dart files and source-line evidence, if any.
5. Submit the relevant API change and original source code to the fix-generation endpoint.
6. Review the proposed code and its verification verdict and explanation.
7. Confirm that the original source remains unchanged.

The impact analysis and AI verification steps may be mocked in automated integration tests. Such tests validate the API workflow and response contracts; they do not prove the behavior of a live Ollama model.

## Testing approach

Backend tests should use isolated temporary project storage and mocked AI agents for repeatable route integration tests. They should cover successful requests, invalid inputs, empty or malformed AI responses, AI-service failures, incomplete impact reports, and the separation between fix proposals and automatic file modification.

Run the backend test suite with:


```powershell
$env:PYTHONPATH = (Resolve-Path .\backend).Path
py -3.12 -m pytest .\backend\tests -v
```

