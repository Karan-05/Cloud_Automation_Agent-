# GCP Manual Login Persistent Agent - README

## Overview

`gcp_manual_login_persistent_new17.py` is an advanced browser automation script that enables **interactive Google Cloud Platform (GCP) console management** using AI-powered agents. The script combines manual authentication with automated task execution, maintaining a persistent browser session across multiple commands.

## What This Script Does

### Core Functionality

1. **Automated GCP Login Navigation**
   - Opens the Google Cloud Platform console (`https://console.cloud.google.com`)
   - Navigates to the sign-in page automatically
   - Waits for manual user authentication (to handle 2FA, security checks, etc.)

2. **Persistent Browser Session**
   - Maintains a single browser session throughout the entire workflow
   - Preserves authentication state across multiple tasks
   - Prevents repeated login requirements

3. **Interactive Command Loop**
   - After login, accepts natural language commands from the user
   - Executes GCP console tasks using AI agents (powered by Google's Gemini models)
   - Supports multiple sequential tasks without closing the browser

4. **Comprehensive Logging & Screenshots**
   - Captures screenshots at key action points
   - Logs all agent steps and decisions
   - Creates organized run directories with timestamped artifacts
   - Tracks browser state and URL changes

### Key Features

- **AI-Powered Automation**: Uses Google's Gemini 2.5 Flash model for fast, cost-effective task execution
- **Browser Persistence**: Keeps browser alive between tasks to maintain session state
- **Automatic Reconnection**: Handles WebSocket timeouts and connection drops gracefully
- **Detailed Audit Trail**: Every action is logged with timestamps, screenshots, and JSON history
- **Error Recovery**: Robust error handling with retry mechanisms and detailed error logging

## Architecture

### Components

1. **Browser Management**
   - Uses `browser-use` library for browser automation
   - Maintains persistent browser instance with `keep_alive=True`
   - Implements connection health checks and automatic reconnection

2. **AI Agent System**
   - **First Agent**: Handles initial navigation to GCP sign-in page
   - **Task Agents**: Created dynamically for each user command
   - Uses Google Vertex AI with Gemini models

3. **Logging System**
   - **Run Logger**: General execution logs
   - **Executor Logger**: Agent-specific action logs
   - **Screenshot Handler**: Captures visual state at key moments
   - **JSON History**: Serialized agent decision history

4. **Directory Structure**
   ```
   runs/
   ├── run_YYYYMMDD_HHMMSS/          # Initial login session
   │   ├── run_log.txt
   │   ├── executor_log.txt
   │   ├── run_result.json
   │   ├── log.json
   │   └── screenshots/
   │       ├── step_1_YYYYMMDD_HHMMSS.png
   │       └── ...
   └── task_<action>_YYYYMMDD_HHMMSS/  # Each subsequent task
       ├── run_log.txt
       ├── executor_log.txt
       ├── run_result.json
       ├── log.json
       └── screenshots/
   ```

## Prerequisites

### Required Environment Variables

Create a `.env` file in your project root with:

```bash
# Google Cloud Project Configuration
GOOGLE_CLOUD_PROJECT=your-project-id
GOOGLE_CLOUD_LOCATION=us-central1  # or your preferred region

# Service Account Credentials
GOOGLE_APPLICATION_CREDENTIALS=/path/to/your/service-account-key.json
```

### Required Dependencies

```bash
pip install browser-use
pip install google-cloud-aiplatform
pip install python-dotenv
pip install mss
pip install Pillow
```

### Google Cloud Setup

1. **Create a GCP Project**
   - Go to [Google Cloud Console](https://console.cloud.google.com)
   - Create a new project or select an existing one

2. **Enable Required APIs**
   - Vertex AI API
   - Cloud Platform API

3. **Create Service Account**
   - Navigate to IAM & Admin → Service Accounts
   - Create a service account with appropriate permissions
   - Download the JSON key file
   - Set the path in `GOOGLE_APPLICATION_CREDENTIALS`

4. **Grant Permissions**
   - Ensure the service account has `Vertex AI User` role
   - Add any additional roles needed for your GCP tasks

## Usage

### Basic Workflow

1. **Start the Script**
   ```bash
   python examples/gcp_manual_login_persistent_new17.py
   ```

2. **Manual Login**
   - The script will open a browser and navigate to GCP sign-in
   - Complete the login process manually (including 2FA if enabled)
   - Press Enter in the terminal when login is complete

3. **Execute Commands**
   - Enter natural language commands for GCP tasks
   - Examples:
     ```
     Next GCP action: Create a new VM instance named test-vm
     Next GCP action: List all storage buckets
     Next GCP action: Navigate to Cloud Functions
     Next GCP action: exit
     ```

4. **Exit**
   - Type `exit` to close the browser and end the session

### Example Session

```
$ python examples/gcp_manual_login_persistent_new17.py

[Agent navigates to GCP console...]

Log in manually, then press Enter …
[User completes login]
<Enter>

Next GCP action (or 'exit'): Create a new Cloud Storage bucket named my-test-bucket
[Agent executes task...]

Next GCP action (or 'exit'): Navigate to Compute Engine
[Agent executes task...]

Next GCP action (or 'exit'): exit
[Browser closes, script ends]
```

## Configuration

### Model Selection

The script uses **Gemini 2.5 Flash** by default for fast, cost-effective execution:

```python
EXECUTOR_MODEL = "gemini-2.5-flash"  # Fast and economical
```

For more complex tasks requiring higher accuracy, you can change to:

```python
EXECUTOR_MODEL = "gemini-2.5-pro"  # Better reasoning, slower, more expensive
```

### Screenshot Settings

Screenshots are captured automatically at these trigger points:
- Action execution (`Action 1/1:`)
- Navigation events (`Navigating to`, `Clicked`)
- Form interactions (`Entering`, `Searching`)
- Login completion (`User logged in`)

Modify the `triggers` list in `ScreenshotHandler.emit()` to customize.

### Browser Settings

Screenshot capture area (can be adjusted in `ScreenshotHandler._capture()`):
```python
monitor = {"top": 100, "left": 100, "width": 1200, "height": 800}
```

### Error Handling

- **Max Failures**: Each agent allows up to 5 failures before giving up
- **Max Retries**: LLM calls retry up to 6 times on failure
- **Connection Recovery**: Automatic WebSocket reconnection on timeout

## Technical Details

### Browser Persistence Mechanism

The script uses a **shared browser instance** that persists across multiple agent runs:

```python
shared_browser = Browser(keep_alive=True)
await shared_browser.start()

# First agent uses shared_browser
first_agent = Agent(task="...", browser=shared_browser)

# Subsequent agents reuse the same browser
fresh_agent = Agent(task=act, browser=shared_browser)
```

This ensures:
- Login state is preserved
- No repeated authentication
- Faster task execution
- Consistent browser context

### Connection Health Checks

The `ensure_browser_connected()` function monitors WebSocket health:
- Tests connection before each new task
- Automatically reconnects on timeout
- Gracefully handles connection errors
- Logs all reconnection attempts

### History Serialization

Agent actions are serialized to JSON for analysis:
```python
def serialize_history(history):
    # Converts AgentHistoryList to JSON-serializable format
    # Handles complex objects, nested structures, and errors
```

## Troubleshooting

### Common Issues

1. **"GOOGLE_CLOUD_PROJECT is not set"**
   - Ensure `.env` file exists in the project root
   - Verify environment variable names are correct

2. **"Credentials file not found"**
   - Check the path in `GOOGLE_APPLICATION_CREDENTIALS`
   - Ensure the service account JSON file exists

3. **"Browser connection lost"**
   - Normal after long idle periods
   - Script automatically reconnects
   - If persistent, check browser installation

4. **Agent fails to complete task**
   - Check `executor_log.txt` for detailed error messages
   - Review screenshots to see what the agent attempted
   - Try rephrasing the command more specifically

### Debug Logs

Each run creates multiple log files:
- **`run_log.txt`**: High-level execution flow
- **`executor_log.txt`**: Detailed agent actions and decisions
- **`run_result.json`**: Complete agent history in JSON format
- **`log.json`**: Step-by-step action log with screenshot references
- **`screenshots/debug_log.txt`**: Screenshot capture debug info

## Security Considerations

⚠️ **Important Security Notes**:

1. **Service Account Keys**: Never commit `.env` or service account JSON files to version control
2. **Permissions**: Grant minimal required permissions to the service account
3. **Session Management**: Browser sessions remain active - ensure proper cleanup
4. **Logging**: Logs may contain sensitive information - secure the `runs/` directory
5. **Manual Login**: The script requires manual login to handle 2FA securely

## Use Cases

This script is ideal for:

- **Automated GCP Console Testing**: Test UI workflows and interactions
- **Repetitive GCP Tasks**: Automate common console operations
- **GCP Training Demos**: Record and document console workflows
- **Infrastructure Auditing**: Capture screenshots of resource states
- **Compliance Documentation**: Generate audit trails with visual proof

## Limitations

- Requires manual initial login (by design, for security)
- Screenshot quality depends on screen resolution
- Complex multi-step tasks may require task decomposition
- Browser must remain open for the entire session
- WebSocket connections may timeout after extended idle periods (handled automatically)

## Future Enhancements

Potential improvements:
- Support for multiple GCP projects in one session
- Parallel task execution
- Task templates for common operations
- Video recording of entire sessions
- Integration with GCP APIs for verification

## License

This script is part of the browser-use project. Refer to the main project license.

## Support

For issues or questions:
1. Check the log files in the `runs/` directory
2. Review screenshots to understand agent behavior
3. Consult the browser-use documentation
4. Verify GCP credentials and permissions

---

**Version**: 17  
**Last Updated**: 2025  
**Maintained by**: browser-use project contributors
