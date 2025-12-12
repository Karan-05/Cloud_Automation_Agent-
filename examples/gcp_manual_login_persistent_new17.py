#!/usr/bin/env python
# gcp_manual_login_planner.py

import os
import sys
import asyncio
import json
import logging
import traceback
import re
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables early+
load_dotenv()

# → Vertex AI / Gemini imports
import vertexai
from google.oauth2 import service_account
from browser_use import Agent, Browser, ChatGoogle
from mss import mss
from PIL import Image

# -----------------------------------------------------------------
# 1.  ENV & directories
# -----------------------------------------------------------------
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
load_dotenv()

BASE_DIR = "runs"
os.makedirs(BASE_DIR, exist_ok=True)

# -----------------------------------------------------------------
# 1-A  Model Configuration
# -----------------------------------------------------------------
# Gemini model options:
# - "gemini-2.5-pro": Best for complex reasoning, higher accuracy (slower, more expensive)
# - "gemini-2.5-flash": Fast and cost-effective (faster, cheaper)
EXECUTOR_MODEL = "gemini-2.5-flash"  # Model for executor agent (handles actions)

# Load Vertex AI configuration from environment
project_id = os.getenv("GOOGLE_CLOUD_PROJECT")
location = os.getenv("GOOGLE_CLOUD_LOCATION", "us-central1")
credentials_path = os.getenv("GOOGLE_APPLICATION_CREDENTIALS")

if not project_id:
    raise ValueError("GOOGLE_CLOUD_PROJECT is not set in .env file")

if not credentials_path:
    raise ValueError("GOOGLE_APPLICATION_CREDENTIALS is not set in .env file")

if not os.path.exists(credentials_path):
    raise FileNotFoundError(f"Credentials file not found: {credentials_path}")

# Load service account credentials with proper scopes for Vertex AI
credentials = service_account.Credentials.from_service_account_file(
    credentials_path,
    scopes=['https://www.googleapis.com/auth/cloud-platform']
)

# Initialize Vertex AI BEFORE creating ChatGoogle instances
# This ensures proper authentication and scope handling
vertexai.init(project=project_id, location=location, credentials=credentials)

# -----------------------------------------------------------------
# 2.  Helper to serialize AgentHistoryList
# -----------------------------------------------------------------
def serialize_history(history):
    """Convert AgentHistoryList to a serializable dictionary."""
    try:
        serializable_history = []
        for item in history:
            if hasattr(item, '__dict__'):
                serializable_history.append(item.__dict__)
            elif isinstance(item, (dict, list, str, int, float, bool, type(None))):
                serializable_history.append(item)
            else:
                serializable_history.append(str(item))
        return serializable_history
    except Exception as e:
        return {"error": f"Failed to serialize history: {str(e)}"}

# -----------------------------------------------------------------
# 3.  Custom Callback Handler for Agent Steps
# -----------------------------------------------------------------
# Note: browser-use doesn't use langchain callbacks, so we'll log agent steps instead
def create_step_logger(log_file):
    """Create a function to log agent steps"""
    def log_step(step_info):
        with open(log_file, "a", encoding="utf-8") as f:
            f.write(f"\n=== Agent Step ===\n")
            f.write(f"Step: {step_info.get('step', 'unknown')}\n")
            f.write(f"Action: {step_info.get('action', 'unknown')}\n")
            f.write(f"Response: {step_info.get('response', '')}\n")
            f.write("\n")
            f.flush()
    return log_step

# -----------------------------------------------------------------
# 4.  Screenshot helper
# -----------------------------------------------------------------
class ScreenshotHandler(logging.Handler):
    def __init__(self, log_file, screenshot_dir):
        super().__init__()
        self.log_file = log_file
        self.screenshot_dir = screenshot_dir
        self.step = 1
        self.last_goal = ""
        self.debug_file = os.path.join(self.screenshot_dir, "debug_log.txt")

    async def _capture(self, filename):
        await asyncio.sleep(3)
        try:
            with mss() as sct:
                monitor = {"top": 100, "left": 100, "width": 1200, "height": 800}
                shot = sct.grab(monitor)
                img = Image.frombytes("RGB", (shot.width, shot.height), shot.rgb)
                img.save(filename, "PNG")
        except Exception as e:
            print(f"Error capturing screenshot: {e}")

    def emit(self, record):
        msg = record.getMessage()
        with open(self.debug_file, "a", encoding="utf-8") as f:
            f.write(f"DEBUG: Checking message: '{msg}'\n")

        triggers = [
            "Action 1/1:",
            "Next goal:",
            "Searched for",
            "Navigating to",
            "Entering",
            "Clicking",
            "User logged in",
            "Clicked",
        ]
        if any(t in msg for t in triggers):
            ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            file = f"{self.screenshot_dir}/step_{self.step}_{ts}.png"
            asyncio.create_task(self._capture(file))

            entry = {
                "step": self.step,
                "action": msg if any(t in msg for t in ["Action", "Navigating", "Entering",
                                                       "Clicking", "Searched for", "User logged in",
                                                       "Clicked"]) else "",
                "next_goal": msg if "Next goal" in msg else self.last_goal,
                "screenshot": file,
            }
            with open(self.log_file, "a", encoding="utf-8") as f:
                json.dump(entry, f)
                f.write("\n")

            if "Next goal:" in msg:
                self.last_goal = msg
            print(f"Step {self.step}: Saved {file}")
            self.step += 1

# -----------------------------------------------------------------
# 4-B  Browser connection health check and reconnect helper
# -----------------------------------------------------------------
async def ensure_browser_connected(browser):
    """Check if browser WebSocket connection is alive and reconnect if needed."""
    logger = logging.getLogger("run")
    try:
        # Try to get current page URL as a health check
        # This will fail if the WebSocket connection is dead
        await browser.get_current_page_url()
        return True
    except (ConnectionError, Exception) as e:
        # Connection is dead, need to reconnect
        error_type = type(e).__name__
        # Only reconnect on connection errors, not other exceptions
        if 'Connection' not in error_type and 'WebSocket' not in str(e):
            # Not a connection error, re-raise
            raise
        
        logger.warning(f"Browser connection lost, reconnecting... Error: {error_type}: {e}")
        
        try:
            # Reset connection state by clearing the CDP client
            # This allows start() to reconnect properly
            if hasattr(browser, '_cdp_client_root') and browser._cdp_client_root is not None:
                # Try to close the old connection gracefully
                try:
                    await browser._cdp_client_root.close()
                except:
                    pass
                browser._cdp_client_root = None
            
            # Reconnect using start() which handles connection logic
            await browser.start()
            logger.info("Browser reconnected successfully")
            return True
        except Exception as reconnect_error:
            logger.error(f"Failed to reconnect browser: {type(reconnect_error).__name__}: {reconnect_error}")
            raise

# -----------------------------------------------------------------
# 5.  Main coroutine
# -----------------------------------------------------------------
async def main():
    run_ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = os.path.join(BASE_DIR, f"run_{run_ts}")
    os.makedirs(run_dir, exist_ok=True)

    planner_log_file = os.path.join(run_dir, "planner_log.txt")
    executor_log_file = os.path.join(run_dir, "executor_log.txt")
    run_log_file = os.path.join(run_dir, "run_log.txt")

    # General run logger
    run_logger = logging.getLogger("run")
    run_logger.setLevel(logging.INFO)
    run_file_handler = logging.FileHandler(run_log_file, encoding="utf-8")
    run_file_handler.setFormatter(logging.Formatter("%(asctime)s - %(message)s"))
    run_logger.addHandler(run_file_handler)

    # Create step loggers
    executor_logger = create_step_logger(executor_log_file)

    # -----------------------------------------------------------------
    # 5-A  First agent: open GCP sign-in page
    # -----------------------------------------------------------------
    exec_llm = ChatGoogle(
        model=EXECUTOR_MODEL,
        vertexai=True,  # Enable Vertex AI
        project=project_id,
        location=location,
        temperature=0.5,
        max_retries=6,
    )

    # Create browser with keep_alive=True to prevent it from closing after agent completes
    shared_browser = Browser(keep_alive=True)
    await shared_browser.start()

    first_agent = Agent(
        task="Navigate directly to https://console.cloud.google.com and wait for sign in page",
        llm=exec_llm,
        browser=shared_browser,  # Use the persistent browser
        max_failures=5,  # Increased for better debugging
    )

    screenshot_dir = os.path.join(run_dir, "screenshots")
    os.makedirs(screenshot_dir, exist_ok=True)
    log_json = os.path.join(run_dir, "log.json")
    handler = ScreenshotHandler(log_json, screenshot_dir)
    handler.setLevel(logging.INFO)
    for name in ["", "browser_use", "agent", "controller"]:
        logging.getLogger(name).addHandler(handler)

    run_logger.info("Task Started: Navigate to Google Cloud Platform and go to sign in")
    run_logger.info("Running Agent for Task")
    
    # Add browser initialization check
    try:
        await asyncio.sleep(2)  # Give browser time to initialize
        # Use browser_session instead of browser_context
        browser_session = first_agent.browser_session
        if browser_session:
            # Get current page URL using the proper method
            current_url = await browser_session.get_current_page_url()
            if current_url == "about:blank":
                run_logger.warning("Browser initialized but still at about:blank - this may indicate an issue")
            run_logger.info(f"Initial browser state: URL = {current_url}")
    except Exception as e:
        run_logger.warning(f"Could not check initial browser state: {str(e)}")
        run_logger.debug(traceback.format_exc())
    
    # Run agent with improved error handling
    try:
        history = await first_agent.run()
        run_logger.info("Agent run completed successfully")
    except Exception as e:
        run_logger.error(f"Agent run failed with exception: {str(e)}")
        run_logger.error(f"Exception type: {type(e).__name__}")
        run_logger.error(f"Full traceback:\n{traceback.format_exc()}")
        # Still try to get history if available
        try:
            history = first_agent.history if hasattr(first_agent, 'history') else []
        except:
            history = []
        raise  # Re-raise to see the error

    serialized_history = serialize_history(history)
    with open(os.path.join(run_dir, "run_result.json"), "w", encoding="utf-8") as f:
        json.dump(serialized_history, f, indent=2)

    # Log browser state after run with improved error handling
    try:
        browser_session = first_agent.browser_session
        if browser_session:
            try:
                current_url = await browser_session.get_current_page_url()
                run_logger.info(f"Browser State After Run: URL = {current_url}")
            except Exception as e:
                run_logger.warning(f"Failed to get browser state: {str(e)}")
                current_url = "unknown"
        else:
            current_url = "unknown"
    except Exception as e:
        run_logger.error(f"Browser State Error: {str(e)}")
        run_logger.error(f"Full traceback:\n{traceback.format_exc()}")
        current_url = "unknown"

    # Log executor LLM usage info
    try:
        with open(executor_log_file, "a", encoding="utf-8") as f:
            f.write(f"\n=== Agent Run Completed ===\n")
            f.write(f"Current URL: {current_url}\n")
            f.write(f"Task: Navigate to Google Cloud Platform sign-in page\n")
            f.write(f"History steps: {len(history) if history else 0}\n")
            f.flush()
    except Exception as e:
        run_logger.warning(f"Failed to log executor info: {str(e)}")

    print("\nLog in manually, then press Enter …")
    input()
    run_logger.info("User logged in to GCP")

    # Browser session is already available as shared_browser
    del first_agent

    # Remove handler for first agent
    for name in ["", "browser_use", "agent", "controller"]:
        logging.getLogger(name).removeHandler(handler)

    # -------------------------------------------------------------
    # 5‑B  Command loop
    # -------------------------------------------------------------
    try:
        while True:
            act = input("\nNext GCP action (or 'exit'): ").strip()
            if act.lower() == "exit":
                break

            # Create new run folder for each command loop task
            # Create a filesystem-safe folder name from the user’s action
            

            def sanitize(name: str) -> str:
                    # replace any Windows-illegal chars with _
                return re.sub(r'[<>:"/\\|?*]', "_", name)

            run_ts = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_act = sanitize(act).replace(" ", "_")
            # Limit the length of the action description used in the folder name
            MAX_ACT_LEN = 100  # Define a reasonable max length
            if len(safe_act) > MAX_ACT_LEN:
                safe_act = safe_act[:MAX_ACT_LEN]

            task_run_dir = os.path.join(BASE_DIR, f"task_{safe_act}_{run_ts}")
            os.makedirs(task_run_dir, exist_ok=True)

            # Set up log files for this task run
            task_planner_log = os.path.join(task_run_dir, "planner_log.txt")
            task_executor_log = os.path.join(task_run_dir, "executor_log.txt")
            task_run_log = os.path.join(task_run_dir, "run_log.txt")

            # Set up task run logger
            task_run_logger = logging.getLogger(f"task_run_{act}")
            task_run_logger.setLevel(logging.INFO)
            task_file_handler = logging.FileHandler(task_run_log, encoding="utf-8")
            task_file_handler.setFormatter(logging.Formatter("%(asctime)s - %(message)s"))
            task_run_logger.addHandler(task_file_handler)

            # Set up step loggers for this task
            task_executor_logger = create_step_logger(task_executor_log)

            # Ensure browser connection is alive before creating new agent
            # This handles WebSocket timeout issues after idle periods
            try:
                await ensure_browser_connected(shared_browser)
            except Exception as e:
                task_run_logger.error(f"Failed to ensure browser connection: {str(e)}")
                task_run_logger.error("Skipping this task due to browser connection failure")
                continue

            # Create new agent for this task
            exec_llm_task = ChatGoogle(
                model=EXECUTOR_MODEL,
                vertexai=True,  # Enable Vertex AI
                project=project_id,
                location=location,
                temperature=0.5,
                max_retries=6,
            )

            fresh_agent = Agent(
                task=act,
                llm=exec_llm_task,
                browser=shared_browser,  # Reuse the browser session
                max_failures=5,  # Increased for better debugging
            )

            # Set up screenshot handler for this task run
            task_screenshot_dir = os.path.join(task_run_dir, "screenshots")
            os.makedirs(task_screenshot_dir, exist_ok=True)
            task_log_json = os.path.join(task_run_dir, "log.json")
            task_handler = ScreenshotHandler(task_log_json, task_screenshot_dir)
            task_handler.setLevel(logging.INFO)
            for name in ["", "browser_use", "agent", "controller"]:
                logging.getLogger(name).addHandler(task_handler)

            # Log task start
            task_run_logger.info(f"Task Started: {act}")

            # Run the agent with improved error handling
            task_run_logger.info("Running Agent for Task")
            try:
                history = await fresh_agent.run()
                task_run_logger.info("Agent run completed successfully")
            except Exception as e:
                task_run_logger.error(f"Agent run failed with exception: {str(e)}")
                task_run_logger.error(f"Exception type: {type(e).__name__}")
                task_run_logger.error(f"Full traceback:\n{traceback.format_exc()}")
                # Still try to get history if available
                try:
                    history = fresh_agent.history if hasattr(fresh_agent, 'history') else []
                except:
                    history = []
                # Don't re-raise here, continue to next command

            # Serialize and log agent history
            serialized_history = serialize_history(history)
            with open(os.path.join(task_run_dir, "run_result.json"), "w", encoding="utf-8") as f:
                json.dump(serialized_history, f, indent=2)

            # Log browser state after run with improved error handling
            try:
                browser_session = fresh_agent.browser_session
                if browser_session:
                    try:
                        current_url = await browser_session.get_current_page_url()
                        task_run_logger.info(f"Browser State After Run: URL = {current_url}")
                    except Exception as e:
                        task_run_logger.warning(f"Failed to get browser state: {str(e)}")
                        current_url = "unknown"
                else:
                    current_url = "unknown"
            except Exception as e:
                task_run_logger.error(f"Browser State Error: {str(e)}")
                task_run_logger.error(f"Full traceback:\n{traceback.format_exc()}")
                current_url = "unknown"

            # Log executor LLM usage info
            try:
                with open(task_executor_log, "a", encoding="utf-8") as f:
                    f.write(f"\n=== Agent Run Completed ===\n")
                    f.write(f"Current URL: {current_url}\n")
                    f.write(f"Task: {act}\n")
                    f.write(f"History steps: {len(history) if history else 0}\n")
                    f.flush()
            except Exception as e:
                task_run_logger.warning(f"Failed to log executor info: {str(e)}")

            # Clean up: remove handler after task
            for name in ["", "browser_use", "agent", "controller"]:
                logging.getLogger(name).removeHandler(task_handler)
            del fresh_agent

    finally:
        # Stop browser session (use kill() for proper cleanup)
        if shared_browser:
            try:
                await shared_browser.kill()
            except Exception as e:
                run_logger.error(f"Error stopping browser: {str(e)}")
        # Close the run log handlers
        run_logger.removeHandler(run_file_handler)
        run_file_handler.close()

# -----------------------------------------------------------------
# 6.  Entry‑point
# -----------------------------------------------------------------
if __name__ == "__main__":
    asyncio.run(main())
