# AI Agent Integration Status

## Current status

`ImpactAgent` analyzes possible frontend compatibility risks. `MigrationAgent` proposes corrected source code, and `VerificationAgent` reviews the original and proposed code.

The current backend application code does not invoke `MigrationAgent.generate_fix()` or `VerificationAgent.verify()` in an integrated workflow. The agents currently operate independently.

## Safe integration plan

1. Use impact analysis to identify a candidate file and a supported API compatibility risk.
2. Pass the relevant API change and original source code to `MigrationAgent.generate_fix()`.
3. Reject empty, malformed, or failed AI responses. Keep the original source unchanged.
4. Pass the original source and proposed source to `VerificationAgent.verify()`.
5. Treat an AI verdict as advisory only. A `VERIFIED` response does not prove that the code compiles, passes tests, or works at runtime.
6. Validate the proposed code using the appropriate language parser, analyzer, and relevant automated tests.
7. Present the proposal and validation results for human review before any explicit application of the change.

## Ownership and safety

Member 3's Day 6 work hardens migration/fix generation and adds isolated tests. Existing verification-agent implementation is retained to avoid duplicating Member 2's work. Any shared orchestration changes should be coordinated before implementation.
