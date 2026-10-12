# AI Agent Integration Status

## Current workflow

The backend provides separate stages for API comparison, frontend impact analysis, fix proposal generation, and fix verification.

1. **API comparison:** `POST /api/projects/<project_id>/compare` compares an uploaded OpenAPI specification with the saved baseline. It returns the change report and attempts frontend impact analysis.
2. **Frontend impact analysis:** `POST /api/projects/<project_id>/impact-analysis` analyzes Dart source files against a supplied API-change report.
3. **Fix generation:** `POST /api/projects/<project_id>/generate-fix` passes the API change and original source code to `MigrationAgent.generate_fix()`.
4. **Verification:** The fix-generation route passes the original and proposed source code to `VerificationAgent.verify()` and returns the verdict and explanation.

These are separate API operations. The comparison route does not automatically generate or apply a source-code fix.

## Impact-analysis behavior

`ImpactAnalysisService` uses `analyze_frontend()` to identify candidate Dart files by matching API paths and, when supplied, HTTP methods.

The analyzer provides file-level matches and source-line evidence. It is text-based detection, not a full Dart parser. A file that is not listed is not guaranteed to be unaffected.

When candidate files exist, the service requests an AI report containing these sections:

- Summary
- Findings
- Suggested fixes
- Confidence
- Limitations

If the AI report is empty, invalid, incomplete, or raises an exception, the service marks AI analysis as unavailable while preserving the frontend analysis results. When no candidate files are found, AI analysis is skipped.

## Fix-generation and verification safeguards

`MigrationAgent.generate_fix()`:

- Requires non-empty source code.
- Requests the smallest relevant code change.
- Rejects empty responses and responses wrapped in Markdown code fences.
- Returns a proposal rather than modifying project files.

`VerificationAgent.verify()`:

- Accepts only `VERIFIED` or `REJECTED` as the first response line.
- Requires a non-empty explanation.
- Rejects malformed responses and reports AI-service failures as rejected verification.

The `/generate-fix` route also validates request data and handles generation or verification failures. It returns proposed code separately and reports `original_code_modified: false`.

## Limitations

An AI `VERIFIED` verdict is advisory. It does not prove that the proposed code compiles, passes tests, or works at runtime. The current generation agent does not independently parse or compile proposed Dart code.

Before using a proposal:

1. Review the diff against the original source.
2. Run the appropriate Dart formatter, analyzer, and automated tests.
3. Verify the affected API behavior.
4. Have a developer review the change before applying it.

## Testing approach

Backend tests should use isolated temporary project storage and mocked AI agents for route integration tests. This makes tests repeatable without a running Ollama service and verifies API contracts, validation, failure handling, and the separation between proposals and automatic file modification.
