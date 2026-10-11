\# AI Impact Analysis



\## Overview



The AI Impact Analysis feature connects static frontend candidate detection with AI-assisted analysis of possible API compatibility risks. It helps identify Dart frontend files that may be affected by API changes.



A candidate file is not proof of a confirmed breaking change. The analysis must distinguish observed source evidence from assumptions and uncertainty.



\## How It Works



1\. The API change detection service identifies changes in the API specification.

2\. The frontend analyzer scans Dart files for matching endpoint paths and, where available, HTTP method patterns.

3\. The analyzer records candidate file paths, matched changes, and source evidence including line numbers and text.

4\. The impact analysis service sends candidate files and their evidence to the AI impact agent.

5\. The service returns static frontend results together with the AI analysis and its status.



The frontend analyzer uses text-based matching. It is not a complete Dart parser and cannot prove that a file makes a particular API call.



\## AI Analysis Status



The impact analysis service reports one of the following statuses:



\- \*\*completed\*\* — AI analysis was attempted and returned a report.

\- \*\*unavailable\*\* — AI analysis failed. Static frontend analysis results are retained.

\- \*\*skipped\*\* — No candidate files were found, so the AI agent was not called.



A skipped analysis does not guarantee that the frontend is unaffected.



\## Evidence and Confidence



The AI agent receives the API changes and available evidence for each candidate file. Its instructions require it to:



\- Identify the API change and the candidate file it may affect.

\- Use the supplied evidence rather than inventing source code or runtime behavior.

\- Quote source evidence accurately.

\- Explain uncertainty when evidence is insufficient.

\- Treat endpoint text matches as candidates, not confirmed API calls.

\- Suggest fixes only when supported by the available information.



Confidence should reflect the quality and completeness of the supplied evidence. A possible impact must not be presented as a confirmed breakage without sufficient evidence.



\## Report Structure



The intended AI report contains these sections:



\- \*\*Summary\*\* — A concise overview of the possible impact.

\- \*\*Findings\*\* — Candidate file, API change, evidence, and possible impact.

\- \*\*Suggested fixes\*\* — Practical recommendations supported by the evidence.

\- \*\*Confidence\*\* — High, Medium, or Low, with a reason.

\- \*\*Limitations\*\* — Constraints and missing information.

\- \*\*Analysis status\*\* — Whether analysis completed, was unavailable, or was skipped.



The service currently returns the AI status separately in `ai\_status`, with the report in `ai\_analysis`. The report prompt should include an Analysis status section for consistency.



\## Error Handling



If the AI agent raises an exception, the service reports the AI analysis as unavailable and preserves the static frontend analysis results.



When there are no candidate files, the service skips the AI call and returns an explanatory message. This avoids unnecessary AI requests and does not claim that the frontend is unaffected.



Invalid or incomplete AI output should be treated cautiously. AI output is advisory and should not replace static findings or source-code verification.



\## Limitations



\- Frontend detection is based on text matching rather than full Dart syntax analysis.

\- Dynamic URLs, generated clients, indirect calls, and other patterns may not be detected.

\- Endpoint text matches can occur without an actual API call.

\- AI conclusions depend on the evidence supplied and may be incomplete.

\- A candidate file indicates a possible relationship, not a confirmed breaking change.

\- Suggested fixes require developer review and testing.



\## Testing



The impact analysis service tests verify that:



1\. Candidate files and their evidence are passed to the AI agent.

2\. AI failures preserve static frontend results and report an unavailable status.

3\. AI analysis is skipped when no candidate files are found.

4\. The AI agent is not called when the candidate list is empty.



The complete backend test suite should be run before submitting changes for review.



