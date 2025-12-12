# Cloud Console Manager - Django Backend

Backend server for the Cloud Console Automation System. Manages browser-use agent lifecycle, task execution, WebSocket communication, and data persistence.

## Setup

### Prerequisites

- Python 3.11 or higher
- Chrome/Chromium browser
- Google Cloud project with Vertex AI enabled
- Service account credentials JSON file

### Installation

1. Create virtual environment with uv:
```bash
uv venv --python 3.11
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
```

2. Install dependencies:
```bash
uv pip install -r requirements.txt
```

3. Configure environment:
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. Run migrations:
```bash
python manage.py migrate
```

5. Create superuser (optional, for admin panel):
```bash
python manage.py createsuperuser
```

## Running

### Development

Start the ASGI server with WebSocket support:

```bash
uvicorn config.asgi:application --reload --port 8000
```

Or use Django's development server:

```bash
python manage.py runserver
```

**Note:** For WebSocket support, uvicorn/daphne is required.

### Production

For production deployment with the Electron app:

```bash
uvicorn config.asgi:application --host 127.0.0.1 --port 8000
```

## API Endpoints

### Session Management
- `POST /api/sessions/start/` - Start browser session
- `GET /api/sessions/current/` - Get active session
- `POST /api/sessions/stop/` - Stop session
- `GET /api/sessions/login-status/` - Check GCP login status
- `POST /api/sessions/confirm-login/` - Confirm login complete

### Task Management
- `POST /api/tasks/` - Create new task
- `GET /api/tasks/` - List all tasks
- `GET /api/tasks/{id}/` - Get task details
- `GET /api/tasks/current/` - Get current task
- `POST /api/tasks/{id}/execute/` - Trigger execution for the Run step
- `POST /api/tasks/{id}/pause/` - Pause task
- `POST /api/tasks/{id}/resume/` - Resume task
- `POST /api/tasks/{id}/cancel/` - Cancel task

### Chat History
- `GET /api/chat/messages/` - Get chat messages
- `GET /api/chat/sessions/` - List chat sessions
- `GET /api/chat/sessions/{id}/` - Get chat session with messages

### Screenshots
- `GET /api/screenshots/` - List screenshots
- `GET /api/screenshots/{id}/` - Get screenshot metadata
- `GET /api/screenshots/{id}/image/` - Serve screenshot image

### Agent Control
- `GET /api/agent/status/` - Get agent status
- `POST /api/agent/pause/` - Pause agent
- `POST /api/agent/resume/` - Resume agent
- `GET /api/agent/browser-info/` - Get browser CDP info

### Health Checks
- `GET /api/health/` - Basic health check
- `GET /api/health/browser/` - Browser health
- `GET /api/health/agent/` - Agent health

## WebSocket

Connect to: `ws://localhost:8000/ws/agent/`

### Client → Server Messages

```javascript
// Submit task
{
  "type": "task.submit",
  "payload": {
    "command": "Create a new VM instance"
  }
}

// Pause agent
{
  "type": "agent.pause",
  "payload": {}
}

// Resume agent
{
  "type": "agent.resume",
  "payload": {}
}

// User click
{
  "type": "user.click",
  "payload": {
    "x": 100,
    "y": 200
  }
}

// Confirm login
{
  "type": "session.confirm_login",
  "payload": {}
}
```

### Server → Client Events

- `agent.thinking` - Agent reasoning
- `agent.action` - Agent performing action
- `agent.action_result` - Action result
- `agent.navigation` - Browser navigation
- `agent.error` - Error occurred
- `agent.status_change` - Status changed
- `task.started` - Task started
- `task.completed` - Task completed
- `task.paused` - Task paused
- `task.resumed` - Task resumed
- `screenshot.captured` - Screenshot captured
- `browser.ready` - Browser ready
- `session.login_required` - Login needed
- `session.login_complete` - Login complete

## Directory Structure

```
backend/
├── config/              # Django configuration
│   ├── settings/       # Environment-specific settings
│   ├── urls.py         # URL routing
│   ├── asgi.py         # ASGI config
│   └── wsgi.py         # WSGI config
├── apps/               # Django apps
│   ├── agents/         # Agent management
│   ├── tasks/          # Task management
│   ├── chat/           # Chat history
│   ├── sessions/       # Session management
│   └── screenshots/    # Screenshot management
├── core/               # Shared utilities
├── storage/            # File storage
│   ├── screenshots/
│   ├── cookies/
│   └── profiles/
└── tests/              # Test suite
```

## Testing

Run tests (see `../Testing/README.md` for suite breakdown):
```bash
# Fast unit suite
uv run pytest -c pytest.ini tests -m unit

# Full regression
uv run pytest -c pytest.ini tests
```

## Admin Panel

Access at: `http://localhost:8000/admin/`

Login with superuser credentials to manage:
- Browser sessions
- Tasks
- Chat sessions and messages
- Screenshots

## Troubleshooting

### WebSocket not connecting
- Ensure using uvicorn/daphne instead of runserver
- Check CORS settings in settings.py
- Verify channel layers configuration

### Browser not starting
- Check Chrome/Chromium is installed
- Verify CDP port is not in use
- Check browser profile directory permissions

### Agent execution fails
- Verify Google Cloud credentials
- Check Vertex AI API is enabled
- Ensure AGENT_MODEL is valid

### Database locked errors
- SQLite has limited concurrency
- For production, consider PostgreSQL
- Check file permissions on db.sqlite3

## Environment Variables

See `.env.example` for all configuration options.

Key variables:
- `DJANGO_SECRET_KEY` - Django secret (change in production!)
- `GOOGLE_CLOUD_PROJECT` - GCP project ID
- `GOOGLE_APPLICATION_CREDENTIALS` - Path to service account JSON
- `AGENT_MODEL` - Vertex AI model name
- `BROWSER_CDP_PORT` - Chrome DevTools port

## Architecture

The backend follows a service-oriented architecture:

1. **REST API Layer** - Django REST Framework views
2. **WebSocket Layer** - Django Channels consumers
3. **Service Layer** - Business logic (agent manager, browser controller, etc.)
4. **Data Layer** - Django ORM models

Key services:
- `AgentManager` - Controls agent lifecycle
- `BrowserController` - Manages browser instance
- `EventEmitter` - Emits WebSocket events
- `TaskExecutor` - Executes tasks sequentially
- `CookieManager` - Handles cookie persistence
- `ScreenshotHandler` - Captures and stores screenshots

## License

See LICENSE file in repository root.
