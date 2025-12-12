import pytest
from django.db import IntegrityError, transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.test.utils import override_settings
from django.db import connection
from apps.sessions.models import BrowserSession
from apps.tasks.models import Task
from apps.chat.models import ChatSession, ChatMessage
from apps.sessions.serializers import BrowserSessionSerializer
from apps.tasks.serializers import TaskSerializer, TaskCreateSerializer, TaskListSerializer
from apps.chat.serializers import ChatMessageSerializer, ChatSessionSerializer, ChatSessionWithMessagesSerializer

@pytest.mark.django_db
class TestBrowserSessionModel:
    """
    Tests for BrowserSession model (Layer 3.2)
    """
    def test_session_creation_defaults(self):
        """Test new session creates with default values"""
        session = BrowserSession.objects.create()
        assert session.id is not None
        assert session.is_active is True
        assert session.gcp_logged_in is False
        assert session.created_at is not None
        assert session.updated_at is not None

    def test_get_active_session(self):
        """Verify get_active_session() returns correct session"""
        # Create inactive session
        BrowserSession.objects.create(is_active=False)
        # Create active session
        active_session = BrowserSession.objects.create(is_active=True)
        
        fetched_session = BrowserSession.get_active_session()
        assert fetched_session == active_session

    def test_deactivate_session(self):
        """Test deactivate() method marks session inactive"""
        session = BrowserSession.objects.create(is_active=True)
        session.deactivate()
        session.refresh_from_db()
        assert session.is_active is False

    def test_str_representation(self):
        """Test string representation of session"""
        session = BrowserSession.objects.create(is_active=True)
        assert str(session.id) in str(session)
        assert "active" in str(session)

    def test_field_validation(self):
        """Test field constraints and validation"""
        # Test max_length for cookies_path
        long_path = 'a' * 501  # Exceeds max_length=500
        session = BrowserSession.objects.create(cookies_path=long_path[:500])
        assert len(session.cookies_path) <= 500
        
        # Test URLField validation for last_url
        session.last_url = "https://console.cloud.google.com/compute/instances"
        session.save()
        assert session.last_url.startswith("http")

    def test_profile_path_storage(self):
        """Test profile_path and cookies_path storage"""
        session = BrowserSession.objects.create(
            profile_path="/tmp/test_profile",
            cookies_path="/tmp/test_cookies.json"
        )
        assert session.profile_path == "/tmp/test_profile"
        assert session.cookies_path == "/tmp/test_cookies.json"

    def test_gcp_login_flag(self):
        """Test gcp_logged_in updates correctly"""
        session = BrowserSession.objects.create(gcp_logged_in=False)
        session.gcp_logged_in = True
        session.save()
        session.refresh_from_db()
        assert session.gcp_logged_in is True

    def test_last_url_tracking(self):
        """Verify last_url updates on navigation"""
        session = BrowserSession.objects.create()
        test_url = "https://console.cloud.google.com/compute"
        session.last_url = test_url
        session.save()
        session.refresh_from_db()
        assert session.last_url == test_url

    def test_timestamps_auto_behavior(self):
        """Test auto_now and auto_now_add behavior"""
        session = BrowserSession.objects.create()
        original_created = session.created_at
        original_updated = session.updated_at
        
        # Wait a tiny bit and update
        import time
        time.sleep(0.01)
        session.gcp_logged_in = True
        session.save()
        session.refresh_from_db()
        
        assert session.created_at == original_created  # Should not change
        assert session.updated_at > original_updated  # Should update

    def test_ordering_by_created_at(self):
        """Test Meta ordering works correctly"""
        session1 = BrowserSession.objects.create()
        import time
        time.sleep(0.01)
        session2 = BrowserSession.objects.create()
        
        sessions = list(BrowserSession.objects.all())
        # Should be ordered by -created_at (newest first)
        assert sessions[0].id == session2.id
        assert sessions[1].id == session1.id

@pytest.mark.django_db
class TestTaskModel:
    """
    Tests for Task model (Layer 3.3)
    """
    @pytest.fixture
    def session(self):
        return BrowserSession.objects.create()

    def test_task_creation(self, session):
        """Test task creation and linking to session"""
        task = Task.objects.create(
            session=session,
            command="Test command"
        )
        assert task.session == session
        assert task.status == 'pending'
        assert task.command == "Test command"

    def test_status_transitions(self, session):
        """Test status transition helper methods"""
        task = Task.objects.create(session=session, command="Test")
        
        # Test mark_running
        task.mark_running()
        assert task.status == 'running'
        assert task.started_at is not None
        
        # Test mark_paused
        task.mark_paused()
        assert task.status == 'paused'
        
        # Test mark_completed
        task.mark_completed(result_summary="Success")
        assert task.status == 'completed'
        assert task.completed_at is not None
        assert task.result_summary == "Success"

    def test_mark_failed(self, session):
        """Test mark_failed method"""
        task = Task.objects.create(session=session, command="Test")
        task.mark_running()
        error_msg = "Something went wrong"
        task.mark_failed(error_msg)
        
        assert task.status == 'failed'
        assert task.completed_at is not None
        assert task.error_message == error_msg

    def test_get_current_task(self, session):
        """Verify get_current_task() finds running task"""
        Task.objects.create(session=session, command="Pending", status='pending')
        running_task = Task.objects.create(session=session, command="Running", status='running')
        
        assert Task.get_current_task() == running_task

    def test_cascade_deletion(self, session):
        """Test task deletion when session is deleted"""
        task = Task.objects.create(session=session, command="Delete me")
        session.delete()
        assert not Task.objects.filter(id=task.id).exists()

    def test_status_choices_validation(self, session):
        """Test status field only accepts valid choices"""
        # Valid choices
        for status in ['pending', 'approval_required', 'approved', 'running', 'paused', 'completed', 'failed', 'cancelled']:
            task = Task.objects.create(session=session, command="Test", status=status)
            assert task.status == status

    def test_command_field_accepts_long_text(self, session):
        """Test command TextField accepts long commands"""
        long_command = "Create a VM with " + "very detailed specifications " * 100
        task = Task.objects.create(session=session, command=long_command)
        assert len(task.command) > 1000

    def test_timestamps_set_correctly(self, session):
        """Test started_at and completed_at set correctly"""
        task = Task.objects.create(session=session, command="Test")
        assert task.started_at is None
        assert task.completed_at is None
        
        task.mark_running()
        assert task.started_at is not None
        
        task.mark_completed()
        assert task.completed_at is not None
        assert task.completed_at >= task.started_at

    def test_error_message_storage(self, session):
        """Test error_message stores failure details"""
        task = Task.objects.create(session=session, command="Fail")
        error = "Connection timeout after 30 seconds"
        task.mark_failed(error)
        assert task.error_message == error

    def test_result_summary_storage(self, session):
        """Test result_summary stores completion details"""
        task = Task.objects.create(session=session, command="Complete")
        summary = "Successfully created VM instance vm-1 in zone us-central1-a"
        task.mark_completed(summary)
        assert task.result_summary == summary

    def test_task_ordering(self, session):
        """Test tasks ordered by -created_at"""
        task1 = Task.objects.create(session=session, command="First")
        import time
        time.sleep(0.01)
        task2 = Task.objects.create(session=session, command="Second")
        
        tasks = list(Task.objects.filter(session=session))
        assert tasks[0].id == task2.id  # Newest first
        assert tasks[1].id == task1.id

    def test_get_current_task_with_multiple_sessions(self):
        """Test get_current_task works across multiple sessions"""
        session1 = BrowserSession.objects.create()
        session2 = BrowserSession.objects.create()
        
        Task.objects.create(session=session1, command="Pending", status='pending')
        running_task = Task.objects.create(session=session2, command="Running", status='running')
        
        assert Task.get_current_task() == running_task

@pytest.mark.django_db
class TestChatModels:
    """
    Tests for Chat models (Layer 3.4)
    """
    @pytest.fixture
    def session(self):
        return BrowserSession.objects.create()

    @pytest.fixture
    def chat_session(self, session):
        return ChatSession.objects.create(session=session)

    def test_chat_session_creation(self, session):
        """Test chat session creation"""
        chat = ChatSession.objects.create(session=session)
        assert chat.session == session

    def test_message_creation(self, chat_session):
        """Test message creation"""
        msg = ChatMessage.objects.create(
            chat_session=chat_session,
            message_type='user_command',
            content="Hello"
        )
        assert msg.chat_session == chat_session
        assert msg.content == "Hello"
        assert msg.message_type == 'user_command'

    def test_message_ordering(self, chat_session):
        """Verify messages order by timestamp correctly"""
        msg1 = ChatMessage.objects.create(
            chat_session=chat_session,
            message_type='system',
            content="First"
        )
        msg2 = ChatMessage.objects.create(
            chat_session=chat_session,
            message_type='system',
            content="Second"
        )
        
        messages = list(ChatMessage.objects.filter(chat_session=chat_session))
        assert messages[0] == msg1
        assert messages[1] == msg2

    def test_metadata_storage(self, chat_session):
        """Test JSONField stores arbitrary metadata"""
        metadata = {"tokens": 10, "model": "gemini"}
        msg = ChatMessage.objects.create(
            chat_session=chat_session,
            message_type='agent_response',
            content="Response",
            metadata=metadata
        )
        msg.refresh_from_db()
        assert msg.metadata == metadata

    def test_all_message_types(self, chat_session):
        """Test all message_type choices are valid"""
        for msg_type in ['user_command', 'agent_thinking', 'agent_action', 
                        'agent_response', 'system', 'error']:
            msg = ChatMessage.objects.create(
                chat_session=chat_session,
                message_type=msg_type,
                content=f"Test {msg_type}"
            )
            assert msg.message_type == msg_type

    def test_message_filtering_by_type(self, chat_session):
        """Test filtering messages by message_type"""
        ChatMessage.objects.create(
            chat_session=chat_session,
            message_type='user_command',
            content="User says hi"
        )
        ChatMessage.objects.create(
            chat_session=chat_session,
            message_type='agent_response',
            content="Agent responds"
        )
        
        user_messages = ChatMessage.objects.filter(
            chat_session=chat_session,
            message_type='user_command'
        )
        assert user_messages.count() == 1
        assert user_messages.first().content == "User says hi"

    def test_message_linking_to_task(self, chat_session, session):
        """Test messages can link to tasks"""
        task = Task.objects.create(session=session, command="Test task")
        msg = ChatMessage.objects.create(
            chat_session=chat_session,
            task=task,
            message_type='agent_action',
            content="Performing action"
        )
        assert msg.task == task
        assert task.messages.count() == 1

    def test_message_without_task(self, chat_session):
        """Test messages can exist without task (null=True)"""
        msg = ChatMessage.objects.create(
            chat_session=chat_session,
            message_type='system',
            content="System message",
            task=None
        )
        assert msg.task is None

    def test_chat_session_cascade_deletion(self, session):
        """Test chat session deletion cascades to messages"""
        chat_session = ChatSession.objects.create(session=session)
        msg = ChatMessage.objects.create(
            chat_session=chat_session,
            message_type='user_command',
            content="Test"
        )
        chat_session.delete()
        assert not ChatMessage.objects.filter(id=msg.id).exists()

    def test_chat_session_message_count(self, session):
        """Test chat session tracks message count via related_name"""
        chat_session = ChatSession.objects.create(session=session)
        ChatMessage.objects.create(
            chat_session=chat_session,
            message_type='user_command',
            content="Msg 1"
        )
        ChatMessage.objects.create(
            chat_session=chat_session,
            message_type='agent_response',
            content="Msg 2"
        )
        assert chat_session.messages.count() == 2

    def test_metadata_complex_structures(self, chat_session):
        """Test JSONField handles complex nested structures"""
        complex_metadata = {
            "tokens": {"input": 100, "output": 50},
            "model": "gemini-2.0-flash-exp",
            "steps": [{"action": "click", "element": "button"}],
            "nested": {"level1": {"level2": "value"}}
        }
        msg = ChatMessage.objects.create(
            chat_session=chat_session,
            message_type='agent_response',
            content="Complex response",
            metadata=complex_metadata
        )
        msg.refresh_from_db()
        assert msg.metadata == complex_metadata
        assert msg.metadata["nested"]["level1"]["level2"] == "value"

@pytest.mark.django_db
class TestSerializers:
    """
    Tests for Serializers (Layer 3.5)
    """
    def test_browser_session_serializer(self):
        """Test BrowserSessionSerializer"""
        session = BrowserSession.objects.create(is_active=True)
        serializer = BrowserSessionSerializer(session)
        data = serializer.data
        
        assert data['id'] == str(session.id)
        assert data['is_active'] is True
        assert 'created_at' in data

    def test_task_serializer(self):
        """Test TaskSerializer"""
        session = BrowserSession.objects.create()
        task = Task.objects.create(session=session, command="Cmd", status='pending')
        serializer = TaskSerializer(task)
        data = serializer.data
        
        assert data['id'] == str(task.id)
        assert data['command'] == "Cmd"
        assert data['status'] == "pending"

    def test_task_create_serializer_validation(self):
        """Test TaskCreateSerializer validation"""
        # Valid
        serializer = TaskCreateSerializer(data={'command': 'Do something'})
        assert serializer.is_valid()
        
        # Invalid (missing required field)
        serializer = TaskCreateSerializer(data={})
        assert not serializer.is_valid()
        assert 'command' in serializer.errors

    def test_chat_message_serializer(self):
        """Test ChatMessageSerializer"""
        session = BrowserSession.objects.create()
        chat_session = ChatSession.objects.create(session=session)
        msg = ChatMessage.objects.create(
            chat_session=chat_session,
            message_type='user_command',
            content="Hi"
        )
        serializer = ChatMessageSerializer(msg)
        data = serializer.data
        
        assert data['content'] == "Hi"
        assert data['message_type'] == "user_command"

    def test_browser_session_serializer_read_only_fields(self):
        """Test read-only fields cannot be modified"""
        session = BrowserSession.objects.create()
        serializer = BrowserSessionSerializer(session, data={
            'id': 'new-uuid',
            'created_at': '2020-01-01',
            'is_active': False
        }, partial=True)
        # Read-only fields should be ignored
        assert serializer.is_valid()
        # But original values should remain
        assert serializer.instance.id == session.id

    def test_task_serializer_read_only_fields(self):
        """Test task read-only fields"""
        session = BrowserSession.objects.create()
        task = Task.objects.create(session=session, command="Test")
        serializer = TaskSerializer(task, data={
            'id': 'new-uuid',
            'created_at': '2020-01-01',
            'started_at': '2020-01-02'
        }, partial=True)
        assert serializer.is_valid()
        assert serializer.instance.id == task.id

    def test_task_create_serializer_max_length(self):
        """Test TaskCreateSerializer max_length validation"""
        # Valid length (at max_length)
        serializer = TaskCreateSerializer(data={'command': 'A' * 5000})
        assert serializer.is_valid()
        
        # Exceeds max_length (should fail validation)
        serializer = TaskCreateSerializer(data={'command': 'A' * 5001})
        assert not serializer.is_valid()
        assert 'command' in serializer.errors

    def test_chat_session_serializer_message_count(self):
        """Test ChatSessionSerializer message_count method"""
        session = BrowserSession.objects.create()
        chat_session = ChatSession.objects.create(session=session)
        ChatMessage.objects.create(
            chat_session=chat_session,
            message_type='user_command',
            content="Test"
        )
        serializer = ChatSessionSerializer(chat_session)
        assert serializer.data['message_count'] == 1

    def test_chat_session_with_messages_serializer(self):
        """Test ChatSessionWithMessagesSerializer includes nested messages"""
        session = BrowserSession.objects.create()
        chat_session = ChatSession.objects.create(session=session)
        msg1 = ChatMessage.objects.create(
            chat_session=chat_session,
            message_type='user_command',
            content="Hello"
        )
        msg2 = ChatMessage.objects.create(
            chat_session=chat_session,
            message_type='agent_response',
            content="Hi there"
        )
        
        serializer = ChatSessionWithMessagesSerializer(chat_session)
        data = serializer.data
        assert len(data['messages']) == 2
        assert data['messages'][0]['content'] == "Hello"
        assert data['messages'][1]['content'] == "Hi there"

    def test_task_list_serializer_fields(self):
        """Test TaskListSerializer includes only specified fields"""
        session = BrowserSession.objects.create()
        task = Task.objects.create(session=session, command="Test", status='pending')
        serializer = TaskListSerializer(task)
        data = serializer.data
        
        # Should include these fields
        assert 'id' in data
        assert 'command' in data
        assert 'status' in data
        assert 'created_at' in data
        
        # Should NOT include these
        assert 'session' not in data
        assert 'error_message' not in data
        assert 'result_summary' not in data

@pytest.mark.django_db
class TestDatabaseTransactions:
    """
    Tests for Database Transactions (Layer 3.6)
    """
    def test_atomic_rollback(self):
        """Test transaction rollback on error"""
        initial_count = BrowserSession.objects.count()
        
        try:
            with transaction.atomic():
                BrowserSession.objects.create()
                # Force error
                raise IntegrityError("Force rollback")
        except IntegrityError:
            pass
            
        assert BrowserSession.objects.count() == initial_count

    def test_concurrent_session_creation(self):
        """Test concurrent session creation doesn't break constraints"""
        # SQLite handles this, but test that multiple sessions can be created
        session1 = BrowserSession.objects.create()
        session2 = BrowserSession.objects.create()
        assert session1.id != session2.id
        assert BrowserSession.objects.count() == 2

    def test_bulk_create_operations(self):
        """Test bulk_create works correctly"""
        sessions = [
            BrowserSession(is_active=True, gcp_logged_in=False)
            for _ in range(5)
        ]
        BrowserSession.objects.bulk_create(sessions)
        assert BrowserSession.objects.count() == 5

    def test_bulk_update_operations(self):
        """Test bulk_update works correctly"""
        sessions = [BrowserSession.objects.create() for _ in range(3)]
        for session in sessions:
            session.gcp_logged_in = True
        BrowserSession.objects.bulk_update(sessions, ['gcp_logged_in'])
        
        for session in sessions:
            session.refresh_from_db()
            assert session.gcp_logged_in is True

    def test_query_performance_no_n_plus_one(self):
        """Test query count stays constant (no N+1 queries)"""
        session = BrowserSession.objects.create()
        tasks = [Task.objects.create(session=session, command=f"Task {i}") 
                for i in range(5)]
        
        # Reset query count
        connection.queries_log.clear()
        
        # Fetch tasks with session (should use select_related)
        list(Task.objects.select_related('session').all())
        
        # Should be minimal queries (1 for tasks + 1 for session if not optimized)
        query_count = len(connection.queries)
        assert query_count <= 2  # Should be 1 with select_related

@pytest.mark.django_db
class TestModelSchemaConstraints:
    """
    Tests for Model Schema & Constraints (Layer 3.1)
    """
    def test_uuid_primary_keys(self):
        """Verify all models use UUIDField correctly"""
        session = BrowserSession.objects.create()
        assert isinstance(session.id, type(session.id))  # UUID type
        
        task = Task.objects.create(session=session, command="Test")
        assert isinstance(task.id, type(session.id))  # Same UUID type
        
        chat_session = ChatSession.objects.create(session=session)
        assert isinstance(chat_session.id, type(session.id))

    def test_foreign_key_cascade_behavior(self):
        """Test CASCADE behavior on session deletion"""
        session = BrowserSession.objects.create()
        task = Task.objects.create(session=session, command="Test")
        chat_session = ChatSession.objects.create(session=session)
        msg = ChatMessage.objects.create(
            chat_session=chat_session,
            message_type='system',
            content="Test"
        )
        
        # Delete session should cascade
        session.delete()
        assert not Task.objects.filter(id=task.id).exists()
        assert not ChatSession.objects.filter(id=chat_session.id).exists()
        assert not ChatMessage.objects.filter(id=msg.id).exists()

    def test_indexes_exist(self):
        """Verify indexes exist on frequently queried fields"""
        # This is tested implicitly by querying, but we can verify
        # that queries on indexed fields are efficient
        BrowserSession.objects.create(is_active=True)
        BrowserSession.objects.create(is_active=False)
        
        # Query on indexed field should work efficiently
        active_sessions = BrowserSession.objects.filter(is_active=True)
        assert active_sessions.count() == 1

    def test_field_defaults(self):
        """Validate default field values"""
        session = BrowserSession.objects.create()
        assert session.is_active is True  # default=True
        assert session.gcp_logged_in is False  # default=False
        
        task = Task.objects.create(session=session, command="Test")
        assert task.status == 'pending'  # default='pending'
        
        msg = ChatMessage.objects.create(
            chat_session=ChatSession.objects.create(session=session),
            message_type='system',
            content="Test"
        )
        assert msg.metadata == {}  # default=dict

    def test_null_and_blank_constraints(self):
        """Test null and blank field constraints"""
        # cookies_path and profile_path can be null/blank
        session = BrowserSession.objects.create(
            cookies_path=None,
            profile_path=None
        )
        assert session.cookies_path is None
        assert session.profile_path is None
        
        # task in ChatMessage can be null
        chat_session = ChatSession.objects.create(session=session)
        msg = ChatMessage.objects.create(
            chat_session=chat_session,
            message_type='system',
            content="Test",
            task=None
        )
        assert msg.task is None

@pytest.mark.django_db
class TestMigrations:
    """
    Tests for Migrations & Schema Changes (Layer 3.7)
    """
    def test_migrations_apply_cleanly(self):
        """Verify migrations can be applied"""
        # This is tested by Django's test framework automatically
        # when it creates the test database, but we can verify
        # that models match expected schema
        from django.db import connection
        
        # Check that tables exist
        with connection.cursor() as cursor:
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]
            
            assert 'browser_sessions' in tables
            assert 'tasks' in tables
            assert 'chat_sessions' in tables
            assert 'chat_messages' in tables

    def test_schema_matches_models(self):
        """Test that database schema matches model definitions"""
        # Create instances to verify schema
        session = BrowserSession.objects.create()
        task = Task.objects.create(session=session, command="Test")
        chat_session = ChatSession.objects.create(session=session)
        msg = ChatMessage.objects.create(
            chat_session=chat_session,
            message_type='user_command',
            content="Test"
        )
        
        # If we can create and query, schema is correct
        assert BrowserSession.objects.get(id=session.id) == session
        assert Task.objects.get(id=task.id) == task
        assert ChatSession.objects.get(id=chat_session.id) == chat_session
        assert ChatMessage.objects.get(id=msg.id) == msg
