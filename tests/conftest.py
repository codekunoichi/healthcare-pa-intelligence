"""
Pytest configuration and fixtures
"""

import pytest
import os
from unittest.mock import Mock, AsyncMock
from httpx import AsyncClient
from fastapi.testclient import TestClient

from app.main import app
from app.models.pa_models import PARequirement, PAStatus
from app.config.payer_config import PayerConfig


@pytest.fixture
def test_api_key():
    """Test Anthropic API key"""
    return "test-anthropic-api-key"


@pytest.fixture
def sample_pa_requirement():
    """Sample PA requirement for testing"""
    return PARequirement(
        cpt_code="99213",
        description="Test office visit",
        payer="Test Payer",
        status=PAStatus.NOT_REQUIRED,
        criteria=None,
        documentation_required=None,
        url="https://test.com",
        last_updated="2024-01-15"
    )


@pytest.fixture
def test_payer_config():
    """Test payer configuration"""
    return PayerConfig(
        name="Test Payer",
        base_url="https://test-payer.com",
        pa_lookup_url="https://test-payer.com/pa-lookup",
        policy_urls=["https://test-payer.com/policies"],
        rate_limit_per_minute=60,
        timeout_seconds=30
    )


@pytest.fixture
def mock_httpx_client():
    """Mock httpx client for web scraping tests"""
    mock_client = AsyncMock()
    mock_response = Mock()
    mock_response.text = "<html><title>Test Page</title><body>Test content</body></html>"
    mock_response.status_code = 200
    mock_client.get.return_value = mock_response
    return mock_client


@pytest.fixture
def mock_anthropic_client():
    """Mock Anthropic client for AI tests"""
    mock_client = Mock()
    mock_message = Mock()
    mock_message.content = [Mock()]
    mock_message.content[0].text = '''
    {
        "status": "not_required",
        "description": "Test analysis",
        "criteria": null,
        "documentation_required": null
    }
    '''
    mock_client.messages.create.return_value = mock_message
    return mock_client


@pytest.fixture
async def async_client():
    """Async test client for API testing"""
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client


@pytest.fixture
def test_client():
    """Sync test client for API testing"""
    return TestClient(app)


@pytest.fixture(autouse=True)
def mock_env_vars(monkeypatch):
    """Mock environment variables for testing"""
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-api-key")
    monkeypatch.setenv("DEBUG", "True")


@pytest.fixture
def sample_html_content():
    """Sample HTML content for scraping tests"""
    return {
        'url': 'https://test-payer.com/pa-lookup',
        'title': 'Test PA Lookup',
        'content': 'Prior authorization required for imaging services',
        'full_text': 'Prior authorization required for imaging services like MRI and CT scans'
    }


@pytest.fixture
def sample_research_request():
    """Sample research request"""
    from app.models.pa_models import ResearchRequest
    return ResearchRequest(cpt_code="70553", payer="Anthem")


# Mock data fixtures
@pytest.fixture
def mock_scraped_data():
    """Mock scraped data for testing"""
    return [
        {
            'url': 'https://providers.anthem.com/pa-lookup',
            'title': 'Anthem PA Requirements',
            'content': 'MRI Brain requires prior authorization with medical necessity documentation',
            'full_text': 'Advanced imaging including MRI Brain (70553) requires prior authorization'
        }
    ]