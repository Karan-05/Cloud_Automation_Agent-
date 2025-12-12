"""
Pytest configuration for backend tests.
Sets up Django test environment and provides fixtures for Layer 1 inference testing.
"""
import os
import json
import tempfile
from unittest.mock import Mock, patch, MagicMock
from pathlib import Path

import pytest
from django.core.management import call_command

# Configure Django settings for tests
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.development')
os.environ.setdefault('DJANGO_ALLOW_ASYNC_UNSAFE', 'true')

pytest_plugins = ['pytest_django']


@pytest.fixture(scope='session', autouse=True)
def apply_migrations(django_db_setup, django_db_blocker):
	"""Ensure the test database has up-to-date migrations."""
	with django_db_blocker.unblock():
		call_command('migrate', run_syncdb=True, verbosity=0)


@pytest.fixture(autouse=True)
def enable_db_access_for_all_tests(transactional_db):
	"""
	Allow ORM access in every test.

	The API suite issues real HTTP requests (including AsyncClient) that need
	database visibility, so we opt-in globally to avoid sqlite locking issues.
	"""
	yield


@pytest.fixture
def mock_service_account_credentials():
	"""Create a mock valid service account credentials JSON."""
	return {
		'type': 'service_account',
		'project_id': 'test-project',
		'private_key_id': 'test-key-id',
		'private_key': '-----BEGIN PRIVATE KEY-----\nMOCK_KEY\n-----END PRIVATE KEY-----\n',
		'client_email': 'test@test-project.iam.gserviceaccount.com',
		'client_id': '123456789',
		'auth_uri': 'https://accounts.google.com/o/oauth2/auth',
		'token_uri': 'https://oauth2.googleapis.com/token',
		'auth_provider_x509_cert_url': 'https://www.googleapis.com/oauth2/v1/certs',
		'client_x509_cert_url': 'https://www.googleapis.com/robot/v1/metadata/x509/test%40test-project.iam.gserviceaccount.com',
	}


@pytest.fixture
def valid_credentials_file(mock_service_account_credentials, tmp_path):
	"""Create a temporary valid credentials JSON file."""
	credentials_file = tmp_path / 'credentials.json'
	credentials_file.write_text(json.dumps(mock_service_account_credentials))
	return str(credentials_file)


@pytest.fixture
def invalid_credentials_file(tmp_path):
	"""Create a temporary invalid credentials JSON file."""
	credentials_file = tmp_path / 'invalid_credentials.json'
	credentials_file.write_text('{"invalid": "json"}')
	return str(credentials_file)


@pytest.fixture
def mock_chat_vertex_ai():
	"""Mock ChatVertexAI class for testing."""
	# Create a mock class that will be used when ChatVertexAI is imported
	with patch.dict('sys.modules', {'langchain_google_vertexai': MagicMock()}):
		mock_class = MagicMock()
		mock_instance = MagicMock()
		mock_instance.model_name = 'gemini-2.0-flash-exp'
		mock_instance.project = 'test-project'
		mock_instance.location = 'us-central1'
		mock_class.return_value = mock_instance
		
		# Patch the import in the agent_manager module
		with patch('apps.agents.services.agent_manager.ChatVertexAI', mock_class, create=True):
			yield mock_class, mock_instance


@pytest.fixture
def agent_manager():
	"""Get a fresh AgentManager instance for testing."""
	from apps.agents.services.agent_manager import AgentManager
	return AgentManager()


@pytest.fixture
def sample_gcp_tasks():
	"""Sample GCP task descriptions for testing."""
	return [
		"Create a new VM instance in Compute Engine",
		"List all storage buckets in the project",
		"Navigate to IAM & Admin and check user permissions",
		"Create a new Cloud Storage bucket named 'test-bucket'",
		"Check the status of all running Compute Engine instances",
	]


@pytest.fixture
def edge_case_tasks():
	"""Edge case task descriptions for testing."""
	return [
		"",  # Empty task
		"A" * 10000,  # Very long task
		"Navigate to Compute Engine and create a VM with the following specifications: "
		"machine type n1-standard-1, zone us-central1-a, boot disk Ubuntu 20.04, "
		"enable HTTP and HTTPS traffic, add a startup script that installs nginx, "
		"and configure firewall rules to allow port 80 and 443",  # Multi-step workflow
		"这是什么意思？",  # Non-English text
		"Task with special characters: !@#$%^&*()_+-=[]{}|;':\",./<>?",  # Special characters
	]


@pytest.fixture(autouse=True)
def reset_environment():
	"""Reset environment variables before and after each test."""
	original_env = {}
	test_env_vars = [
		'GOOGLE_APPLICATION_CREDENTIALS',
		'GOOGLE_CLOUD_PROJECT',
		'GOOGLE_CLOUD_LOCATION',
		'AGENT_MODEL',
	]

	for key in test_env_vars:
		original_env[key] = os.environ.get(key)

	yield

	# Restore original environment
	for key, value in original_env.items():
		if value is None:
			os.environ.pop(key, None)
		else:
			os.environ[key] = value
