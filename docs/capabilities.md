# Cloud Console Automation – Capability Matrix

The agent supports a very small, read-only capability surface. Each natural-language instruction is parsed into a typed capability, executed through a dedicated Google Cloud client, and persisted as structured evidence on the `Task`. Anything outside this matrix is rejected up-front on the Review step with a reminder to switch to a supported intent.

| Capability | Description | Sample commands | Required parameters | Data returned | Backend implementation |
|------------|-------------|-----------------|---------------------|---------------|------------------------|
| `list_vms` | Inventory Compute Engine VM instances and their state. | “How many VM instances are running in project `core-infra`?”<br/>“List the GCE instances in project `alpha`, zone `us-central1-a`.” | `project_id` is required. Optional `zone` or `region` is parsed automatically. | Up to 50 VM rows with `name`, `status`, `zone`, `machineType`, `internalIp`, `externalIp`, plus metrics (`total`, `running`). | `CapabilityService._list_compute_instances` → `google-cloud-compute` `InstancesClient` (`list` or `aggregated_list`). |
| `list_projects` | Show the projects the service account can access. | “List all projects I can see.” | none | Project id, display name, and state. | `CapabilityService._list_projects` → `resource_manager_v3.ProjectsClient.list_projects`. |
| `list_service_accounts` | Enumerate service accounts for a project. | “List service accounts in project `payments-prod`.” | `project_id` required. | Display name, email, disabled flag + totals. | `CapabilityService._list_service_accounts` → `iam_admin_v1.IAMClient.list_service_accounts`. |
| `check_bigquery_api` | Verify if the BigQuery API is enabled. | “Is the BigQuery API enabled for project `analytics-prod`?” | `project_id` required. API defaults to `bigquery.googleapis.com`. | API name, state (`STATE_ENABLED` or `STATE_DISABLED`), timestamp, metrics. | `CapabilityService._check_bigquery_api` → `service_usage_v1.ServiceUsageClient.get_service`. |

## Planner → Executor contract

1. **Planner (`TaskPlanner`)**
   - Detects intents via lightweight keyword rules.
   - Extracts parameters (`project_id`, `zone`, `region`, `api_service`) into `PlanTaskParameters`.
   - Assigns a `risk_level` (`low`, `medium`, `high`) used for approvals.
   - Emits high-level `PlanStep`s such as `navigate`, `gcp_api`, `capture`.

2. **Executor (`ConsoleTaskExecutor`)**
   - Follows planner steps against Playwright/Chromium for evidence.
   - `gcp_api` steps delegate to `CapabilityService`, which runs the Google Cloud client call inside `asyncio.to_thread`.
   - Results are normalized into a shared payload schema via `build_result_payload` and saved to `task.result_payload`.

3. **Mock mode**
   - Shares the exact planner.
   - `build_mock_capability_result` mirrors the live payload structure with deterministic sample data, so UI/tests behave identically without real credentials.

## Extending the matrix

1. Add a new enum entry in `CapabilityType` and teach the planner to produce the relevant `TaskPlan`.  
2. Extend `CapabilityService` with the real API call and return a structured payload (columns, resources, metrics).  
3. Update `build_mock_capability_result` with believable mock data.  
4. Add planner/executor tests and wire up any UI presentation (the shared payload schema allows generic rendering).

Keeping the capability list tiny makes it easy to reason about audit scope, tests, and approvals while still delivering tangible, production-ready automations.
