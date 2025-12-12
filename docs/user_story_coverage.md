# User Story Coverage

This matrix maps the authoritative user stories (Epics 1–5) provided in the latest spec hand-off to the
current implementation. Each row lists the status plus concrete evidence paths so the demo crew can show
exactly where a story lives in the repo.

## Summary (temporary placeholder)

| Metric | Count |
| ------ | ----- |
| Total stories referenced below | 25 |
| Implemented | 7 |
| Partial | 14 |
| Not Implemented | 4 |

### What the current demo covers well
- Submit → Review → Login → Run wizard (now with template picker, role-aware sidebar, backend health gating, and live action timelines) that drives `/api/tasks/`, `/api/tasks/{id}/execute/`, and screenshot evidence.
- Session/login lifecycle with `/api/sessions/*`, mockable agent execution (`AGENT_USE_MOCK=true`) and pagination-ready task history.
- Pause/resume/cancel APIs plus health/status endpoints provide a minimum viable operations surface.

### Explicitly out of scope in this iteration
- RBAC/governance features (no multi-user directory, approvals, or policy enforcement).
- Task planning/templates beyond ad-hoc natural-language commands.
- Collaboration artifacts (shared annotations, exported reports) and advanced observability/metrics.

## Coverage Matrix

| Epic | Story ID | Role | Priority | Title | Implemented? | Evidence | Notes |
|------|----------|------|----------|-------|--------------|----------|-------|
| 1 – User Management & Security | 1.1 | Admin | Must | Manage users & roles | Partial | backend/apps/sessions/models.py (role fields), frontend/app/page.tsx (role selector) | Demo users select roles, permissions, and sessions inherit grants; no persistent directory yet. |
| 1 – User Management & Security | 1.2 | Analyst | Must | Role-based views | Partial | backend/apps/tasks/views.py (`_list_tasks` role filter), frontend/app/page.tsx (role-aware UI) | Analysts see only their tasks; admin can approve any task. |
| 1 – User Management & Security | 1.3 | MLOps | Must | Secret management | Partial | apps/governance/services.py (SecretManager), tasks/views.py (redaction), README.md | Secrets/redaction supported via DB + env hints, but no full vault integration. |
| 1 – User Management & Security | 1.4 | DevOps | Must | Permission grants for infra | Partial | backend/apps/sessions/views.py (permission_grants), frontend/app/page.tsx (role UX) | Grants computed per session and exposed to UI; enforcement is policy-based rather than per-resource. |
| 1 – User Management & Security | 1.5 | BO | Should | Compliance overview | Partial | backend/apps/governance/views.py (`get_metrics`, `list_logs`), frontend/app/page.tsx (metrics + audit log cards) | Provides summaries/logs but no external auditor export. |
| 2 – Task Planning & Templates | 2.1 | Admin | Should | Template management | No | — | Standard task templates/planners not yet implemented. |
| 2 – Task Planning & Templates | 2.2 | Analyst | Must | Natural-language task submission | Yes | backend/apps/tasks/views.py (`build_plan_steps`), frontend/app/page.tsx (NL input + plan preview) | NL commands captured, plan steps generated, displayed in Review step. |
| 2 – Task Planning & Templates | 2.3 | MLOps | Must | Parameterize ML workflows | Partial | frontend/app/page.tsx (`businessSummary` field), backend/apps/tasks/models.py (`plan_steps`, `business_summary`) | Captures task metadata & plan parameters, but no ML-specific schema yet. |
| 2 – Task Planning & Templates | 2.4 | DevOps | Must | Config updates via tasks | Partial | backend/apps/tasks/views.py (policy keywords + approvals), dry-run executor | Tasks can request infra/config changes with guardrails/approvals; no direct infra API integration. |
| 2 – Task Planning & Templates | 2.5 | BO | Should | High-level task approvals | Yes | backend/apps/tasks/views.py (`approve_task`), frontend/app/page.tsx (admin approval UI), backend/tests/test_api.py::TestTaskManagementAPI::test_admin_can_approve_task | Approval workflow blocks execution until approved. |
| 3 – Execution & Safety | 3.1 | Admin | Should | Session oversight | Partial | backend/apps/sessions/views.py (`get_sessions_overview`), frontend/app/page.tsx (session card) | Shows active sessions/roles but no multi-session control center. |
| 3 – Execution & Safety | 3.2 | Analyst | Must | Dry-run previews | Yes | backend/apps/tasks/models.py (`is_dry_run`), task_executor.py (short-circuit), frontend/app/page.tsx (dry-run toggle) | Tasks can run in dry-run mode with plan summaries and completion logs. |
| 3 – Execution & Safety | 3.3 | MLOps | Must | Automated model deployments | No | — | No dedicated ML deployment executor yet. |
| 3 – Execution & Safety | 3.4 | DevOps | Must | Service operations automation | Partial | Existing task queue + executor, approvals, monitoring | Automation runs through Browser-Use agent/mocks; advanced service catalog still pending. |
| 3 – Execution & Safety | 3.5 | BO | Could | Execution summaries | Partial | backend/apps/tasks/models.py (`business_summary`, `result_summary`), frontend/app/page.tsx (summary display, CSV export) | Generates plan + CSV report usable for stakeholder readouts. |
| 4 – Monitoring, Evidence, Insights | 4.1 | Admin | Must | Global audit trails | Yes | apps/governance/models.py (`AuditLog`), services.py (`audit_logger`), backend/tests/test_api.py (logs test) | Every major action (session, approvals, execution) logged & exposed via REST + UI. |
| 4 – Monitoring, Evidence, Insights | 4.2 | Analyst | Should | Run replays | Partial | backend/apps/tasks/views.py (`get_task_evidence`), frontend/app/page.tsx (evidence button, comments), frontend/renderer/components/history/HistoryPanel.tsx | Evidence bundles now include action timelines + refreshed history view; still no GIF/video replay. |
| 4 – Monitoring, Evidence, Insights | 4.3 | MLOps | Must | Evidence bundles | Yes | backend/apps/tasks/views.py (`get_task_evidence`, report download), frontend/app/page.tsx (`handleFetchEvidence`) | Bundled screenshots, plan, comments, and downloadable CSV. |
| 4 – Monitoring, Evidence, Insights | 4.4 | DevOps | Must | Monitoring dashboards | Partial | backend/apps/governance/views.py (`get_metrics`), frontend/app/page.tsx (metrics card) | Provides live counts per status/role; full dashboard still lightweight. |
| 4 – Monitoring, Evidence, Insights | 4.5 | BO | Should | KPI dashboards | Partial | README demo, metrics endpoint, CSV export | KPIs surfaced as aggregate counts and CSV exports; full business dashboard pending. |
| 5 – Governance & Collaboration | 5.1 | Admin | Must | Policy enforcement | Partial | Sensitive keyword policy + approval gate (`requires_approval`), tests in backend/tests/test_api.py | Basic policy engine enforced via keywords and admin approval; extensible rules TBD. |
| 5 – Governance & Collaboration | 5.2 | Analyst | Should | Sharing & comments | Yes | backend/apps/tasks/models.py (`TaskComment`), views (`task_comments`), frontend/app/page.tsx (comments panel) | Team comments thread persisted per task with role metadata. |
| 5 – Governance & Collaboration | 5.3 | MLOps | Should | Workflow integrations | No | — | No CI/CD connector shipped yet. |
| 5 – Governance & Collaboration | 5.4 | DevOps | Should | Team workflows | Partial | Comments + approvals + audit logs across roles | Lightweight workflow plus audit history implemented; full multi-step routing pending. |
| 5 – Governance & Collaboration | 5.5 | BO | Could | Reporting exports | Yes | backend/apps/tasks/views.py (`download_task_report`), frontend/app/page.tsx (evidence/download CTA) | CSV export per task for business reporting; integrates with evidence data. |
