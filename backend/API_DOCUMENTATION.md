# Cloud Console Manager - API Documentation

Complete API documentation for the Cloud Console Manager backend system.

**Base URL**: `http://localhost:8000`
**WebSocket URL**: `ws://localhost:8000/ws/agent/`

---

## Table of Contents

1. [Authentication](#authentication)
2. [REST API Endpoints](#rest-api-endpoints)
   - [Session Management](#session-management)
   - [Task Management](#task-management)
   - [Chat History](#chat-history)
   - [Screenshots](#screenshots)
   - [Agent Control](#agent-control)
   - [Health Checks](#health-checks)
3. [WebSocket API](#websocket-api)
4. [Data Models](#data-models)
5. [Error Handling](#error-handling)
6. [Configuration](#configuration)

---

## Authentication

Currently, the API does not require authentication. For production deployments, implement proper authentication mechanisms.

---

## REST API Endpoints

### Session Management

Browser session lifecycle management endpoints.

#### Start Session

**Endpoint**: `POST /api/sessions/start/`

Start a new browser session. Deactivates any existing active session.

**Request Body**: None

**Response**:
```json
{
  "message": "Session started successfully",
  "session": {
    "id": "uuid",
    "profile_path": "/path/to/profile",
    "cookies_path": "/path/to/cookies",
    "gcp_logged_in": false,
    "is_active": true,
    "created_at": "2025-11-25T10:00:00.000Z",
    "updated_at": "2025-11-25T10:00:00.000Z"
  }
}
```

**Status Codes**:
- `201 Created` - Session started successfully
- `500 Internal Server Error` - Failed to start session

---

#### Get Current Session

**Endpoint**: `GET /api/sessions/current/`

Retrieve the current active session information.

**Response**:
```json
{
  "has_active_session": true,
  "session": {
    "id": "uuid",
    "profile_path": "/path/to/profile",
    "cookies_path": "/path/to/cookies",
    "gcp_logged_in": false,
    "is_active": true,
    "created_at": "2025-11-25T10:00:00.000Z",
    "updated_at": "2025-11-25T10:00:00.000Z"
  }
}
```

**Status Codes**:
- `200 OK` - Success

---

#### Stop Session

**Endpoint**: `POST /api/sessions/stop/`

Stop and cleanup the current browser session.

**Request Body**: None

**Response**:
```json
{
  "message": "Session stopped successfully"
}
```

**Status Codes**:
- `200 OK` - Session stopped successfully
- `409 Conflict` - No active session
- `500 Internal Server Error` - Failed to stop session

---

#### Get Login Status

**Endpoint**: `GET /api/sessions/login-status/`

Check if GCP login is complete for the current session.

**Response**:
```json
{
  "is_logged_in": true,
  "session_id": "uuid"
}
```

**Status Codes**:
- `200 OK` - Success

---

#### Confirm Login

**Endpoint**: `POST /api/sessions/confirm-login/`

User confirms that manual GCP login is complete. Saves cookies for future sessions.

**Request Body**: None

**Response**:
```json
{
  "message": "Login confirmed",
  "session_id": "uuid"
}
```

**Status Codes**:
- `200 OK` - Login confirmed successfully
- `409 Conflict` - No active session
- `500 Internal Server Error` - Failed to confirm login

---

### Task Management

Endpoints for managing automation tasks.

#### Submit Task

**Endpoint**: `POST /api/tasks/`

Submit a new automation task (command) for execution.

**Request Body**:
```json
{
  "command": "Create a new VM instance with 4 vCPUs"
}
```

**Response**:
```json
{
  "message": "Task created successfully",
  "task": {
    "id": "uuid",
    "session": "session-uuid",
    "command": "Create a new VM instance with 4 vCPUs",
    "status": "pending",
    "created_at": "2025-11-25T10:00:00.000Z",
    "started_at": null,
    "completed_at": null,
    "error_message": null,
    "result_summary": null
  }
}
```

**Status Codes**:
- `201 Created` - Task created successfully
- `409 Conflict` - No active session
- `500 Internal Server Error` - Failed to create task

#### Execute Task

**Endpoint**: `POST /api/tasks/{id}/execute/`

Trigger execution of a pending task. Tasks remain in the `pending` state after submission until they are explicitly executed via this endpoint.

**Response**:
```json
{
  "message": "Task execution scheduled",
  "task": {
    "id": "uuid",
    "status": "pending",
    "command": "Create a new VM instance with 4 vCPUs",
    "session": "session-uuid"
  }
}
```

**Status Codes**:
- `200 OK` - Execution scheduled
- `409 Conflict` - Task is not pending or session inactive
- `404 Not Found` - Task not found

---

#### List Tasks

**Endpoint**: `GET /api/tasks/`

Get a paginated list of all tasks.

**Query Parameters**:
- `page` (optional): Page number (default: 1)
- `page_size` (optional): Items per page (default: 50)

**Response**:
```json
{
  "count": 100,
  "next": "http://localhost:8000/api/tasks/?page=2",
  "previous": null,
  "results": [
    {
      "id": "uuid",
      "command": "Create a new VM instance",
      "status": "completed",
      "created_at": "2025-11-25T10:00:00.000Z",
      "started_at": "2025-11-25T10:00:05.000Z",
      "completed_at": "2025-11-25T10:02:30.000Z"
    }
  ]
}
```

**Status Codes**:
- `200 OK` - Success

---

#### Get Task

**Endpoint**: `GET /api/tasks/{task_id}/`

Get details for a specific task.

**Response**:
```json
{
  "id": "uuid",
  "session": "session-uuid",
  "command": "Create a new VM instance",
  "status": "completed",
  "created_at": "2025-11-25T10:00:00.000Z",
  "started_at": "2025-11-25T10:00:05.000Z",
  "completed_at": "2025-11-25T10:02:30.000Z",
  "error_message": null,
  "result_summary": "VM instance created successfully"
}
```

**Status Codes**:
- `200 OK` - Success
- `404 Not Found` - Task not found

---

#### Get Current Task

**Endpoint**: `GET /api/tasks/current/`

Get the currently running task.

**Response**:
```json
{
  "has_current_task": true,
  "task": {
    "id": "uuid",
    "session": "session-uuid",
    "command": "List all VM instances",
    "status": "running",
    "created_at": "2025-11-25T10:00:00.000Z",
    "started_at": "2025-11-25T10:00:05.000Z",
    "completed_at": null,
    "error_message": null,
    "result_summary": null
  }
}
```

**Status Codes**:
- `200 OK` - Success

---

#### Get Task Screenshots

**Endpoint**: `GET /api/tasks/{task_id}/screenshots/`

Get all screenshots captured during a specific task's execution.

**Response**:
```json
{
  "task_id": "uuid",
  "screenshots": [
    {
      "id": "uuid",
      "task": "task-uuid",
      "file_path": "/path/to/screenshot.png",
      "created_at": "2025-11-25T10:00:10.000Z",
      "metadata": {
        "width": 1920,
        "height": 1080,
        "action": "click"
      }
    }
  ]
}
```

**Status Codes**:
- `200 OK` - Success
- `404 Not Found` - Task not found
- `500 Internal Server Error` - Failed to retrieve screenshots

---

#### Pause Task

**Endpoint**: `POST /api/tasks/{task_id}/pause/`

Pause execution of a running task.

**Request Body**: None

**Response**:
```json
{
  "message": "Task paused successfully"
}
```

**Status Codes**:
- `200 OK` - Task paused successfully
- `404 Not Found` - Task not found
- `409 Conflict` - Task is not currently running
- `500 Internal Server Error` - Failed to pause task

---

#### Resume Task

**Endpoint**: `POST /api/tasks/{task_id}/resume/`

Resume execution of a paused task.

**Request Body**: None

**Response**:
```json
{
  "message": "Task resumed successfully"
}
```

**Status Codes**:
- `200 OK` - Task resumed successfully
- `404 Not Found` - Task not found
- `409 Conflict` - Task is not currently paused
- `500 Internal Server Error` - Failed to resume task

---

#### Cancel Task

**Endpoint**: `POST /api/tasks/{task_id}/cancel/`

Cancel/abort a running or paused task.

**Request Body**: None

**Response**:
```json
{
  "message": "Task cancelled successfully"
}
```

**Status Codes**:
- `200 OK` - Task cancelled successfully
- `404 Not Found` - Task not found
- `409 Conflict` - Task already completed or failed
- `500 Internal Server Error` - Failed to cancel task

---

### Chat History

Endpoints for accessing chat and conversation history.

#### List Messages

**Endpoint**: `GET /api/chat/messages/`

Get all chat messages with pagination. Optionally filter by task.

**Query Parameters**:
- `task_id` (optional): Filter messages by task UUID
- `page` (optional): Page number (default: 1)
- `page_size` (optional): Items per page (default: 50)

**Response**:
```json
{
  "count": 250,
  "next": "http://localhost:8000/api/chat/messages/?page=2",
  "previous": null,
  "results": [
    {
      "id": "uuid",
      "task": "task-uuid",
      "message_type": "user_command",
      "content": "Create a new VM instance",
      "metadata": {},
      "created_at": "2025-11-25T10:00:00.000Z"
    }
  ]
}
```

**Status Codes**:
- `200 OK` - Success

---

#### List Chat Sessions

**Endpoint**: `GET /api/chat/sessions/`

Get a paginated list of chat sessions.

**Response**:
```json
{
  "count": 10,
  "next": null,
  "previous": null,
  "results": [
    {
      "id": "uuid",
      "browser_session": "session-uuid",
      "created_at": "2025-11-25T10:00:00.000Z",
      "updated_at": "2025-11-25T10:30:00.000Z"
    }
  ]
}
```

**Status Codes**:
- `200 OK` - Success

---

#### Get Chat Session

**Endpoint**: `GET /api/chat/sessions/{session_id}/`

Get a specific chat session with all its messages.

**Response**:
```json
{
  "id": "uuid",
  "browser_session": "session-uuid",
  "created_at": "2025-11-25T10:00:00.000Z",
  "updated_at": "2025-11-25T10:30:00.000Z",
  "messages": [
    {
      "id": "uuid",
      "message_type": "user_command",
      "content": "Create a new VM instance",
      "metadata": {},
      "created_at": "2025-11-25T10:00:00.000Z"
    }
  ]
}
```

**Status Codes**:
- `200 OK` - Success
- `404 Not Found` - Chat session not found

---

### Screenshots

Endpoints for accessing screenshot data.

#### List Screenshots

**Endpoint**: `GET /api/screenshots/`

Get a paginated list of all screenshots.

**Query Parameters**:
- `page` (optional): Page number (default: 1)
- `page_size` (optional): Items per page (default: 50)

**Response**:
```json
{
  "count": 500,
  "next": "http://localhost:8000/api/screenshots/?page=2",
  "previous": null,
  "results": [
    {
      "id": "uuid",
      "task": "task-uuid",
      "file_path": "/path/to/screenshot.png",
      "created_at": "2025-11-25T10:00:10.000Z",
      "metadata": {}
    }
  ]
}
```

**Status Codes**:
- `200 OK` - Success

---

#### Get Screenshot

**Endpoint**: `GET /api/screenshots/{screenshot_id}/`

Get metadata for a specific screenshot.

**Response**:
```json
{
  "id": "uuid",
  "task": "task-uuid",
  "file_path": "/path/to/screenshot.png",
  "created_at": "2025-11-25T10:00:10.000Z",
  "metadata": {
    "width": 1920,
    "height": 1080,
    "action": "click"
  }
}
```

**Status Codes**:
- `200 OK` - Success
- `404 Not Found` - Screenshot not found

---

#### Serve Screenshot Image

**Endpoint**: `GET /api/screenshots/{screenshot_id}/image/`

Serve the actual screenshot image file.

**Response**: Binary image data (PNG format)

**Status Codes**:
- `200 OK` - Success
- `404 Not Found` - Screenshot not found
- `500 Internal Server Error` - Failed to serve image

---

### Agent Control

Endpoints for controlling the automation agent.

#### Get Agent Status

**Endpoint**: `GET /api/agent/status/`

Get the current status of the agent.

**Response**:
```json
{
  "status": "running",
  "current_task_id": "uuid",
  "is_paused": false,
  "browser_ready": true,
  "last_action": "click",
  "last_action_timestamp": "2025-11-25T10:00:15.000Z"
}
```

**Status Codes**:
- `200 OK` - Success

---

#### Pause Agent

**Endpoint**: `POST /api/agent/pause/`

Pause all agent actions.

**Request Body**: None

**Response**:
```json
{
  "message": "Agent paused successfully"
}
```

**Status Codes**:
- `200 OK` - Agent paused successfully
- `500 Internal Server Error` - Failed to pause agent

---

#### Resume Agent

**Endpoint**: `POST /api/agent/resume/`

Resume agent actions after pause.

**Request Body**: None

**Response**:
```json
{
  "message": "Agent resumed successfully"
}
```

**Status Codes**:
- `200 OK` - Agent resumed successfully
- `500 Internal Server Error` - Failed to resume agent

---

#### Get Browser Info

**Endpoint**: `GET /api/agent/browser-info/`

Get browser CDP (Chrome DevTools Protocol) information for frontend embedding.

**Response**:
```json
{
  "cdp_url": "http://localhost:9222",
  "cdp_port": 9222,
  "browser_ready": true,
  "target_id": "target-id"
}
```

**Status Codes**:
- `200 OK` - Success
- `409 Conflict` - Browser not started
- `500 Internal Server Error` - Failed to get browser info

---

### Health Checks

Endpoints for monitoring system health.

#### Basic Health Check

**Endpoint**: `GET /api/health/`

Basic system health check.

**Response**:
```json
{
  "status": "healthy",
  "timestamp": "2025-11-25T10:00:00.000Z",
  "version": "1.0.0"
}
```

**Status Codes**:
- `200 OK` - System is healthy
- `503 Service Unavailable` - System is unhealthy

---

#### Browser Health Check

**Endpoint**: `GET /api/health/browser/`

Check browser connectivity and status.

**Response**:
```json
{
  "status": "healthy",
  "browser_ready": true,
  "cdp_port": 9222,
  "timestamp": "2025-11-25T10:00:00.000Z"
}
```

**Status Codes**:
- `200 OK` - Browser is healthy
- `503 Service Unavailable` - Browser is unhealthy

---

#### Agent Health Check

**Endpoint**: `GET /api/health/agent/`

Check agent status and readiness.

**Response**:
```json
{
  "status": "healthy",
  "agent_ready": true,
  "has_active_session": true,
  "timestamp": "2025-11-25T10:00:00.000Z"
}
```

**Status Codes**:
- `200 OK` - Agent is healthy
- `503 Service Unavailable` - Agent is unhealthy

---

## WebSocket API

The WebSocket API provides real-time bidirectional communication between the frontend and backend.

**Connection URL**: `ws://localhost:8000/ws/agent/`

**Protocol**: Native WebSocket (NOT Socket.IO)

### Message Format

All messages follow this JSON structure:

```json
{
  "type": "message_type",
  "payload": {
    // Message-specific data
  }
}
```

### Client → Server Messages

#### Submit Task

Submit a new task through WebSocket.

```json
{
  "type": "task.submit",
  "payload": {
    "command": "Create a new VM instance with 4 vCPUs"
  }
}
```

#### Pause Agent

```json
{
  "type": "agent.pause",
  "payload": {}
}
```

#### Resume Agent

```json
{
  "type": "agent.resume",
  "payload": {}
}
```

#### User Click

Send user click coordinates to the browser.

```json
{
  "type": "user.click",
  "payload": {
    "x": 500,
    "y": 300
  }
}
```

#### Confirm Login

Confirm that manual GCP login is complete.

```json
{
  "type": "session.confirm_login",
  "payload": {}
}
```

#### Heartbeat

Keep connection alive (sent automatically by client).

```json
{
  "type": "heartbeat",
  "payload": {
    "timestamp": "2025-11-25T10:00:00.000Z"
  }
}
```

---

### Server → Client Messages

#### Agent Thinking

Agent is processing and reasoning.

```json
{
  "type": "agent.thinking",
  "payload": {
    "thought": "I need to navigate to the VM instances page",
    "timestamp": "2025-11-25T10:00:00.000Z"
  }
}
```

#### Agent Action

Agent is performing an action.

```json
{
  "type": "agent.action",
  "payload": {
    "action": "click",
    "target": "Create Instance button",
    "timestamp": "2025-11-25T10:00:05.000Z"
  }
}
```

#### Agent Action Result

Result of an agent action.

```json
{
  "type": "agent.action_result",
  "payload": {
    "action": "click",
    "success": true,
    "message": "Successfully clicked Create Instance button",
    "timestamp": "2025-11-25T10:00:06.000Z"
  }
}
```

#### Agent Navigation

Browser navigation event.

```json
{
  "type": "agent.navigation",
  "payload": {
    "url": "https://console.cloud.google.com/compute/instances",
    "timestamp": "2025-11-25T10:00:03.000Z"
  }
}
```

#### Agent Error

An error occurred during agent execution.

```json
{
  "type": "agent.error",
  "payload": {
    "error": "Failed to find element",
    "details": "Element with selector '#create-btn' not found",
    "timestamp": "2025-11-25T10:00:10.000Z"
  }
}
```

#### Agent Status Change

Agent status has changed.

```json
{
  "type": "agent.status_change",
  "payload": {
    "old_status": "idle",
    "new_status": "running",
    "timestamp": "2025-11-25T10:00:00.000Z"
  }
}
```

#### Task Started

A task has started execution.

```json
{
  "type": "task.started",
  "payload": {
    "task_id": "uuid",
    "command": "Create a new VM instance",
    "timestamp": "2025-11-25T10:00:00.000Z"
  }
}
```

#### Task Completed

A task has completed successfully.

```json
{
  "type": "task.completed",
  "payload": {
    "task_id": "uuid",
    "result_summary": "VM instance created successfully",
    "timestamp": "2025-11-25T10:02:30.000Z"
  }
}
```

#### Task Paused

A task has been paused.

```json
{
  "type": "task.paused",
  "payload": {
    "task_id": "uuid",
    "timestamp": "2025-11-25T10:01:00.000Z"
  }
}
```

#### Task Resumed

A paused task has been resumed.

```json
{
  "type": "task.resumed",
  "payload": {
    "task_id": "uuid",
    "timestamp": "2025-11-25T10:01:30.000Z"
  }
}
```

#### Screenshot Captured

A screenshot was captured.

```json
{
  "type": "screenshot.captured",
  "payload": {
    "screenshot_id": "uuid",
    "task_id": "task-uuid",
    "url": "/api/screenshots/uuid/image/",
    "timestamp": "2025-11-25T10:00:15.000Z"
  }
}
```

#### Browser Ready

Browser is ready for commands.

```json
{
  "type": "browser.ready",
  "payload": {
    "cdp_port": 9222,
    "timestamp": "2025-11-25T10:00:00.000Z"
  }
}
```

#### Session Login Required

Manual login is required.

```json
{
  "type": "session.login_required",
  "payload": {
    "url": "https://accounts.google.com/...",
    "message": "Please complete the login process",
    "timestamp": "2025-11-25T10:00:02.000Z"
  }
}
```

#### Session Login Complete

Login has been completed.

```json
{
  "type": "session.login_complete",
  "payload": {
    "session_id": "uuid",
    "timestamp": "2025-11-25T10:00:30.000Z"
  }
}
```

#### Success Response

Generic success response to client messages.

```json
{
  "type": "success",
  "payload": {
    "message": "Operation completed successfully"
  }
}
```

#### Error Response

Generic error response to client messages.

```json
{
  "type": "error",
  "payload": {
    "error": "Error message here"
  }
}
```

---

## Data Models

### BrowserSession

```json
{
  "id": "uuid",
  "profile_path": "string",
  "cookies_path": "string (optional)",
  "gcp_logged_in": "boolean",
  "is_active": "boolean",
  "created_at": "datetime",
  "updated_at": "datetime"
}
```

**Status Values**: N/A (uses `is_active` boolean)

---

### Task

```json
{
  "id": "uuid",
  "session": "uuid (foreign key)",
  "command": "string",
  "status": "string",
  "created_at": "datetime",
  "started_at": "datetime (optional)",
  "completed_at": "datetime (optional)",
  "error_message": "string (optional)",
  "result_summary": "string (optional)"
}
```

**Status Values**:
- `pending` - Task created, waiting to execute
- `running` - Task is currently executing
- `paused` - Task execution paused
- `completed` - Task finished successfully
- `failed` - Task failed with error

---

### ChatMessage

```json
{
  "id": "uuid",
  "task": "uuid (foreign key, optional)",
  "chat_session": "uuid (foreign key)",
  "message_type": "string",
  "content": "string",
  "metadata": "json",
  "created_at": "datetime"
}
```

**Message Types**:
- `user_command` - User command/input
- `agent_thinking` - Agent reasoning
- `agent_action` - Agent action description
- `agent_response` - Agent response
- `system` - System message
- `error` - Error message

---

### Screenshot

```json
{
  "id": "uuid",
  "task": "uuid (foreign key)",
  "file_path": "string",
  "created_at": "datetime",
  "metadata": "json"
}
```

---

## Error Handling

### Error Response Format

All API errors follow this format:

```json
{
  "error": "Human-readable error message"
}
```

### Common HTTP Status Codes

- `200 OK` - Request succeeded
- `201 Created` - Resource created successfully
- `400 Bad Request` - Invalid request data
- `404 Not Found` - Resource not found
- `409 Conflict` - Conflict with current state
- `500 Internal Server Error` - Server error
- `503 Service Unavailable` - Service temporarily unavailable

### Custom Exceptions

- `NoActiveSessionError` - No active browser session exists
- `TaskNotFoundError` - Requested task not found
- `TaskAlreadyCompletedError` - Cannot modify completed task
- `BrowserNotStartedError` - Browser not yet started
- `SessionNotFoundError` - Session not found

---

## Configuration

### Environment Variables

Key configuration variables (see `.env.example` for complete list):

#### Django Settings

- `DJANGO_SECRET_KEY` - Django secret key (required in production)
- `DEBUG` - Debug mode (default: False)

#### Google Cloud

- `GOOGLE_CLOUD_PROJECT` - GCP project ID
- `GOOGLE_CLOUD_LOCATION` - GCP region (default: us-central1)
- `GOOGLE_APPLICATION_CREDENTIALS` - Path to service account JSON

#### Agent Configuration

- `AGENT_MODEL` - LLM model name (default: gemini-2.0-flash-exp)
- `AGENT_MAX_FAILURES` - Max failures before abort (default: 5)
- `AGENT_MAX_RETRIES` - Max retry attempts (default: 6)

#### Browser Configuration

- `BROWSER_CDP_PORT` - Chrome DevTools port (default: 9222)
- `BROWSER_PROFILE_DIR` - Browser profile storage path
- `BROWSER_COOKIES_DIR` - Cookies storage path

#### Storage Configuration

- `SCREENSHOTS_DIR` - Screenshot storage path
- `MAX_SCREENSHOTS_PER_TASK` - Max screenshots per task (default: 100)

#### WebSocket Configuration

- `WEBSOCKET_HEARTBEAT_INTERVAL` - Heartbeat interval in seconds (default: 30)

### CORS Settings

For development, CORS is configured to allow all origins:

```python
CORS_ALLOW_ALL_ORIGINS = True
CORS_ALLOW_CREDENTIALS = True
```

**Important**: Restrict CORS origins in production!

### Database

Default configuration uses SQLite:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}
```

For production, consider PostgreSQL or MySQL for better concurrency.

---

## API Versioning

Current API version: **v1** (implicit, no version prefix in URLs)

Future versions will use URL prefixes: `/api/v2/...`

---

## Rate Limiting

Currently not implemented. Consider implementing rate limiting for production deployments.

---

## WebSocket Connection Limits

No explicit connection limits. Configure based on server capacity and expected load.

---

## Best Practices

1. **Always check for active session** before submitting tasks
2. **Handle WebSocket reconnections** gracefully on the client
3. **Subscribe to WebSocket events** before starting tasks
4. **Poll task status** if WebSocket connection is lost
5. **Implement proper error handling** for all API calls
6. **Clean up sessions** when done to free resources
7. **Monitor health endpoints** for system status
8. **Use pagination** for large result sets

---

## Examples

### Complete Task Submission Flow

```javascript
// 1. Start session
const sessionResponse = await fetch('http://localhost:8000/api/sessions/start/', {
  method: 'POST'
});
const session = await sessionResponse.json();

// 2. Connect WebSocket
const ws = new WebSocket('ws://localhost:8000/ws/agent/');

ws.onopen = () => {
  console.log('WebSocket connected');
};

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('Event:', data.type, data.payload);
};

// 3. Submit task via REST API
const taskResponse = await fetch('http://localhost:8000/api/tasks/submit/', {
  method: 'POST',
  headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ command: 'Create a new VM instance' })
});
const task = await taskResponse.json();

// 4. Monitor progress via WebSocket events
// Events will be received in ws.onmessage handler

// 5. Clean up when done
ws.close();
await fetch('http://localhost:8000/api/sessions/stop/', { method: 'POST' });
```

---

## Support

For issues, questions, or feature requests, please refer to the project repository.

---

**Last Updated**: 2025-11-25
**API Version**: 1.0.0
