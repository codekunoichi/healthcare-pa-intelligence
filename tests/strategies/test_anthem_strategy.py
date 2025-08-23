"""
Tests for Anthem-specific strategy
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from bs4 import BeautifulSoup

from app.strategies.anthem_strategy import AnthemStrategy
from app.models.pa_models import PARequirement, PAStatus
from app.config.payer_config import get_payer_config


class TestAnthemStrategy:
    """Test Anthem-specific PA strategy"""
    
    @pytest.fixture
    def anthem_strategy(self, test_api_key):
        """Create Anthem strategy instance"""
        config = get_payer_config("anthem")
        return AnthemStrategy(config, test_api_key)
    
    def test_anthem_strategy_initialization(self, anthem_strategy, test_api_key):
        """Test Anthem strategy initialization"""
        assert anthem_strategy.config.name == "Anthem"
        assert anthem_strategy.anthropic_api_key == test_api_key
        assert "anthem.com" in anthem_strategy.config.base_url
    
    def test_get_pa_keywords(self, anthem_strategy):
        """Test Anthem-specific PA keywords"""
        keywords = anthem_strategy.get_pa_keywords()
        
        assert isinstance(keywords, list)
        assert len(keywords) > 0
        assert "prior authorization" in keywords
        assert "preauthorization" in keywords
        assert "precertification" in keywords
        assert "medical necessity review" in keywords
    
    def test_get_common_pa_cpt_codes(self, anthem_strategy):
        """Test Anthem's common PA-required CPT codes"""
        codes = anthem_strategy.get_common_pa_cpt_codes()
        
        assert isinstance(codes, dict)
        assert len(codes) > 0
        
        # Check some expected codes
        assert "70553" in codes  # MRI Brain
        assert "29881" in codes  # Knee Arthroscopy
        assert "72148" in codes  # MRI Lumbar Spine
        
        # Check that descriptions are provided
        for code, description in codes.items():
            assert isinstance(description, str)
            assert len(description) > 0
    
    async def test_scrape_pa_requirements_success(self, anthem_strategy, mock_httpx_client):
        """Test successful scraping of Anthem PA requirements"""
        mock_response = Mock()
        mock_response.text = """
        <html>
            <title>Anthem PA Lookup</title>
            <body>
                <p>Prior authorization required for advanced imaging.</p>
                <p>MRI procedures need medical necessity documentation.</p>
            </body>
        </html>
        """
        mock_httpx_client.get.return_value = mock_response
        
        with patch.object(anthem_strategy, 'session', mock_httpx_client):
            results = await anthem_strategy.scrape_pa_requirements("70553")
        
        assert isinstance(results, list)
        assert len(results) > 0
        assert results[0]['url'] == anthem_strategy.config.pa_lookup_url
        assert 'Prior authorization' in results[0]['content']
    
    async def test_scrape_pa_requirements_with_additional_urls(self, anthem_strategy, mock_httpx_client):
        """Test scraping with additional policy URLs when primary has little content"""
        # Primary response with minimal content
        primary_response = Mock()
        primary_response.text = "<html><title>Anthem</title><body>Brief content</body></html>"
        
        # Additional policy response with more content
        policy_response = Mock()
        policy_response.text = """
        <html>
            <title>Anthem Policy</title>
            <body>
                <p>Prior authorization is required for MRI Brain procedures.</p>
                <p>Documentation must include clinical justification.</p>
            </body>
        </html>
        """
        
        # Mock different responses for different URLs
        def mock_get(url):
            if "prior-authorization-lookup-tool" in url:
                return primary_response
            else:
                return policy_response
        
        mock_httpx_client.get.side_effect = mock_get
        
        with patch.object(anthem_strategy, 'session', mock_httpx_client):
            results = await anthem_strategy.scrape_pa_requirements("70553")
        
        assert len(results) >= 2  # Primary + at least one policy URL
        assert any('Prior authorization is required' in result['content'] for result in results)
    
    async def test_scrape_pa_requirements_error_handling(self, anthem_strategy):
        """Test error handling in scraping"""
        mock_session = AsyncMock()
        mock_session.get.side_effect = Exception("Network error")
        
        with patch.object(anthem_strategy, 'session', mock_session):
            results = await anthem_strategy.scrape_pa_requirements("70553")
        
        assert results == []
    
    async def test_parse_pa_content_with_mock_ai(self, anthem_strategy, mock_anthropic_client):
        """Test parsing PA content with mocked AI response"""
        content = {
            'url': 'https://test.com',
            'content': 'MRI Brain requires prior authorization with medical necessity',
            'full_text': 'Advanced imaging like MRI Brain (70553) requires prior authorization'
        }
        
        with patch('anthropic.Client', return_value=mock_anthropic_client):
            result = await anthem_strategy.parse_pa_content(content, "70553")
        
        assert isinstance(result, PARequirement)
        assert result.cpt_code == "70553"
        assert result.payer == "Anthem"
        assert result.status == PAStatus.NOT_REQUIRED  # Based on mock response
        assert result.url == 'https://test.com'
    
    def test_build_anthem_extraction_prompt(self, anthem_strategy):
        """Test building Anthem-specific extraction prompt"""
        content = {'content': 'Test content', 'url': 'https://test.com'}
        
        prompt = anthem_strategy._build_anthem_extraction_prompt("70553", content)
        
        assert isinstance(prompt, str)
        assert "70553" in prompt
        assert "Anthem" in prompt
        assert "Test content" in prompt
        assert "JSON format" in prompt
        assert "advanced imaging" in prompt.lower()
    
    def test_parse_ai_response_valid_json(self, anthem_strategy):
        """Test parsing valid JSON response from AI"""
        response_text = '''
        Here's my analysis:
        {
            "status": "required",
            "description": "MRI Brain requires PA",
            "criteria": ["Medical necessity", "Clinical documentation"],
            "documentation_required": ["Physician notes", "Previous imaging"]
        }
        That's my assessment.
        '''
        
        result = anthem_strategy._parse_ai_response(response_text)
        
        assert isinstance(result, dict)
        assert result['status'] == 'required'
        assert result['description'] == 'MRI Brain requires PA'
        assert isinstance(result['criteria'], list)
        assert len(result['criteria']) == 2
    
    def test_parse_ai_response_invalid_json(self, anthem_strategy):
        """Test parsing invalid JSON response from AI"""
        response_text = "This is not valid JSON format"
        
        result = anthem_strategy._parse_ai_response(response_text)
        
        assert isinstance(result, dict)
        assert result['status'] == 'unknown'
        assert 'error' in result['description'].lower()
    
    def test_parse_ai_response_malformed_json(self, anthem_strategy):
        """Test parsing malformed JSON response"""
        response_text = '{"status": "required", "description": incomplete'
        
        result = anthem_strategy._parse_ai_response(response_text)
        
        assert isinstance(result, dict)
        assert result['status'] == 'unknown'
    
    async def test_parse_pa_content_error_handling(self, anthem_strategy):
        """Test error handling in content parsing"""
        content = {'url': 'https://test.com', 'content': 'Test content'}
        
        with patch('anthropic.Client') as mock_client:
            mock_client.side_effect = Exception("API error")
            
            result = await anthem_strategy.parse_pa_content(content, "70553")
        
        assert isinstance(result, PARequirement)
        assert result.status == PAStatus.UNKNOWN
        assert "Error researching" in result.description


class TestAnthemSpecificLogic:
    """Test Anthem-specific business logic"""
    
    @pytest.fixture
    def anthem_strategy(self, test_api_key):
        config = get_payer_config("anthem")
        return AnthemStrategy(config, test_api_key)
    
    def test_anthem_keywords_completeness(self, anthem_strategy):
        """Test that Anthem keywords cover expected PA terminology"""
        keywords = anthem_strategy.get_pa_keywords()
        
        expected_terms = [
            'prior authorization', 'preauthorization', 'precertification',
            'approval required', 'authorization required'
        ]
        
        for term in expected_terms:
            assert any(term in keyword for keyword in keywords), f"Missing expected term: {term}"
    
    def test_anthem_cpt_codes_include_imaging(self, anthem_strategy):
        """Test that Anthem CPT codes include common imaging procedures"""
        codes = anthem_strategy.get_common_pa_cpt_codes()
        
        imaging_codes = ['70553', '72148', '73721']  # MRI codes
        for code in imaging_codes:
            assert code in codes
            assert 'MRI' in codes[code] or 'imaging' in codes[code].lower()
    
    def test_anthem_cpt_codes_include_surgical(self, anthem_strategy):
        """Test that Anthem CPT codes include surgical procedures"""
        codes = anthem_strategy.get_common_pa_cpt_codes()
        
        surgical_codes = ['29881', '27447']  # Arthroscopy, joint replacement
        for code in surgical_codes:
            assert code in codes
            # Should have surgical-related keywords
            description = codes[code].lower()
            assert any(term in description for term in ['surgery', 'surgical', 'arthroscopy', 'replacement'])
    
    def test_anthem_routine_visits_not_required(self, anthem_strategy):
        """Test that routine office visits are not in PA-required codes"""
        codes = anthem_strategy.get_common_pa_cpt_codes()
        
        routine_codes = ['99213', '99214', '99215']
        for code in routine_codes:
            if code in codes:
                # If present, should indicate not required
                assert 'not required' in codes[code].lower() or 'typically' in codes[code].lower()