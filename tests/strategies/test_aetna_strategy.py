"""
Tests for Aetna-specific strategy
"""

import pytest
from unittest.mock import Mock, AsyncMock, patch

from app.strategies.aetna_strategy import AetnaStrategy
from app.models.pa_models import PARequirement, PAStatus
from app.config.payer_config import get_payer_config


class TestAetnaStrategy:
    """Test Aetna-specific PA strategy"""
    
    @pytest.fixture
    def aetna_strategy(self, test_api_key):
        """Create Aetna strategy instance"""
        config = get_payer_config("aetna")
        return AetnaStrategy(config, test_api_key)
    
    def test_aetna_strategy_initialization(self, aetna_strategy, test_api_key):
        """Test Aetna strategy initialization"""
        assert aetna_strategy.config.name == "Aetna"
        assert aetna_strategy.anthropic_api_key == test_api_key
        assert "aetna.com" in aetna_strategy.config.base_url
    
    def test_get_pa_keywords(self, aetna_strategy):
        """Test Aetna-specific PA keywords"""
        keywords = aetna_strategy.get_pa_keywords()
        
        assert isinstance(keywords, list)
        assert len(keywords) > 0
        assert "precertification" in keywords  # Aetna's preferred term
        assert "prior authorization" in keywords
        assert "medical necessity" in keywords
        assert "clinical review" in keywords
        assert "coverage determination" in keywords
    
    def test_get_common_pa_cpt_codes(self, aetna_strategy):
        """Test Aetna's common PA-required CPT codes"""
        codes = aetna_strategy.get_common_pa_cpt_codes()
        
        assert isinstance(codes, dict)
        assert len(codes) > 0
        
        # Check imaging codes
        assert "70553" in codes  # MRI Brain
        assert "78815" in codes  # PET Scan
        
        # Check PT codes (Aetna has specific PT requirements)
        assert "97110" in codes  # Physical Therapy
        assert "97530" in codes  # Therapeutic Activities
        
        # Check DME codes
        assert "E0781" in codes  # Ambulatory infusion pump
        assert "E1390" in codes  # Oxygen concentrator
        
        # Verify descriptions mention precertification
        assert any("precertification" in desc.lower() for desc in codes.values())
    
    async def test_scrape_pa_requirements_success(self, aetna_strategy, mock_httpx_client):
        """Test successful scraping of Aetna PA requirements"""
        mock_response = Mock()
        mock_response.text = """
        <html>
            <title>Aetna Precertification</title>
            <body>
                <p>Precertification required for advanced imaging procedures.</p>
                <p>Physical therapy beyond standard care needs authorization.</p>
            </body>
        </html>
        """
        mock_httpx_client.get.return_value = mock_response
        
        with patch.object(aetna_strategy, 'session', mock_httpx_client):
            results = await aetna_strategy.scrape_pa_requirements("70553")
        
        assert isinstance(results, list)
        assert len(results) > 0
        assert results[0]['url'] == aetna_strategy.config.pa_lookup_url
        assert 'Precertification' in results[0]['content']
    
    async def test_scrape_with_clinical_policy_bulletins(self, aetna_strategy, mock_httpx_client):
        """Test scraping including Aetna's Clinical Policy Bulletins"""
        # Primary response with minimal content
        primary_response = Mock()
        primary_response.text = "<html><title>Aetna</title><body>Brief content</body></html>"
        
        # Clinical policy bulletin with detailed content
        cpb_response = Mock()
        cpb_response.text = """
        <html>
            <title>Aetna Clinical Policy</title>
            <body>
                <p>Physical therapy precertification requirements.</p>
                <p>Medical necessity must be documented by physician.</p>
                <p>Treatment goals must be clearly defined.</p>
            </body>
        </html>
        """
        
        def mock_get(url):
            if "precertification-lists" in url:
                return primary_response
            elif "cpb/medical" in url:
                return cpb_response
            else:
                return primary_response
        
        mock_httpx_client.get.side_effect = mock_get
        
        with patch.object(aetna_strategy, 'session', mock_httpx_client):
            results = await aetna_strategy.scrape_pa_requirements("97110")
        
        assert len(results) >= 2
        assert any('precertification requirements' in result['content'] for result in results)
    
    async def test_parse_pa_content_with_aetna_context(self, aetna_strategy, mock_anthropic_client):
        """Test parsing content with Aetna-specific context"""
        content = {
            'url': 'https://aetna.com/cpb/medical/data/300_399/0325.html',
            'content': 'Physical therapy precertification required for medical necessity',
            'full_text': 'Physical therapy services require precertification when medically necessary'
        }
        
        with patch('anthropic.Client', return_value=mock_anthropic_client):
            result = await aetna_strategy.parse_pa_content(content, "97110")
        
        assert isinstance(result, PARequirement)
        assert result.cpt_code == "97110"
        assert result.payer == "Aetna"
    
    def test_build_aetna_extraction_prompt(self, aetna_strategy):
        """Test building Aetna-specific extraction prompt"""
        content = {'content': 'Precertification test content', 'url': 'https://aetna.com'}
        
        prompt = aetna_strategy._build_aetna_extraction_prompt("97110", content)
        
        assert isinstance(prompt, str)
        assert "97110" in prompt
        assert "Aetna" in prompt
        assert "precertification" in prompt.lower()
        assert "Precertification test content" in prompt
        assert "PET, CT, and MRI" in prompt
        assert "physical therapy" in prompt.lower()
        assert "durable medical equipment" in prompt.lower()
    
    async def test_aetna_specific_error_handling(self, aetna_strategy):
        """Test Aetna-specific error handling"""
        mock_session = AsyncMock()
        mock_session.get.side_effect = Exception("Aetna website error")
        
        with patch.object(aetna_strategy, 'session', mock_session):
            results = await aetna_strategy.scrape_pa_requirements("70553")
        
        assert results == []


class TestAetnaSpecificLogic:
    """Test Aetna-specific business logic and terminology"""
    
    @pytest.fixture
    def aetna_strategy(self, test_api_key):
        config = get_payer_config("aetna")
        return AetnaStrategy(config, test_api_key)
    
    def test_aetna_prefers_precertification_terminology(self, aetna_strategy):
        """Test that Aetna uses 'precertification' as primary term"""
        keywords = aetna_strategy.get_pa_keywords()
        
        # Precertification should be first/primary term
        assert keywords[0] == "precertification"
        assert "prior authorization" in keywords
        assert "utilization management" in keywords
    
    def test_aetna_physical_therapy_focus(self, aetna_strategy):
        """Test that Aetna has specific focus on PT requirements"""
        codes = aetna_strategy.get_common_pa_cpt_codes()
        
        pt_codes = ['97110', '97112', '97530']
        for code in pt_codes:
            assert code in codes
            description = codes[code].lower()
            assert any(term in description for term in ['medical necessity', 'precertification'])
    
    def test_aetna_dme_requirements(self, aetna_strategy):
        """Test Aetna's DME precertification requirements"""
        codes = aetna_strategy.get_common_pa_cpt_codes()
        
        dme_codes = ['E0781', 'E1390']
        for code in dme_codes:
            assert code in codes
            description = codes[code].lower()
            assert 'precertification' in description or 'prior authorization' in description
    
    def test_aetna_imaging_precertification(self, aetna_strategy):
        """Test Aetna's imaging precertification requirements"""
        codes = aetna_strategy.get_common_pa_cpt_codes()
        
        imaging_codes = ['70553', '78815']
        for code in imaging_codes:
            assert code in codes
            description = codes[code]
            assert 'MRI' in description or 'PET' in description or 'imaging' in description.lower()
    
    def test_aetna_keywords_include_utilization_management(self, aetna_strategy):
        """Test that Aetna keywords include utilization management terms"""
        keywords = aetna_strategy.get_pa_keywords()
        
        um_terms = ['utilization management', 'coverage determination', 'clinical review']
        for term in um_terms:
            assert term in keywords
    
    def test_extraction_prompt_includes_aetna_specifics(self, aetna_strategy):
        """Test that extraction prompt includes Aetna-specific information"""
        content = {'content': 'test', 'url': 'test'}
        prompt = aetna_strategy._build_aetna_extraction_prompt("70553", content)
        
        aetna_specifics = [
            'precertification',
            'PET, CT, and MRI',
            'physical therapy beyond standard care',
            'durable medical equipment',
            'genetic testing'
        ]
        
        for specific in aetna_specifics:
            assert specific in prompt