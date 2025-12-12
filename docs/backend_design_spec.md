# Backend Design Specification

## Cloud Console Automation System - Django Backend

**Version:** 1.0  
**Last Updated:** November 2025  
**Tech Stack:** Django 5.x, SQLite, Django Channels (WebSocket), Celery (optional for background tasks)

---

## 1. Overview

### 1.1 Purpose

The Django backend serves as the orchestration layer between the Electron frontend and the browser-use agent system. It manages:

- Agent lifecycle (start, pause, resume, stop)
- Task execution and queuing
- Real-time communication with frontend via WebSocket
- Session and cookie persistence for GCP authentication
- Chat history and task logs storage
- Screenshot management and retrieval

### 1.2 High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         ELECTRON FRONTEND                           │
│                    (Next.js + Embedded Browser)                     │
└──────────────────────────────┬──────────────────────────────────────┘
                               │
                    HTTP REST API + WebSocket
                               │
┌──────────────────────────────▼──────────────────────────────────────┐
│                         DJANGO BACKEND                              │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌────────────┐ │
│  │   REST API  │  │  WebSocket  │  │   Agent     │  │  Database  │ │
│  │  Endpoints  │  │   Handler   │  │  Manager    │  │  (SQLite)  │ │
│  └─────────────┘  └─────────────┘  └─────────────┘  └────────────┘ │
│                                           │                         │
│                              ┌────────────▼────────────┐            │
│                              │    Browser-Use Agent    │            │
│                              │   (Chromium + Gemini)   │            │
│                              └─────────────────────────┘            │
└─────────────────────────────────────────────────────────────────────┘
```

### 1.3 Key Responsibilities

| Component | Responsibility |
|-----------|----------------|
| REST API | CRUD operations for tasks, sessions, history |
| WebSocket Handler | Real-time agent updates, thinking process, action notifications |
| Agent Manager | Controls browser-use agent lifecycle, executes tasks |
| Database | Persists chat history, tasks, sessions, screenshots metadata |
| Cookie Manager | Saves/loads GCP authentication cookies for auto-login |

---

## 2. Directory Structure

```
backend/
├── manage.py                          # Django management script
├── requirements.txt                   # Python dependencies
├── .env.example                       # Environment variables template
│
├── config/                            # Django project configuration
│   ├── __init__.py
│   ├── settings/
│   │   ├── __init__.py
│   │   ├── base.py                    # Base settings (shared across environments)
│   │   ├── development.py             # Development-specific settings
│   │   └── production.py              # Production-specific settings
│   ├── urls.py                        # Root URL configuration
│   ├── asgi.py                        # ASGI config for WebSocket support
│   └── wsgi.py                        # WSGI config for HTTP
│
├── apps/
│   ├── __init__.py
│   │
│   ├── agents/                        # Agent management app
│   │   ├── __init__.py
│   │   ├── admin.py                   # Django admin registration
│   │   ├── apps.py                    # App configuration
│   │   ├── models.py                  # Agent session models
│   │   ├── views.py                   # REST API views for agent control
│   │   ├── serializers.py             # DRF serializers
│   │   ├── urls.py                    # Agent-specific URLs
│   │   ├── consumers.py               # WebSocket consumers for real-time updates
│   │   ├── routing.py                 # WebSocket routing
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── agent_manager.py       # Core agent lifecycle management
│   │       ├── browser_controller.py  # Browser-use integration layer
│   │       └── event_emitter.py       # Emits events to WebSocket
│   │
│   ├── tasks/                         # Task management app
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py                  # Task, TaskHistory models
│   │   ├── views.py                   # Task CRUD endpoints
│   │   ├── serializers.py
│   │   ├── urls.py
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── task_executor.py       # Sequential task execution logic
│   │       └── task_queue.py          # Task queuing (FIFO)
│   │
│   ├── chat/                          # Chat history app
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py                  # ChatMessage, ChatSession models
│   │   ├── views.py                   # Chat history retrieval
│   │   ├── serializers.py
│   │   ├── urls.py
│   │   └── services/
│   │       ├── __init__.py
│   │       └── chat_logger.py         # Logs agent messages to database
│   │
│   ├── sessions/                      # Browser session & cookie management
│   │   ├── __init__.py
│   │   ├── admin.py
│   │   ├── apps.py
│   │   ├── models.py                  # BrowserSession, CookieStore models
│   │   ├── views.py                   # Session management endpoints
│   │   ├── serializers.py
│   │   ├── urls.py
│   │   └── services/
│   │       ├── __init__.py
│   │       ├── cookie_manager.py      # Save/load cookies for auto-login
│   │       └── profile_manager.py     # Browser profile persistence
│   │
│   └── screenshots/                   # Screenshot management app
│       ├── __init__.py
│       ├── admin.py
│       ├── apps.py
│       ├── models.py                  # Screenshot metadata models
│       ├── views.py                   # Screenshot retrieval endpoints
│       ├── serializers.py
│       ├── urls.py
│       └── services/
│           ├── __init__.py
│           └── screenshot_handler.py  # Screenshot capture and storage
│
├── core/                              # Shared utilities
│   ├── __init__.py
│   ├── exceptions.py                  # Custom exception classes
│   ├── middleware.py                  # Custom middleware (CORS, logging)
│   ├── permissions.py                 # Custom permission classes
│   └── utils.py                       # Shared utility functions
│
├── storage/                           # File storage directory
│   ├── screenshots/                   # Screenshot image files
│   ├── cookies/                       # Encrypted cookie storage
│   └── profiles/                      # Browser profile data
│
└── tests/                             # Test suite
    ├── __init__.py
    ├── conftest.py                    # Pytest fixtures
    ├── test_agents/
    ├── test_tasks/
    ├── test_chat/
    └── test_sessions/
```

---

## 3. Database Models

### 3.1 Entity Relationship Diagram

```
┌─────────────────┐       ┌─────────────────┐       ┌─────────────────┐
│  BrowserSession │       │      Task       │       │   ChatSession   │
├─────────────────┤       ├─────────────────┤       ├─────────────────┤
│ id (PK)         │       │ id (PK)         │       │ id (PK)         │
│ created_at      │◄──────│ session_id (FK) │       │ session_id (FK) │
│ updated_at      │       │ command         │       │ created_at      │
│ is_active       │       │ status          │       │ updated_at      │
│ gcp_logged_in   │       │ created_at      │       └────────┬────────┘
│ cookies_path    │       │ completed_at    │                │
│ profile_path    │       │ error_message   │                │
└─────────────────┘       └────────┬────────┘       ┌────────▼────────┐
                                   │                │   ChatMessage   │
                          ┌────────▼────────┐       ├─────────────────┤
                          │   Screenshot    │       │ id (PK)         │
                          ├─────────────────┤       │ session_id (FK) │
                          │ id (PK)         │       │ task_id (FK)    │
                          │ task_id (FK)    │       │ message_type    │
                          │ step_number     │       │ content         │
                          │ file_path       │       │ metadata (JSON) │
                          │ action_desc     │       │ timestamp       │
                          │ timestamp       │       └─────────────────┘
                          └─────────────────┘
```

### 3.2 Model Descriptions

#### `BrowserSession` (apps/sessions/models.py)

Represents a browser automation session. Only one active session at a time.

| Field | Type | Description |
|-------|------|-------------|
| `id` | UUID | Primary key |
| `created_at` | DateTime | Session creation timestamp |
| `updated_at` | DateTime | Last activity timestamp |
| `is_active` | Boolean | Whether session is currently active |
| `gcp_logged_in` | Boolean | Whether user has completed GCP login |
| `cookies_path` | CharField | Path to stored cookies file |
| `profile_path` | CharField | Path to browser profile directory |
| `last_url` | URLField | Last visited URL in the session |

#### `Task` (apps/tasks/models.py)

Represents a single automation task/command.

| Field | Type | Description |
|-------|------|-------------|
| `id` | UUID | Primary key |
| `session_id` | ForeignKey | Link to BrowserSession |
| `command` | TextField | Natural language command from user |
| `status` | CharField | pending/running/paused/completed/failed |
| `created_at` | DateTime | Task creation timestamp |
| `started_at` | DateTime | When execution began |
| `completed_at` | DateTime | When execution finished |
| `error_message` | TextField | Error details if failed |
| `result_summary` | TextField | Brief summary of task result |

#### `ChatSession` (apps/chat/models.py)

Groups chat messages for a session.

| Field | Type | Description |
|-------|------|-------------|
| `id` | UUID | Primary key |
| `session_id` | ForeignKey | Link to BrowserSession |
| `created_at` | DateTime | Chat session start |
| `updated_at` | DateTime | Last message timestamp |

#### `ChatMessage` (apps/chat/models.py)

Individual messages in the chat history.

| Field | Type | Description |
|-------|------|-------------|
| `id` | UUID | Primary key |
| `chat_session_id` | ForeignKey | Link to ChatSession |
| `task_id` | ForeignKey | Optional link to specific task |
| `message_type` | CharField | user_command/agent_thinking/agent_action/agent_response/system/error |
| `content` | TextField | Message content |
| `metadata` | JSONField | Additional data (action details, URLs, etc.) |
| `timestamp` | DateTime | Message timestamp |

#### `Screenshot` (apps/screenshots/models.py)

Screenshot metadata and file references.

| Field | Type | Description |
|-------|------|-------------|
| `id` | UUID | Primary key |
| `task_id` | ForeignKey | Link to Task |
| `step_number` | Integer | Action step number |
| `file_path` | CharField | Path to screenshot file |
| `action_description` | CharField | What action triggered this screenshot |
| `url_at_capture` | URLField | Browser URL when captured |
| `timestamp` | DateTime | Capture timestamp |

---

## 4. API Endpoints

### 4.1 REST API Routes

#### Session Management (`/api/sessions/`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/sessions/start/` | Start a new browser session |
| `GET` | `/api/sessions/current/` | Get current active session info |
| `POST` | `/api/sessions/stop/` | Stop and cleanup current session |
| `GET` | `/api/sessions/login-status/` | Check if GCP login is complete |
| `POST` | `/api/sessions/confirm-login/` | User confirms manual login is done |

#### Task Management (`/api/tasks/`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/tasks/` | Submit a new task (command) |
| `GET` | `/api/tasks/` | List all tasks (with pagination) |
| `GET` | `/api/tasks/{id}/` | Get specific task details |
| `GET` | `/api/tasks/current/` | Get currently running task |
| `POST` | `/api/tasks/{id}/pause/` | Pause task execution |
| `POST` | `/api/tasks/{id}/resume/` | Resume paused task |
| `POST` | `/api/tasks/{id}/cancel/` | Cancel/abort task |

#### Chat History (`/api/chat/`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/chat/messages/` | Get all chat messages (paginated) |
| `GET` | `/api/chat/messages/?task_id={id}` | Get messages for specific task |
| `GET` | `/api/chat/sessions/` | List chat sessions |
| `GET` | `/api/chat/sessions/{id}/` | Get specific chat session with messages |

#### Screenshots (`/api/screenshots/`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/screenshots/` | List all screenshots (paginated) |
| `GET` | `/api/screenshots/?task_id={id}` | Get screenshots for specific task |
| `GET` | `/api/screenshots/{id}/` | Get specific screenshot metadata |
| `GET` | `/api/screenshots/{id}/image/` | Serve the actual screenshot image |

#### Agent Control (`/api/agent/`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/agent/status/` | Get current agent status |
| `POST` | `/api/agent/pause/` | Pause all agent actions |
| `POST` | `/api/agent/resume/` | Resume agent actions |
| `GET` | `/api/agent/browser-info/` | Get browser CDP info for frontend embedding |

### 4.2 WebSocket Channels

#### Connection Endpoint

```
ws://localhost:8000/ws/agent/
```

#### Message Types (Server → Client)

| Event Type | Description | Payload |
|------------|-------------|---------|
| `agent.thinking` | Agent's reasoning process | `{thought: string, timestamp: string}` |
| `agent.action` | Agent performing an action | `{action: string, target: string, details: object}` |
| `agent.action_result` | Result of an action | `{success: boolean, result: string}` |
| `agent.navigation` | Browser navigation event | `{url: string, title: string}` |
| `agent.error` | Error occurred | `{error: string, recoverable: boolean}` |
| `agent.status_change` | Agent status changed | `{status: string, task_id: string}` |
| `task.started` | Task execution began | `{task_id: string, command: string}` |
| `task.completed` | Task finished | `{task_id: string, success: boolean, summary: string}` |
| `task.paused` | Task was paused | `{task_id: string}` |
| `task.resumed` | Task was resumed | `{task_id: string}` |
| `screenshot.captured` | New screenshot available | `{screenshot_id: string, url: string}` |
| `browser.ready` | Browser is ready for embedding | `{cdp_port: number, ws_endpoint: string}` |
| `session.login_required` | User needs to login | `{message: string}` |
| `session.login_complete` | Login detected/confirmed | `{}` |

#### Message Types (Client → Server)

| Event Type | Description | Payload |
|------------|-------------|---------|
| `task.submit` | Submit new task | `{command: string}` |
| `agent.pause` | Request pause | `{}` |
| `agent.resume` | Request resume | `{}` |
| `user.click` | User clicked on browser | `{x: number, y: number}` |
| `session.confirm_login` | User confirms login complete | `{}` |

---

## 5. Service Layer Details

### 5.1 Agent Manager (`apps/agents/services/agent_manager.py`)

The central service that controls the browser-use agent lifecycle.

**Responsibilities:**
- Initialize and manage the browser-use Agent instance
- Handle the shared Browser instance with `keep_alive=True`
- Coordinate between task execution and WebSocket events
- Implement pause/resume functionality using asyncio events
- Manage agent state machine (idle → running → paused → running → idle)

**Key Methods:**

| Method | Description |
|--------|-------------|
| `initialize_browser()` | Creates Browser instance with CDP exposed, sets up for frontend embedding |
| `start_session()` | Starts browser, navigates to GCP console |
| `execute_task(command)` | Creates Agent with task, runs with event hooks |
| `pause_execution()` | Sets pause flag, agent stops at next safe point |
| `resume_execution()` | Clears pause flag, agent continues |
| `stop_session()` | Gracefully stops agent and browser |
| `get_browser_cdp_info()` | Returns CDP connection info for frontend |

**State Machine:**

```
                    ┌─────────────────┐
                    │                 │
         ┌──────────►    IDLE         │
         │          │                 │
         │          └────────┬────────┘
         │                   │ execute_task()
         │                   ▼
         │          ┌─────────────────┐
         │          │                 │
         │     ┌────►   RUNNING       ◄────┐
         │     │    │                 │    │
         │     │    └────────┬────────┘    │
         │     │             │             │
         │     │ resume()    │ pause()     │ resume()
         │     │             ▼             │
         │     │    ┌─────────────────┐    │
         │     │    │                 │    │
         │     └────┤    PAUSED       ├────┘
         │          │                 │
         │          └─────────────────┘
         │
         │ task_complete() / stop()
         │
    ┌────┴────────────┐
    │                 │
    │   COMPLETED     │
    │                 │
    └─────────────────┘
```

### 5.2 Browser Controller (`apps/agents/services/browser_controller.py`)

Wraps browser-use Browser class with additional functionality.

**Responsibilities:**
- Configure browser for CDP exposure (remote debugging port)
- Manage browser profile and cookie persistence
- Handle user click events from frontend
- Provide browser state information

**Key Methods:**

| Method | Description |
|--------|-------------|
| `create_browser(profile_path, cookies_path)` | Creates Browser with persistence config |
| `get_cdp_endpoint()` | Returns WebSocket endpoint for frontend connection |
| `get_debug_port()` | Returns Chrome DevTools port number |
| `inject_user_click(x, y)` | Forwards user click to browser page |
| `save_cookies()` | Exports current cookies to file |
| `load_cookies()` | Loads saved cookies into browser |
| `check_gcp_login_status()` | Detects if user is logged into GCP |

### 5.3 Event Emitter (`apps/agents/services/event_emitter.py`)

Bridges agent events to WebSocket consumers.

**Responsibilities:**
- Hook into browser-use agent callbacks
- Transform agent events into WebSocket messages
- Buffer events during high-frequency operations
- Log events to ChatMessage model

**Key Methods:**

| Method | Description |
|--------|-------------|
| `emit_thinking(thought)` | Sends agent thinking to WebSocket |
| `emit_action(action, details)` | Sends action notification |
| `emit_navigation(url)` | Sends navigation event |
| `emit_error(error)` | Sends error notification |
| `emit_status_change(status)` | Sends agent status update |

### 5.4 Task Executor (`apps/tasks/services/task_executor.py`)

Handles sequential task execution.

**Responsibilities:**
- Accept task from queue
- Create browser-use Agent with task
- Monitor execution and handle results
- Update task status in database

**Key Methods:**

| Method | Description |
|--------|-------------|
| `execute(task)` | Main execution method |
| `setup_agent_hooks(agent)` | Attaches event callbacks to agent |
| `handle_completion(result)` | Processes successful completion |
| `handle_failure(error)` | Processes task failure |

### 5.5 Cookie Manager (`apps/sessions/services/cookie_manager.py`)

Handles cookie persistence for auto-login.

**Responsibilities:**
- Export browser cookies to encrypted storage
- Import saved cookies into new browser sessions
- Detect cookie expiration
- Manage multiple cookie profiles (future)

**Key Methods:**

| Method | Description |
|--------|-------------|
| `save_cookies(browser, session_id)` | Exports and encrypts cookies |
| `load_cookies(browser, session_id)` | Decrypts and imports cookies |
| `check_validity()` | Checks if saved cookies are still valid |
| `clear_cookies(session_id)` | Removes stored cookies |

### 5.6 Screenshot Handler (`apps/screenshots/services/screenshot_handler.py`)

Manages screenshot capture and storage.

**Responsibilities:**
- Capture screenshots at action triggers
- Store screenshots with metadata
- Serve screenshots to frontend
- Clean up old screenshots (optional)

**Key Methods:**

| Method | Description |
|--------|-------------|
| `capture(task_id, step, action_desc)` | Captures and stores screenshot |
| `get_screenshot_path(screenshot_id)` | Returns file path for screenshot |
| `get_task_screenshots(task_id)` | Returns all screenshots for a task |

---

## 6. WebSocket Consumer Details

### 6.1 AgentConsumer (`apps/agents/consumers.py`)

Django Channels WebSocket consumer for real-time communication.

**Responsibilities:**
- Handle WebSocket connections from frontend
- Receive control commands (pause, resume, submit task)
- Broadcast agent events to connected clients
- Handle user click forwarding

**Connection Flow:**

```
1. Frontend connects to ws://localhost:8000/ws/agent/
2. Consumer authenticates connection (if needed)
3. Consumer joins 'agent_updates' channel group
4. Consumer starts receiving events from Event Emitter
5. Frontend receives real-time updates
```

**Message Handling:**

```
Incoming Message → Parse JSON → Route by 'type' field → Execute handler → Send response
```

---

## 7. Configuration

### 7.1 Environment Variables

```bash
# Django Settings
DJANGO_SECRET_KEY=your-secret-key
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DATABASE_URL=sqlite:///db.sqlite3

# Google Cloud / Vertex AI
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1
GOOGLE_APPLICATION_CREDENTIALS=/path/to/credentials.json

# Browser Configuration
BROWSER_CDP_PORT=9222
BROWSER_PROFILE_DIR=./storage/profiles
BROWSER_COOKIES_DIR=./storage/cookies

# Agent Configuration
AGENT_MODEL=gemini-2.5-flash
AGENT_MAX_FAILURES=5
AGENT_MAX_RETRIES=6

# Storage
SCREENSHOTS_DIR=./storage/screenshots
MAX_SCREENSHOTS_PER_TASK=100

# WebSocket
WEBSOCKET_HEARTBEAT_INTERVAL=30
```

### 7.2 Django Settings Highlights

**Base Settings (`config/settings/base.py`):**

- Installed apps include: `channels`, `rest_framework`, `corsheaders`
- ASGI application configured for WebSocket support
- Database: SQLite with WAL mode for concurrent access
- Media files served from storage directory
- REST framework with JSON renderers

**Channel Layers:**

```
In-memory channel layer for development
Redis channel layer recommended for production
```

---

## 8. Error Handling

### 8.1 Exception Hierarchy

```
BaseAppException
├── AgentException
│   ├── AgentNotRunningError
│   ├── AgentAlreadyRunningError
│   ├── AgentPausedError
│   └── AgentTimeoutError
├── BrowserException
│   ├── BrowserConnectionError
│   ├── BrowserNotStartedError
│   └── BrowserCDPError
├── TaskException
│   ├── TaskNotFoundError
│   ├── TaskAlreadyCompletedError
│   └── TaskExecutionError
└── SessionException
    ├── SessionNotFoundError
    ├── NoActiveSessionError
    └── CookieLoadError
```

### 8.2 Error Response Format

```json
{
  "error": {
    "code": "AGENT_NOT_RUNNING",
    "message": "No agent is currently running",
    "details": {},
    "timestamp": "2025-11-25T10:30:00Z"
  }
}
```

---

## 9. Security Considerations

### 9.1 Data Protection

- Cookie storage: Encrypted at rest using Fernet (symmetric encryption)
- GCP credentials: Never stored, only referenced by path
- SQLite database: File permissions restricted
- Screenshots: Stored locally, not exposed publicly

### 9.2 WebSocket Security

- Origin validation for WebSocket connections
- Rate limiting on task submissions
- Input sanitization for commands

### 9.3 Browser Isolation

- Browser runs in separate process
- CDP access restricted to localhost
- No arbitrary code execution in browser context

---

## 10. Testing Strategy

### 10.1 Test Categories

| Category | Description | Location |
|----------|-------------|----------|
| Unit Tests | Individual service/model tests | `tests/test_*/test_unit_*.py` |
| Integration Tests | API endpoint tests | `tests/test_*/test_integration_*.py` |
| WebSocket Tests | Consumer tests | `tests/test_agents/test_consumers.py` |
| Agent Tests | Mock browser-use tests | `tests/test_agents/test_agent_manager.py` |

### 10.2 Test Fixtures

- Mock browser-use Browser and Agent classes
- Sample database records
- Test cookie files
- Mock WebSocket connections

---

## 11. Deployment Considerations

### 11.1 Development

```bash
# Start Django development server with ASGI
uvicorn config.asgi:application --reload --port 8000
```

### 11.2 Production (Desktop App)

- Backend runs locally alongside Electron app
- Start backend as subprocess from Electron main process
- Use production settings with DEBUG=False
- SQLite sufficient for single-user desktop app

### 11.3 Health Checks

| Endpoint | Purpose |
|----------|---------|
| `/api/health/` | Basic health check |
| `/api/health/browser/` | Browser connection status |
| `/api/health/agent/` | Agent status |

---

## 12. Future Enhancements (Out of Scope for V1)

- Multi-user support with authentication
- Redis for channel layers in multi-instance setup
- Task templates/presets
- Video recording of sessions
- Cloud browser support (Browser-Use Cloud)
- API rate limiting and quotas

---

## 13. Dependencies

### 13.1 Python Packages

```
django>=5.0
djangorestframework>=3.14
django-channels>=4.0
channels-redis>=4.1  # optional, for production
python-dotenv>=1.0
browser-use>=latest
google-cloud-aiplatform>=1.0
cryptography>=41.0  # for cookie encryption
Pillow>=10.0
mss>=9.0
uvicorn>=0.24
websockets>=12.0
```

### 13.2 System Requirements

- Python 3.11+
- Chromium/Chrome browser installed
- Display server (X11/Wayland) for headed browser mode

---

*End of Backend Design Specification*

