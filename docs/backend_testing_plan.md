# Backend Testing Plan - Cloud Console Manager

## Overview

This document outlines a comprehensive 4-layer testing strategy for the Cloud Console Manager backend. The testing plan covers all critical components from LLM inference to API endpoints, ensuring robust, reliable automation of Google Cloud Platform tasks.

## Architecture Context

The backend is built on Django with the following key components:
- **Framework**: Django + Django REST Framework + Channels (WebSockets)
- **Database**: SQLite with Django ORM
- **Browser Automation**: browser-use library (CDP-based)
- **LLM Integration**: Google Vertex AI (Gemini models)
- **Apps**: agents, sessions, tasks, chat, screenshots

---

## Layer 1: Inference Layer Testing

### Purpose
Validate LLM integration, prompt engineering, response parsing, and error handling for Gemini/Vertex AI models.

### Components Under Test
- `backend/apps/agents/services/agent_manager.py` - `_get_llm()` method
- Integration with `langchain_google_vertexai.ChatVertexAI`
- Vertex AI authentication via service accounts
- Model configuration (gemini-2.0-flash-exp, gemini-2.5-flash, gemini-2.5-pro)

### Test Categories

#### 1.1 Authentication & Initialization
**Objective**: Ensure proper Vertex AI setup and credential handling

- **Valid credentials**: Test successful initialization with proper service account JSON
- **Missing credentials**: Verify graceful failure when `GOOGLE_APPLICATION_CREDENTIALS` is not set
- **Invalid credentials**: Test handling of malformed or expired service account keys
- **Project configuration**: Validate `GOOGLE_CLOUD_PROJECT` and `GOOGLE_CLOUD_LOCATION` settings
- **Scope validation**: Ensure credentials have `https://www.googleapis.com/auth/cloud-platform` scope

#### 1.2 Model Selection & Configuration
**Objective**: Validate different model configurations and parameters

- **Model availability**: Test each supported model (flash, pro) is accessible
- **Temperature settings**: Verify temperature parameter affects response randomness appropriately
- **Max retries**: Test retry logic with `max_retries=6` configuration
- **Token limits**: Validate handling of context window limits for different models
- **Streaming responses**: Test if streaming is properly handled (if supported)

#### 1.3 Prompt Engineering & Response Quality
**Objective**: Ensure prompts produce accurate, actionable responses

- **Task interpretation**: Test LLM correctly understands GCP automation tasks
- **Action extraction**: Verify structured actions can be parsed from responses
- **Context preservation**: Test multi-turn conversations maintain context
- **Ambiguity handling**: Validate LLM asks for clarification when needed
- **Error instructions**: Test LLM provides helpful error messages

#### 1.4 Error Handling & Resilience
**Objective**: Validate graceful degradation and recovery

- **API rate limits**: Test handling of Vertex AI quota exceeded errors
- **Network timeouts**: Verify retry logic for connection timeouts
- **Invalid responses**: Test parsing failures for malformed LLM outputs
- **Token exhaustion**: Validate handling when context exceeds token limits
- **Model unavailability**: Test fallback behavior when model is temporarily unavailable

#### 1.5 Performance & Cost
**Objective**: Monitor inference performance and cost efficiency

- **Response latency**: Measure time from request to first token (p50, p95, p99)
- **Token usage tracking**: Monitor input/output token consumption per request
- **Cost estimation**: Calculate per-request cost based on token usage
- **Caching effectiveness**: Test if repeated prompts benefit from caching
- **Batch processing**: Validate efficiency of multiple concurrent requests

### Test Data Requirements
- Sample GCP task descriptions (VMs, storage, networking, IAM)
- Edge cases: very long tasks, ambiguous tasks, multi-step workflows
- Error scenarios: timeouts, invalid JSON, non-English text

### Success Metrics
- 99%+ successful initialization with valid credentials
- <3s average response time for standard prompts
- Zero credential leaks in logs or error messages
- Graceful degradation on all error conditions
- Accurate task interpretation >95% of cases

---

## Layer 2: Browser-Use & Agents Layer Testing

### Purpose
Validate browser automation, agent lifecycle, CDP integration, and the persistent session workflow demonstrated in `examples/gcp_manual_login_persistent_new17.py`.

### Components Under Test
- `backend/apps/agents/services/agent_manager.py` - Agent lifecycle management
- `backend/apps/agents/services/browser_controller.py` - Browser instance control
- `backend/apps/agents/services/event_emitter.py` - Event-driven architecture
- `browser_use.Agent`, `browser_use.Browser` - Core browser-use library
- `browser_use/browser/session.py` - CDP session management
- `browser_use/browser/watchdogs/*` - Event watchdogs
- `examples/gcp_manual_login_persistent_new17.py` - Reference implementation

### Test Categories

#### 2.1 Browser Initialization & Lifecycle
**Objective**: Ensure browser starts, runs, and stops cleanly

- **Headless vs headed mode**: Test both configurations work correctly
- **CDP port binding**: Verify browser exposes CDP on configured port (9222)
- **Profile persistence**: Test browser profile loads saved state correctly
- **Cookie restoration**: Validate cookies are loaded from `cookies_path`
- **Multiple instances**: Test system prevents multiple simultaneous browser instances
- **Graceful shutdown**: Verify `browser.kill()` cleans up all processes
- **Crash recovery**: Test system detects and recovers from browser crashes

#### 2.2 Agent State Machine
**Objective**: Validate agent state transitions and control flow

- **IDLE → RUNNING**: Test task execution triggers state change
- **RUNNING → PAUSED**: Verify pause mechanism stops agent at safe point
- **PAUSED → RUNNING**: Test resume continues from paused state
- **RUNNING → COMPLETED**: Validate successful task completion flow
- **RUNNING → FAILED**: Test error scenarios properly mark task as failed
- **State queries**: Verify `get_agent_status()` returns accurate state
- **Concurrent state changes**: Test race conditions during rapid state transitions

#### 2.3 Persistent Session Workflow (GCP Login Pattern)
**Objective**: Replicate and test the workflow from `gcp_manual_login_persistent_new17.py`

- **Initial navigation**: Test agent navigates to `https://console.cloud.google.com`
- **Login detection**: Verify system detects when GCP login is required
- **Manual login pause**: Test agent waits for user manual login
- **Login persistence**: Validate cookies persist across agent tasks
- **Session reuse**: Test multiple tasks reuse same browser instance with `keep_alive=True`
- **Command loop**: Verify repeated task execution without browser restart
- **Connection health checks**: Test `ensure_browser_connected()` logic handles WebSocket timeouts
- **Browser reconnection**: Validate automatic reconnection after idle periods

#### 2.4 CDP Integration & Watchdogs
**Objective**: Ensure Chrome DevTools Protocol integration works correctly

- **CDP client initialization**: Test `_cdp_client_root` setup and connection
- **Page navigation**: Verify `page.goto()` and URL changes
- **Element interaction**: Test clicking, typing, scrolling via CDP
- **Screenshot capture**: Validate screenshot watchdog captures at correct times
- **Download handling**: Test downloads watchdog processes PDF and file downloads
- **Popup management**: Verify popup watchdog handles JavaScript dialogs
- **Security enforcement**: Test security watchdog blocks unauthorized domains
- **DOM extraction**: Validate DOM watchdog extracts page structure correctly

#### 2.5 Agent Action Execution
**Objective**: Test agent can perform GCP automation tasks

- **Task decomposition**: Verify agent breaks complex tasks into steps
- **Action sequencing**: Test agent executes steps in logical order
- **Error recovery**: Validate agent retries failed actions appropriately
- **Navigation tasks**: Test "go to Compute Engine" style commands
- **Form filling**: Verify agent can fill GCP creation forms
- **Button clicking**: Test agent finds and clicks correct UI elements
- **Verification steps**: Validate agent confirms actions completed
- **Screenshot logging**: Test screenshots are captured at each step

#### 2.6 Event System & Logging
**Objective**: Validate event-driven architecture and observability

- **Event emission**: Test `event_emitter.emit_*` methods fire correctly
- **Browser ready events**: Verify CDP port emitted on browser start
- **Task lifecycle events**: Test started/paused/resumed/completed events
- **Login events**: Validate login required/complete events
- **Step logging**: Test `create_step_logger()` captures agent steps
- **Screenshot handler**: Verify `ScreenshotHandler` triggers on expected log messages
- **History serialization**: Test `serialize_history()` converts agent history correctly

#### 2.7 Error Handling & Resilience
**Objective**: Ensure robust error handling throughout agent layer

- **Browser not started**: Test operations fail gracefully when browser is None
- **WebSocket disconnection**: Verify reconnection logic handles dropped connections
- **Page load timeout**: Test agent handles slow-loading pages
- **Element not found**: Validate agent retries when elements are missing
- **Max failures exceeded**: Test agent stops after `max_failures=5` attempts
- **Unexpected navigation**: Verify agent handles redirects and pop-ups
- **Resource cleanup**: Test all resources freed even on exceptions

### Test Data Requirements
- Mock GCP console HTML pages for isolated testing
- Sample task commands (navigate, create VM, list buckets, etc.)
- Browser profile fixtures with various authentication states
- CDP event sequences for common scenarios

### Success Metrics
- 100% browser start/stop success rate
- Zero orphaned Chrome processes after tests
- Agent state transitions follow valid paths 100% of time
- Persistent sessions work across 10+ consecutive tasks
- Event emission covers all critical state changes
- Screenshots captured at expected intervals
- Connection recovery succeeds after timeouts

---

## Layer 3: Database & Persistence Layer Testing

### Purpose
Validate Django ORM models, data integrity, relationships, migrations, and persistence operations.

### Components Under Test
- `backend/apps/sessions/models.py` - BrowserSession model
- `backend/apps/tasks/models.py` - Task model
- `backend/apps/chat/models.py` - ChatSession, ChatMessage models
- `backend/apps/screenshots/models.py` - Screenshot model (implied)
- `backend/apps/*/serializers.py` - DRF serializers
- Database migrations and schema integrity

### Test Categories

#### 3.1 Model Schema & Constraints
**Objective**: Ensure database schema matches business requirements

- **Primary keys**: Verify all models use UUIDField correctly
- **Foreign keys**: Test CASCADE behavior on session deletion
- **Unique constraints**: Validate single active session enforcement
- **Indexes**: Verify indexes exist on frequently queried fields
- **Field validation**: Test max_length, choices, null constraints
- **Default values**: Validate default field values (timestamps, status)
- **Timestamps**: Test auto_now, auto_now_add behavior

#### 3.2 BrowserSession Model
**Objective**: Test browser session lifecycle persistence

- **Session creation**: Test new session creates with default values
- **Active session query**: Verify `get_active_session()` returns correct session
- **Single active session**: Test creating new session deactivates others
- **Profile paths**: Validate profile_path and cookies_path storage
- **GCP login flag**: Test gcp_logged_in updates correctly
- **Last URL tracking**: Verify last_url updates on navigation
- **Session deactivation**: Test `deactivate()` method marks session inactive
- **Orphaned sessions**: Verify cleanup of old inactive sessions

#### 3.3 Task Model
**Objective**: Test task lifecycle and status transitions

- **Task creation**: Test task links to session with ForeignKey
- **Status transitions**: Verify valid status flow (pending→running→completed/failed)
- **Timestamps**: Test started_at and completed_at set correctly
- **Current task query**: Verify `get_current_task()` finds running task
- **Mark running**: Test `mark_running()` sets status and started_at
- **Mark paused**: Validate `mark_paused()` updates status
- **Mark completed**: Test `mark_completed()` with result_summary
- **Mark failed**: Verify `mark_failed()` stores error_message
- **Task cascade deletion**: Test task deletion when session deleted

#### 3.4 Chat Models
**Objective**: Test conversation history persistence

- **ChatSession creation**: Test chat session links to browser session
- **Message creation**: Verify messages link to chat session and task
- **Message types**: Test all message_type choices are valid
- **Message ordering**: Verify messages order by timestamp correctly
- **Metadata storage**: Test JSONField stores arbitrary metadata
- **Message filtering**: Validate queries by session, task, type
- **Chat history retrieval**: Test efficient pagination of message history
- **Related deletion**: Verify messages deleted when session deleted

#### 3.5 Serializers & Data Validation
**Objective**: Test DRF serializers correctly transform data

- **Model to JSON**: Test serializers convert models to dict
- **JSON to model**: Verify deserialization creates valid models
- **Field inclusion**: Test only expected fields are serialized
- **Nested relationships**: Validate foreign key serialization
- **Read-only fields**: Test id, timestamps cannot be modified
- **Required fields**: Verify required field validation
- **Custom validation**: Test any custom validator logic
- **Error messages**: Validate clear error messages on validation failure

#### 3.6 Database Transactions
**Objective**: Ensure data consistency under concurrent access

- **Atomic operations**: Test transaction rollback on errors
- **Race conditions**: Verify concurrent session creation doesn't break constraints
- **Lock timeouts**: Test SQLite timeout configuration handles contention
- **Batch operations**: Validate bulk_create and bulk_update work correctly
- **Query performance**: Test query count and N+1 query detection
- **Connection pooling**: Verify database connections are reused appropriately

#### 3.7 Migrations & Schema Changes
**Objective**: Test database evolution and backwards compatibility

- **Migration execution**: Verify all migrations apply cleanly
- **Forward migrations**: Test migrations from empty DB to current schema
- **Reverse migrations**: Validate rollback doesn't lose data
- **Data migrations**: Test any data transformation migrations
- **Schema validation**: Verify `manage.py check` passes
- **Migration conflicts**: Test no conflicting migration files

### Test Data Requirements
- Factory patterns for creating test model instances
- Fixtures for complex object graphs (session → tasks → messages)
- Edge cases: empty strings, max length strings, special characters
- Concurrent access simulation data

### Success Metrics
- 100% migration success rate
- Zero constraint violations in test runs
- All model methods have 100% code coverage
- Serializers correctly validate 100% of test cases
- Query count stays constant as data grows (no N+1)
- Transaction rollbacks preserve database consistency

---

## Layer 4: API & Integration Testing

### Purpose
Validate REST API endpoints, WebSocket connections, request/response formats, authentication, and end-to-end workflows.

### Components Under Test
- `backend/config/urls.py` - URL routing configuration
- `backend/apps/*/urls.py` - App-specific routes
- `backend/apps/*/views.py` - API view logic
- `backend/apps/agents/consumers.py` - WebSocket consumers
- `backend/apps/agents/routing.py` - WebSocket routing
- `backend/core/health_views.py` - Health check endpoints
- `backend/core/middleware.py` - Error handling middleware

### Test Categories

#### 4.1 Session Management API
**Objective**: Test browser session CRUD operations

**Endpoints:**
- `POST /api/sessions/` - Create new session
- `GET /api/sessions/` - List all sessions
- `GET /api/sessions/{id}/` - Retrieve session details
- `PATCH /api/sessions/{id}/` - Update session (e.g., mark logged in)
- `DELETE /api/sessions/{id}/` - Delete session

**Test Cases:**
- **Create session**: Verify new session created with defaults
- **List sessions**: Test pagination and filtering by is_active
- **Retrieve session**: Validate single session retrieval by UUID
- **Update session**: Test partial updates (gcp_logged_in, last_url)
- **Delete session**: Verify cascade deletion of related tasks/chat
- **Active session**: Test endpoint to get current active session
- **Validation errors**: Test invalid UUID, missing fields return 400
- **Not found**: Verify 404 for non-existent session

#### 4.2 Task Management API
**Objective**: Test task creation and status management

**Endpoints:**
- `POST /api/tasks/` - Create new task
- `GET /api/tasks/` - List tasks
- `GET /api/tasks/{id}/` - Retrieve task details
- `PATCH /api/tasks/{id}/` - Update task status
- `POST /api/tasks/{id}/execute/` - Execute task (triggers agent)

**Test Cases:**
- **Create task**: Test task creation with command and session_id
- **List tasks**: Verify filtering by session, status
- **Retrieve task**: Test getting task details including result_summary
- **Execute task**: Validate task execution triggers agent
- **Pause task**: Test pause endpoint updates status to paused
- **Resume task**: Verify resume endpoint continues execution
- **Stop task**: Test stop endpoint cancels running task
- **Task history**: Validate endpoint returns task execution history
- **Status filtering**: Test query parameters for status-based filtering

#### 4.3 Chat API
**Objective**: Test conversation history retrieval

**Endpoints:**
- `GET /api/chat/sessions/` - List chat sessions
- `GET /api/chat/sessions/{id}/messages/` - Get messages for session
- `POST /api/chat/messages/` - Create message (internal use)

**Test Cases:**
- **List chat sessions**: Verify sessions returned for browser session
- **Get messages**: Test messages ordered by timestamp
- **Filter by type**: Validate filtering messages by message_type
- **Filter by task**: Test retrieving messages for specific task
- **Pagination**: Verify large message lists paginate correctly
- **Real-time updates**: Test messages appear immediately after creation
- **Message metadata**: Validate metadata JSONField serialization

#### 4.4 Screenshot API
**Objective**: Test screenshot storage and retrieval

**Endpoints:**
- `GET /api/screenshots/` - List screenshots
- `GET /api/screenshots/{id}/` - Retrieve screenshot
- `GET /api/screenshots/{id}/image/` - Serve screenshot file

**Test Cases:**
- **List screenshots**: Verify filtering by session, task
- **Retrieve screenshot**: Test getting screenshot metadata
- **Serve image**: Validate image file served with correct content-type
- **Screenshot upload**: Test screenshot creation from agent
- **Max screenshots**: Verify limit of MAX_SCREENSHOTS_PER_TASK enforced
- **File cleanup**: Test old screenshots are cleaned up appropriately
- **Missing files**: Verify 404 when image file doesn't exist

#### 4.5 Agent Control API
**Objective**: Test real-time agent control endpoints

**Endpoints:**
- `GET /api/agent/status/` - Get agent status
- `POST /api/agent/start/` - Start agent session
- `POST /api/agent/pause/` - Pause execution
- `POST /api/agent/resume/` - Resume execution
- `POST /api/agent/stop/` - Stop execution
- `GET /api/agent/browser/info/` - Get CDP connection info

**Test Cases:**
- **Get status**: Test returns current agent state (idle/running/paused)
- **Start session**: Verify starts browser and navigates to GCP
- **Pause execution**: Test pause updates state and task status
- **Resume execution**: Verify resume continues from paused state
- **Stop execution**: Test stop cleans up agent and task
- **Browser info**: Validate CDP port and WebSocket endpoint returned
- **Concurrent requests**: Test multiple simultaneous control requests
- **Invalid state transitions**: Verify can't resume when idle

#### 4.6 WebSocket Integration
**Objective**: Test real-time event streaming via WebSockets

**WebSocket Routes:**
- `ws://localhost:8000/ws/agent/` - Agent events stream

**Test Cases:**
- **Connection establishment**: Test WebSocket handshake succeeds
- **Authentication**: Verify connection requires valid session (if applicable)
- **Event streaming**: Test events streamed in real-time
- **Browser ready event**: Verify CDP info sent on browser start
- **Task events**: Test started/paused/resumed/completed events
- **Screenshot events**: Validate screenshot capture notifications
- **Login events**: Test login_required and login_complete events
- **Message format**: Verify consistent JSON message structure
- **Heartbeat**: Test heartbeat keeps connection alive
- **Reconnection**: Validate client can reconnect after disconnect
- **Multiple clients**: Test multiple WebSocket connections receive same events

#### 4.7 Health & Monitoring API
**Objective**: Test system health endpoints

**Endpoints:**
- `GET /api/health/` - Basic health check
- `GET /api/health/db/` - Database connectivity check
- `GET /api/health/browser/` - Browser availability check

**Test Cases:**
- **Basic health**: Test returns 200 with uptime
- **Database health**: Verify DB query succeeds, returns connection status
- **Browser health**: Test returns browser running state
- **Unhealthy states**: Verify 503 returned when components down
- **Response format**: Validate consistent health check JSON structure

#### 4.8 Error Handling & Validation
**Objective**: Test API error responses and input validation

**Test Cases:**
- **Invalid JSON**: Test malformed JSON returns 400
- **Missing fields**: Verify required fields return validation errors
- **Invalid UUIDs**: Test invalid UUID format returns 400
- **Not found**: Verify 404 for non-existent resources
- **Method not allowed**: Test 405 for unsupported HTTP methods
- **CORS headers**: Validate CORS headers present for cross-origin
- **Error middleware**: Test custom error handler formats errors consistently
- **Stack trace hiding**: Verify production doesn't leak stack traces

#### 4.9 End-to-End Workflows
**Objective**: Test complete user workflows across multiple APIs

**Workflows:**
1. **New session workflow**:
   - POST /api/sessions/ → create session
   - POST /api/agent/start/ → start browser
   - WebSocket → receive browser_ready event
   - User manually logs into GCP
   - PATCH /api/sessions/{id}/ → mark gcp_logged_in=True

2. **Task execution workflow**:
   - POST /api/tasks/ → create task with command
   - POST /api/tasks/{id}/execute/ → start execution
   - WebSocket → receive task_started event
   - WebSocket → receive agent step events
   - WebSocket → receive screenshot events
   - GET /api/tasks/{id}/ → verify status=completed
   - GET /api/chat/sessions/{id}/messages/ → view conversation

3. **Pause/resume workflow**:
   - POST /api/tasks/{id}/execute/ → start task
   - POST /api/agent/pause/ → pause mid-execution
   - GET /api/agent/status/ → verify status=paused
   - POST /api/agent/resume/ → continue execution
   - GET /api/agent/status/ → verify status=running

### Test Data Requirements
- HTTP client fixtures for API testing
- WebSocket client for real-time testing
- Mock browser and agent instances
- Sample task commands and expected responses
- Authentication tokens (if auth implemented)

### Success Metrics
- 100% API endpoint test coverage
- All endpoints return proper HTTP status codes
- Response times <200ms for 95th percentile
- WebSocket events delivered <100ms from trigger
- Zero 500 errors in test suite
- All validation errors return clear messages
- CORS allows Electron frontend requests

---

## Cross-Layer Integration Testing

### Purpose
Test interactions between layers to ensure system works as a cohesive whole.

### Integration Test Scenarios

#### Scenario 1: Complete Session Lifecycle
1. **API**: Create session via POST /api/sessions/
2. **Database**: Verify BrowserSession record created
3. **Agent**: Start browser session via agent_manager
4. **Browser**: Verify CDP connection established
5. **Inference**: Initialize LLM for agent
6. **API**: Retrieve session status via GET /api/sessions/{id}/
7. **WebSocket**: Verify browser_ready event emitted

#### Scenario 2: Task Execution with Persistence
1. **API**: Create task via POST /api/tasks/
2. **Database**: Verify Task record with status=pending
3. **Agent**: Execute task via agent_manager.execute_task()
4. **Inference**: LLM processes task and generates actions
5. **Browser**: Agent performs browser actions via CDP
6. **Database**: Screenshots saved to database
7. **Database**: ChatMessages logged for each step
8. **Database**: Task status updated to completed
9. **API**: Frontend retrieves results via GET /api/tasks/{id}/

#### Scenario 3: Error Recovery Across Layers
1. **Agent**: Task execution encounters browser error
2. **Browser**: WebSocket connection drops
3. **Agent**: Connection health check detects failure
4. **Browser**: Automatic reconnection triggered
5. **Database**: Error logged to task.error_message
6. **API**: WebSocket sends error event to frontend
7. **Agent**: Agent retries action after reconnection
8. **Database**: Task completes successfully with retry logged

---

## Testing Infrastructure

### Test Framework Recommendations

- **Unit Tests**: `pytest` with `pytest-django`
- **Async Tests**: `pytest-asyncio` for async agent methods
- **Database**: `pytest-django` fixtures for DB isolation
- **API Tests**: `rest_framework.test.APIClient`
- **WebSockets**: `channels.testing.WebsocketCommunicator`
- **Browser Mocking**: Custom fixtures simulating browser-use behavior
- **LLM Mocking**: Fixtures returning predetermined responses
- **Coverage**: `pytest-cov` targeting >90% coverage

### Test Environment Setup

```bash
# Install test dependencies
cd backend
pip install pytest pytest-django pytest-asyncio pytest-cov

# Run test suite
pytest tests/ -v --cov=apps --cov=core

# Run specific layer
pytest tests/test_inference.py -v
pytest tests/test_agents.py -v
pytest tests/test_models.py -v
pytest tests/test_api.py -v

# Run with coverage report
pytest tests/ --cov=apps --cov-report=html
```

### CI/CD Integration

- **Pre-commit hooks**: Run linting and quick tests before commit
- **Pull request checks**: Full test suite must pass
- **Coverage gates**: Require >90% coverage for new code
- **Performance tests**: Monitor response times and resource usage
- **Smoke tests**: Quick validation of critical paths after deployment

---

## Test Data Management

### Fixtures & Factories

Create reusable test data generators:

- **SessionFactory**: Generate BrowserSession instances with various states
- **TaskFactory**: Generate Task instances with different commands
- **ChatFactory**: Generate ChatSession and ChatMessage chains
- **MockLLMResponse**: Predetermined LLM responses for testing
- **MockBrowser**: Simulated browser with predictable behavior
- **MockCDPClient**: Simulated CDP responses

### Test Database

- Use in-memory SQLite for speed: `:memory:`
- Reset database between test classes for isolation
- Seed database with baseline data for integration tests
- Use transactions to rollback changes after each test

---

## Performance Testing

### Performance Benchmarks

- **Inference latency**: <3s for typical prompts (p95)
- **Browser startup**: <5s from request to CDP ready
- **Task execution**: Variable by complexity, log for monitoring
- **API response time**: <200ms (p95) for read endpoints
- **WebSocket latency**: <100ms from event trigger to client receipt
- **Database queries**: <50ms for typical queries (p95)

### Load Testing

- **Concurrent sessions**: Test single backend handles realistic load
- **Task queuing**: Validate task queue under high volume
- **WebSocket scaling**: Test multiple simultaneous WS connections
- **Database contention**: Verify SQLite performs adequately under load

---

## Security Testing Considerations

While not a dedicated layer, security should be tested throughout:

- **Credential handling**: Verify no credentials logged or exposed in errors
- **Path traversal**: Test file paths can't escape configured directories
- **SQL injection**: Verify ORM prevents injection (Django's default protection)
- **XSS in errors**: Ensure error messages don't execute scripts
- **CSRF protection**: Validate CSRF tokens required for state-changing requests
- **CDP exposure**: Test CDP port not accessible from unauthorized sources

---

## Documentation & Maintenance

### Test Documentation Requirements

- Each test file includes docstring explaining what's tested
- Complex test scenarios have inline comments
- Test data fixtures documented with expected structure
- Assertion failure messages clearly indicate what broke

### Test Maintenance

- Review and update tests when features change
- Remove obsolete tests for deprecated functionality
- Refactor tests to reduce duplication
- Keep test runtime under 5 minutes for fast feedback

---

## Success Criteria

### Layer 1 (Inference)
- ✅ 99%+ LLM initialization success with valid credentials
- ✅ <3s average response time for standard prompts
- ✅ Graceful error handling for all failure modes
- ✅ Zero credential leaks in logs

### Layer 2 (Browser & Agents)
- ✅ 100% browser startup/shutdown success
- ✅ Persistent sessions work across 10+ tasks
- ✅ Zero orphaned Chrome processes
- ✅ Agent state machine follows valid transitions 100% of time
- ✅ Automatic reconnection after idle periods

### Layer 3 (Database)
- ✅ 100% migration success rate
- ✅ Zero constraint violations
- ✅ All model methods have 100% code coverage
- ✅ Query count independent of data size (no N+1)

### Layer 4 (API)
- ✅ 100% endpoint test coverage
- ✅ <200ms response time (p95) for read endpoints
- ✅ WebSocket events delivered <100ms from trigger
- ✅ Zero 500 errors in test suite
- ✅ All validation errors return clear messages

### Integration
- ✅ End-to-end workflows complete successfully
- ✅ Cross-layer error recovery works correctly
- ✅ System remains responsive under load
- ✅ Overall test coverage >90%

---

## Appendix: Key Files Reference

### Layer 1 - Inference
- `backend/config/settings/base.py` - AGENT_MODEL, GOOGLE_CLOUD_* config
- `backend/apps/agents/services/agent_manager.py:217-230` - `_get_llm()` method

### Layer 2 - Browser & Agents
- `backend/apps/agents/services/agent_manager.py` - Agent lifecycle
- `backend/apps/agents/services/browser_controller.py` - Browser control
- `backend/apps/agents/services/event_emitter.py` - Event system
- `examples/gcp_manual_login_persistent_new17.py` - Reference implementation
- `browser_use/agent/service.py` - Agent core logic
- `browser_use/browser/session.py` - CDP session management

### Layer 3 - Database
- `backend/apps/sessions/models.py` - BrowserSession model
- `backend/apps/tasks/models.py` - Task model
- `backend/apps/chat/models.py` - ChatSession, ChatMessage models
- `backend/apps/*/serializers.py` - DRF serializers

### Layer 4 - API
- `backend/config/urls.py` - Main URL routing
- `backend/apps/*/urls.py` - App-specific routes
- `backend/apps/*/views.py` - API view logic
- `backend/apps/agents/consumers.py` - WebSocket consumers
- `backend/core/health_views.py` - Health endpoints

---

## Next Steps

1. **Prioritize test implementation** by layer, starting with Layer 3 (database) as it has fewest dependencies
2. **Set up test infrastructure** with pytest, fixtures, and CI integration
3. **Write unit tests first** for each layer to establish baseline coverage
4. **Add integration tests** to validate cross-layer interactions
5. **Implement monitoring** to track test metrics over time
6. **Document test failures** and create regression tests for bugs
7. **Regular test reviews** to keep tests maintainable and relevant

This testing plan provides comprehensive coverage of the Cloud Console Manager backend, ensuring reliability, maintainability, and confidence in the system's behavior under various conditions.
