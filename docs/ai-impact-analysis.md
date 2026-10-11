# AI Impact Analysis

## Overview

The AI Impact Analysis feature connects static frontend candidate detection with AI-assisted analysis of possible API compatibility risks. It helps identify Dart frontend files that may be affected by API changes.

A candidate file is not proof of a confirmed breaking change. The analysis must distinguish observed source evidence from assumptions and uncertainty.

## How It Works

1. The API change detection service identifies changes in the API specification.
2. The frontend analyzer scans Dart files for matching endpoint paths and, where available, HTTP method patterns.
3. The analyzer records candidate file paths, matched changes, and source evidence, including line numbers and source text.
4. The impact analysis service sends candidate files and their evidence to the AI impact agent.
5. The service returns static frontend results together with the AI analysis and its status.

The frontend analyzer uses text-based matching. It is not a complete Dart parser and cannot prove that a file makes a particular API call.

## AI Analysis Status

The impact analysis service reports one of the following statuses:

- **`completed`** — The AI returned a non-empty string report. This status does not mean that the findings are verified.
- **`unavailable`** — AI analysis failed, raised an exception, or returned an empty or invalid response. Static frontend analysis results are retained.
- **`skipped`** — No candidate files were found, so the AI agent was not called.

A skipped analysis does not guarantee that the frontend is unaffected.

## Evidence and Confidence

The AI agent receives the API changes and available evidence for each candidate file. Its instructions require it to:

- Identify the API change and the candidate file it may affect.
- Use supplied evidence rather than inventing source code or runtime behavior.
- Quote source evidence accurately.
- Explain uncertainty when evidence is insufficient.
- Treat endpoint text matches as candidates, not confirmed API calls.
- Suggest fixes only when supported by the available information.

Confidence should reflect the quality and completeness of the supplied evidence. A possible impact must not be presented as a confirmed breakage without sufficient evidence.

AI-generated confidence is advisory and is not an independently verified probability.

## Report Structure

The AI prompt requests these report sections:

- **Summary** — A concise overview of the possible impact.
- **Findings** — Candidate file, API change, exact evidence, and possible impact.
- **Suggested fixes** — Practical recommendations supported by the evidence.
- **Confidence** — High, Medium, or Low, with a reason.
- **Limitations** — Constraints and missing information.

The service returns the AI status separately in `ai_status` and the report or explanatory message in `ai_analysis`. The AI report is plain text; the service does not currently validate that all requested report sections are present.

## Error Handling

If the AI agent raises an exception, the service reports the AI analysis as unavailable and preserves the static frontend analysis results.

If the AI returns an empty string, whitespace-only text, or a non-string response, the service reports the AI analysis as unavailable and preserves the static frontend analysis results.

When there are no candidate files, the service skips the AI call and returns an explanatory message. This avoids unnecessary AI requests and does not claim that the frontend is unaffected.

AI output is advisory. It should not replace static findings, source-code review, or verification through appropriate tests.

## Limitations

- Frontend detection is based on text matching rather than full Dart syntax analysis.
- Dynamic URLs, generated clients, indirect calls, and other patterns may not be detected.
- Endpoint text matches can occur without an actual API call.
- AI conclusions depend on the evidence supplied and may be incomplete.
- A candidate file indicates a possible relationship, not a confirmed breaking change.
- The service checks whether the AI response is a non-empty string; it does not validate the truth of the report or enforce a structured schema.
- Suggested fixes require developer review and testing.

## Testing

The impact analysis service tests verify that:

1. Candidate files and their evidence are passed to the AI agent.
2. AI failures preserve static frontend results and report an unavailable status.
3. AI analysis is skipped when no candidate files are found.
4. Empty or whitespace-only AI responses are reported as unavailable.
5. An uncertain AI report remains advisory and is not converted into a confirmed failure by the service.

These tests use mocked agents for the AI-specific scenarios and do not require a live Ollama request.

Run the complete backend test suite from the `backend` directory:

```powershell
python -m pytest tests -v
```

Run the suite before submitting changes for review.
