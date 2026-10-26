# API Change Guard — Integration & Security Audit

## 1. Audit Scope

- Role: Member 3
- Branch: member3/integration-security-audit
- Starting commit: f7debe6b458bbc330ad47a95ec355d8ef08a3946
- Scope: backend integration tests, frontend checks, source upload security, GitHub integration, CI configuration, and documentation.
- Application code was not changed during this audit.

## 2. Automated Test Results

| Check | Result | Evidence |
|---|---|---|
| Backend tests | PASS | 84 passed in 1.52 seconds |
| Flutter analysis | PASS | No issues found |
| Flutter tests | PASS | All tests passed |
| Git working tree after cleanup | PASS | Clean |
| Remote GitHub Actions | PENDING | Confirm in GitHub Actions |

These results describe local execution against the audited checkout. They do not establish production readiness.

## 3. Integration Workflow

The test `backend/tests/test_day9_integration.py` exercises:

1. Project registration.
2. OpenAPI baseline upload.
3. Updated specification comparison.
4. Fix proposal generation.
5. Verification response handling.
6. Confirmation that the original source was not modified.

The integration test mocks impact analysis, fix generation, and verification. Therefore, it verifies backend route wiring and response handling, but does not prove that a live Ollama model produces a correct fix or that the proposed fix compiles or passes runtime tests.

Status: PASS for the mocked integration workflow; live AI end-to-end validation remains pending.

## 4. GitHub Repository Import

Code searches found repository URL handling in:

- `backend/app/routes/projects.py`
- `backend/app/services/project_service.py`

The project registration route stores the supplied repository URL. Searches did not find repository cloning or downloading logic.

Status: NOT IMPLEMENTED / NOT VERIFIED.

Recommendation: If GitHub import is a product requirement, implement and test it separately. Validate repository URLs, handle private and inaccessible repositories safely, avoid exposing credentials, and restrict outbound network access to prevent server-side request forgery (SSRF).

## 5. GitHub Webhook Security

The configuration defines `GITHUB_WEBHOOK_SECRET`, but searches found no webhook handler, `X-Hub-Signature-256` validation, HMAC verification, or constant-time signature comparison in the backend.

Status: NOT FOUND / NOT IMPLEMENTED.

Recommendation: If webhook support is required, validate signatures against the raw request body using HMAC-SHA256 and constant-time comparison. Reject missing or invalid signatures, fail closed when the secret is not configured, and test replay and malformed-request handling.

## 6. Source Upload Security

Existing tests passed for:

- ZIP path traversal rejection.
- Windows path traversal rejection.
- ZIP entry-count limits.
- Extracted-size limits.
- Cleanup of staging files after a failed upload.

Status: PASS for the tested cases.

These tests do not constitute a complete security assessment. Authentication, authorization, deployment configuration, and other attack surfaces require separate verification.

## 7. CI/CD Review

Workflow: `.github/workflows/api-change-guard.yml`

The workflow runs on pushes to `main`, pull requests targeting `main`, and manual dispatch. It installs backend dependencies, runs backend tests, compiles backend Python files, and checks required directories.

Findings:

- Backend validation CI is configured.
- Flutter analysis and Flutter tests are not included in this workflow.
- No deployment step is present.
- Remote GitHub Actions status has not yet been confirmed.

Status: CI CONFIGURED; REMOTE RESULT PENDING; DEPLOYMENT NOT SHOWN.

Recommendation: Consider adding Flutter dependency resolution, analysis, and tests to CI. Configure deployment separately if required.

## 8. Dependency and Documentation Findings

### Flutter dependencies

`flutter pub get` reported 20 packages with newer versions incompatible with the current constraints. This is not itself a test failure.

Recommendation: Review `flutter pub outdated` and upgrade dependencies in a separate, tested change rather than applying broad upgrades during the audit.

### README validation results

The README reports 79 backend tests passing and a failing Flutter widget test. The latest local results for this audit were 84 backend tests passing, Flutter analysis passing, and Flutter tests passing.

Recommendation: Update the README's validation section after confirming the intended baseline and whether those results should be described as local or CI results.

### Backend dependency files

`backend/requirements.txt` contains pinned package versions. The reported `backend/requirements-lock.txt` is empty.

Recommendation: Confirm whether the empty file is intentionally retained. Avoid treating it as a functioning lock file.

## 9. Prioritized Findings

| Priority | Finding | Recommended action |
|---|---|---|
| P1, if webhook support is required | No webhook signature validation found | Implement authentication and signature verification before enabling webhooks |
| P1, if GitHub import is required | Registration stores a URL but does not import repository contents | Define and implement a secure import workflow |
| P2 | README validation results are stale | Update documented test counts and outcomes |
| P2 | Flutter checks are absent from CI | Add Flutter analysis and tests to the workflow |
| P3 | Dependency update notices and empty lock file | Review dependency maintenance policy |

Priorities are provisional and depend on the product's agreed requirements.

## 10. Acceptance Checklist

- [x] Backend automated tests pass locally.
- [x] Flutter analysis passes locally.
- [x] Flutter tests pass locally.
- [x] Tested ZIP upload security cases pass.
- [x] Mocked backend integration workflow passes.
- [ ] Actual GitHub repository import verified.
- [ ] Webhook security implemented and verified, if required.
- [ ] Remote GitHub Actions run confirmed.
- [ ] README validation section corrected.
- [ ] Live AI fix generation and verification exercised without mocks, if required.
- [ ] Deployment pipeline verified, if deployment is in scope.

## 11. Audit Conclusion

The local automated test suites passed for the audited checkout. Source upload protections have positive test coverage, and the mocked backend workflow is functional. However, repository URL registration must not be represented as a working GitHub import feature. Webhook signature verification was not found, remote CI remains unconfirmed, and the README's validation summary needs updating.

Items marked pending or not implemented must remain open until verified or explicitly excluded from the agreed requirements.
