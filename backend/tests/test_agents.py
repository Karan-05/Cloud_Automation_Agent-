import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from apps.agents.services.agent_manager import AgentManager, AgentNotRunningError, BrowserNotStartedError, AgentAlreadyRunningError
from apps.agents.services.browser_controller import BrowserController
from apps.agents.services.event_emitter import EventEmitter
from apps.sessions.models import BrowserSession
from apps.tasks.models import Task
import asyncio

@pytest.fixture
def agent_manager():
    # Reset singleton for each test
    from apps.agents.services.agent_manager import agent_manager as am
    am.agent = None
    am.browser = None
    am.current_session = None
    am.current_task = None
    am.state = am.STATE_IDLE
    am._pause_event.set()
    return am

@pytest.fixture
def browser_controller():
    # Reset singleton
    from apps.agents.services.browser_controller import browser_controller as bc
    bc.browser = None
    return bc

@pytest.fixture
def event_emitter():
    from apps.agents.services.event_emitter import event_emitter as ee
    return ee

@pytest.mark.django_db
class TestAgentManager:
    
    @pytest.fixture
    def session(self):
        return BrowserSession.objects.create(
            profile_path="/tmp/profile",
            cookies_path="/tmp/cookies.json"
        )

    @pytest.fixture
    def task(self, session):
        return Task.objects.create(
            session=session,
            command="Test task"
        )

    @patch('apps.agents.services.agent_manager.browser_controller')
    @patch('apps.agents.services.agent_manager.event_emitter')
    @patch('browser_use.Agent')
    @patch('langchain_google_vertexai.ChatVertexAI')
    async def test_start_session(self, mock_llm, mock_agent_cls, mock_emitter, mock_controller, agent_manager, session):
        # Setup mocks - configure methods to be async
        mock_browser = AsyncMock()
        # Ensure create_browser is an AsyncMock so calling it returns a coroutine
        mock_controller.create_browser = AsyncMock(return_value=mock_browser)
        mock_controller.get_debug_port.return_value = 9222
        mock_controller.get_cdp_endpoint.return_value = "ws://localhost:9222"
        mock_controller.check_gcp_login_status = AsyncMock(return_value=False)

        # Configure emitter async methods
        mock_emitter.emit_browser_ready = AsyncMock()
        mock_emitter.emit_login_required = AsyncMock()

        mock_page = AsyncMock()
        mock_browser.get_current_page.return_value = mock_page
        
        # Execute
        await agent_manager.start_session(session)
        
        # Verify
        mock_controller.create_browser.assert_called_once()
        mock_emitter.emit_browser_ready.assert_called_once_with(cdp_port=9222, ws_endpoint="ws://localhost:9222")
        mock_page.goto.assert_called_once_with('https://console.cloud.google.com')
        mock_emitter.emit_login_required.assert_called_once()
        assert agent_manager.current_session == session
        assert agent_manager.browser == mock_browser

    @patch('apps.agents.services.agent_manager.browser_controller')
    @patch('apps.agents.services.agent_manager.event_emitter')
    async def test_initialize_browser_failure(self, mock_emitter, mock_controller, agent_manager, session):
        # Configure create_browser to fail asynchronously
        mock_controller.create_browser = AsyncMock(side_effect=Exception("Browser failed"))
        
        with pytest.raises(Exception, match="Browser failed"):
            await agent_manager.initialize_browser(session)

    @patch('apps.agents.services.agent_manager.browser_controller')
    @patch('apps.agents.services.agent_manager.event_emitter')
    @patch('browser_use.Agent')
    @patch('langchain_google_vertexai.ChatVertexAI')
    @patch('apps.chat.services.chat_logger.chat_logger')
    async def test_execute_task_success(self, mock_chat_logger, mock_llm, mock_agent_cls, mock_emitter, mock_controller, agent_manager, session, task):
        # Setup state
        agent_manager.browser = AsyncMock()
        agent_manager.current_session = session
        
        # Configure emitter async methods
        mock_emitter.emit_task_started = AsyncMock()
        
        # Setup mock agent
        mock_agent_instance = AsyncMock()
        mock_agent_cls.return_value = mock_agent_instance
        mock_agent_instance.run.return_value = {'summary': 'Success'}
        
        # Execute
        result = await agent_manager.execute_task(task)
        
        # Verify
        assert result['success'] is True
        assert result['summary'] == 'Success'
        assert agent_manager.state == agent_manager.STATE_COMPLETED
        mock_emitter.emit_task_started.assert_called_once()
        mock_agent_instance.run.assert_called_once()
        mock_chat_logger.log_user_command.assert_called_once()

    @patch('apps.agents.services.agent_manager.browser_controller')
    @patch('apps.agents.services.agent_manager.event_emitter')
    async def test_execute_task_no_browser(self, mock_emitter, mock_controller, agent_manager, task):
        agent_manager.browser = None
        
        result = await agent_manager.execute_task(task)
        
        assert result['success'] is False
        assert "Browser has not been started" in result['error']

    async def test_pause_resume(self, agent_manager):
        agent_manager.state = agent_manager.STATE_RUNNING
        agent_manager.current_task = MagicMock()
        agent_manager.current_task.id = 1
        
        # Use AsyncMock for the event emitter to support await
        with patch('apps.agents.services.agent_manager.event_emitter', new_callable=AsyncMock) as mock_emitter:
            await agent_manager.pause_execution()
            assert agent_manager.state == agent_manager.STATE_PAUSED
            assert not agent_manager._pause_event.is_set()
            mock_emitter.emit_task_paused.assert_called_once()
            
            await agent_manager.resume_execution()
            assert agent_manager.state == agent_manager.STATE_RUNNING
            assert agent_manager._pause_event.is_set()
            mock_emitter.emit_task_resumed.assert_called_once()

    async def test_pause_not_running(self, agent_manager):
        agent_manager.state = agent_manager.STATE_IDLE
        with pytest.raises(AgentNotRunningError):
            await agent_manager.pause_execution()

    @patch('apps.agents.services.agent_manager.browser_controller', new_callable=AsyncMock)
    async def test_stop_session(self, mock_controller, agent_manager):
        agent_manager.agent = MagicMock()
        agent_manager.browser = MagicMock()
        agent_manager.state = agent_manager.STATE_RUNNING
        
        await agent_manager.stop_session()
        
        assert agent_manager.agent is None
        assert agent_manager.browser is None
        assert agent_manager.state == agent_manager.STATE_IDLE
        mock_controller.close.assert_called_once()


@pytest.mark.django_db
class TestBrowserController:

    @patch('browser_use.Browser')
    async def test_create_browser(self, mock_browser_cls, browser_controller):
        mock_browser_instance = AsyncMock()
        mock_browser_cls.return_value = mock_browser_instance
        
        browser = await browser_controller.create_browser("/tmp/profile")
        
        assert browser == mock_browser_instance
        mock_browser_cls.assert_called_once()
        call_args = mock_browser_cls.call_args
        assert call_args.kwargs['user_data_dir'] == "/tmp/profile"
        assert call_args.kwargs['keep_alive'] is True

    async def test_check_gcp_login_status(self, browser_controller):
        browser_controller.browser = AsyncMock()
        page = MagicMock()
        browser_controller.browser.get_current_page.return_value = page
        
        # Case 1: Not logged in
        page.url = "https://console.cloud.google.com/welcome"
        assert await browser_controller.check_gcp_login_status() is False
        
        # Case 2: Logged in
        page.url = "https://console.cloud.google.com/home/dashboard"
        assert await browser_controller.check_gcp_login_status() is True


class TestEventEmitter:
    
    @patch('apps.agents.services.event_emitter.get_channel_layer')
    async def test_emit_event(self, mock_get_layer, event_emitter):
        mock_layer = AsyncMock()
        mock_get_layer.return_value = mock_layer
        event_emitter.channel_layer = mock_layer
        
        await event_emitter.emit_thinking("thinking...")
        
        mock_layer.group_send.assert_called_once()
        call_args = mock_layer.group_send.call_args
        assert call_args[0][0] == 'agent_updates'
        payload = call_args[0][1]
        assert payload['event_type'] == 'agent.thinking'
        assert payload['payload']['thought'] == 'thinking...'


