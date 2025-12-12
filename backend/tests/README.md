# Backend Tests - Layer 1: Inference Layer

This directory contains tests for Layer 1 of the backend testing plan: Inference Layer Testing.

## Test Structure

- `conftest.py` - Pytest configuration and fixtures for Django tests
- `test_inference.py` - Layer 1 inference tests covering:
  - 1.1 Authentication & Initialization
  - 1.2 Model Selection & Configuration
  - 1.3 Prompt Engineering & Response Quality
  - 1.4 Error Handling & Resilience
  - 1.5 Performance & Cost

## Running Tests

### Prerequisites

Install test dependencies:

```bash
cd backend
pip install pytest pytest-django pytest-asyncio pytest-cov
```

Or using uv (recommended):

```bash
cd backend
uv pip install pytest pytest-django pytest-asyncio pytest-cov
```

### Run All Layer 1 Tests

```bash
cd backend
pytest tests/test_inference.py -v
```

### Run Specific Test Categories

```bash
# Authentication & Initialization
pytest tests/test_inference.py::TestAuthenticationInitialization -v

# Model Selection & Configuration
pytest tests/test_inference.py::TestModelSelectionConfiguration -v

# Prompt Engineering & Response Quality
pytest tests/test_inference.py::TestPromptEngineeringResponseQuality -v

# Error Handling & Resilience
pytest tests/test_inference.py::TestErrorHandlingResilience -v

# Performance & Cost
pytest tests/test_inference.py::TestPerformanceCost -v
```

### Run with Coverage

```bash
pytest tests/test_inference.py --cov=apps.agents.services.agent_manager --cov-report=html
```

### Run Specific Test

```bash
pytest tests/test_inference.py::TestAuthenticationInitialization::test_valid_credentials_initialization -v
```

## Test Environment

Tests use:
- In-memory SQLite database (`:memory:`) for fast execution
- Mocked `ChatVertexAI` to avoid actual API calls
- Temporary credentials files for testing authentication
- Django test settings override

## Test Data

Test fixtures provide:
- `mock_service_account_credentials` - Valid service account JSON structure
- `valid_credentials_file` - Temporary valid credentials file
- `invalid_credentials_file` - Temporary invalid credentials file
- `sample_gcp_tasks` - Sample GCP automation tasks
- `edge_case_tasks` - Edge case task descriptions
- `agent_manager` - Fresh AgentManager instance

## Notes

- Tests mock the `ChatVertexAI` class to avoid making actual API calls
- Credentials are mocked and never expose real credentials
- Tests verify the structure and flow, not actual LLM responses
- Performance tests measure mock response times (should be <0.1s)

## Success Metrics

According to the testing plan, Layer 1 should achieve:
- ✅ 99%+ LLM initialization success with valid credentials
- ✅ <3s average response time for standard prompts
- ✅ Graceful error handling for all failure modes
- ✅ Zero credential leaks in logs

