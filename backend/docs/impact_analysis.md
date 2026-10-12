\# AI Impact Analysis



\## Purpose

Analyze frontend source files for potential impact from API changes.



\## Candidate File Detection

The frontend analyzer scans Dart files and searches for evidence related to changed API endpoint paths and HTTP methods. It excludes generated and tool-specific directories such as `build`, `.dart\_tool`, `.git`, and `.idea`.



\## AI Analysis

The impact analysis service analyzes relevant candidate-file information using the AI impact agent. The report should distinguish observed evidence from assumptions and must not treat a candidate file as confirmed breakage.



\## Report Sections

The AI report includes:

\- Summary

\- Findings

\- Suggested fixes

\- Confidence

\- Limitations



\## Failure Handling

If AI analysis is unavailable, the service should preserve available frontend analysis results and report the AI analysis status appropriately. If no candidate files are found, AI analysis can be skipped.



\## Limitations

A file not listed as a candidate is not guaranteed to be unaffected. AI-generated suggestions require developer review and testing before implementation.

