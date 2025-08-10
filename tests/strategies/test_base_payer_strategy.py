"""
Tests for base payer strategy
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch
from bs4 import BeautifulSoup

from app.strategies.base_payer_strategy import BasePayerStrategy
from app.models.pa_models import PARequirement, PAStatus
from app.config.payer_config import PayerConfig


class TestPayerStrategy(BasePayerStrategy):
    """Test implementation of BasePayerStrategy"""
    
    async def scrape_pa_requirements(self, cpt_code: str):
        return [{"test": "data", "url": "https://test.com"}]
    
    async def parse_pa_content(self, content, cpt_code: str):
        return PARequirement(
            cpt_code=cpt_code,
            description=f"Test requirement for {cpt_code}",
            payer=self.config.name,
            status=PAStatus.NOT_REQUIRED
        )
    
    def get_pa_keywords(self):
        return ["prior authorization", "precertification"]
    
    def get_common_pa_cpt_codes(self):
        return {"70553": "MRI Brain requires PA"}


class TestBasePayerStrategy:
    """Test BasePayerStrategy abstract base class"""
    
    @pytest.fixture
    def test_strategy(self, test_payer_config, test_api_key):
        """Create test strategy instance"""
        return TestPayerStrategy(test_payer_config, test_api_key)
    
    def test_strategy_initialization(self, test_strategy, test_payer_config, test_api_key):
        """Test strategy initialization"""
        assert test_strategy.config == test_payer_config
        assert test_strategy.anthropic_api_key == test_api_key
        assert test_strategy.session is None
    
    def test_get_headers(self, test_strategy):
        """Test HTTP headers generation"""
        headers = test_strategy._get_headers()
        
        assert isinstance(headers, dict)
        assert "User-Agent" in headers
        assert "Accept" in headers
        assert "Mozilla" in headers["User-Agent"]
    
    async def test_context_manager_enter_exit(self, test_strategy):
        """Test async context manager functionality"""
        async with test_strategy as strategy:
            assert strategy.session is not None
            assert hasattr(strategy.session, 'get')
        
        # Session should be closed after exit
        # Note: We can't directly test if session is closed without implementation details
    
    async def test_research_cpt_code_common_code(self, test_strategy):
        """Test research for commonly known PA-required code"""
        result = await test_strategy.research_cpt_code("70553")
        
        assert isinstance(result, PARequirement)
        assert result.cpt_code == "70553"
        assert result.payer == test_strategy.config.name
        assert result.status == PAStatus.REQUIRED
        assert result.criteria is not None
        assert len(result.criteria) > 0
    
    async def test_research_cpt_code_unknown_code(self, test_strategy):
        """Test research for unknown CPT code"""
        with patch.object(test_strategy, 'scrape_pa_requirements') as mock_scrape:
            mock_scrape.return_value = []
            
            result = await test_strategy.research_cpt_code("99999")
            
            assert isinstance(result, PARequirement)
            assert result.cpt_code == "99999"
            assert result.status == PAStatus.UNKNOWN
    
    async def test_research_cpt_code_with_scraping(self, test_strategy):
        """Test research that requires scraping"""
        result = await test_strategy.research_cpt_code("99213")
        
        assert isinstance(result, PARequirement)
        assert result.cpt_code == "99213"
        assert result.payer == test_strategy.config.name
    
    async def test_research_cpt_code_error_handling(self, test_strategy):
        """Test error handling in research method"""
        with patch.object(test_strategy, 'scrape_pa_requirements') as mock_scrape:
            mock_scrape.side_effect = Exception("Test error")
            
            result = await test_strategy.research_cpt_code("99213")
            
            assert isinstance(result, PARequirement)
            assert result.status == PAStatus.UNKNOWN
            assert "Error researching" in result.description
    
    def test_extract_relevant_content_with_keywords(self, test_strategy):
        """Test content extraction with PA keywords"""
        html = """
        <html>
            <body>
                <p>Prior authorization is required for MRI procedures.</p>
                <p>Regular office visits do not need precertification.</p>
                <p>Some other unrelated content here.</p>
            </body>
        </html>
        """
        soup = BeautifulSoup(html, 'html.parser')
        
        content = test_strategy._extract_relevant_content(soup, "70553")
        
        assert "prior authorization" in content.lower()
        assert "precertification" in content.lower()
    
    def test_extract_relevant_content_with_cpt_code(self, test_strategy):
        """Test content extraction when CPT code is mentioned"""
        html = """
        <html>
            <body>
                <p>CPT code 70553 requires special approval.</p>
                <p>Some other content without keywords.</p>
            </body>
        </html>
        """
        soup = BeautifulSoup(html, 'html.parser')
        
        content = test_strategy._extract_relevant_content(soup, "70553")
        
        assert "70553" in content
        assert "special approval" in content
    
    def test_extract_relevant_content_limits_sentences(self, test_strategy):
        """Test that content extraction limits to 10 sentences"""
        sentences = ["Prior authorization required." for _ in range(15)]
        html = f"<html><body>{''.join([f'<p>{s}</p>' for s in sentences])}</body></html>"
        soup = BeautifulSoup(html, 'html.parser')
        
        content = test_strategy._extract_relevant_content(soup, "70553")
        
        # Should limit to first 10 sentences
        sentence_count = content.count("Prior authorization required.")
        assert sentence_count <= 10
    
    async def test_create_known_requirement(self, test_strategy):
        """Test creating requirement for known PA codes"""
        result = await test_strategy._create_known_requirement("70553", "Test status")
        
        assert isinstance(result, PARequirement)
        assert result.cpt_code == "70553"
        assert result.status == PAStatus.REQUIRED
        assert "Test status" in result.criteria
        assert result.url == test_strategy.config.pa_lookup_url
    
    async def test_create_unknown_requirement(self, test_strategy):
        """Test creating requirement for unknown status"""
        result = await test_strategy._create_unknown_requirement("99999")
        
        assert isinstance(result, PARequirement)
        assert result.cpt_code == "99999"
        assert result.status == PAStatus.UNKNOWN
        assert "unknown" in result.description.lower()
    
    async def test_create_error_requirement(self, test_strategy):
        """Test creating requirement for error cases"""
        result = await test_strategy._create_error_requirement("99213", "Test error message")
        
        assert isinstance(result, PARequirement)
        assert result.cpt_code == "99213"
        assert result.status == PAStatus.UNKNOWN
        assert "Test error message" in result.description


class TestAbstractMethods:
    """Test that BasePayerStrategy abstract methods must be implemented"""
    
    def test_cannot_instantiate_base_strategy_directly(self, test_payer_config, test_api_key):
        """Test that BasePayerStrategy cannot be instantiated directly"""
        with pytest.raises(TypeError):
            BasePayerStrategy(test_payer_config, test_api_key)
    
    def test_abstract_methods_required(self):
        """Test that abstract methods are properly defined"""
        abstract_methods = BasePayerStrategy.__abstractmethods__
        
        expected_methods = {
            'scrape_pa_requirements',
            'parse_pa_content', 
            'get_pa_keywords',
            'get_common_pa_cpt_codes'
        }
        
        assert abstract_methods == expected_methods