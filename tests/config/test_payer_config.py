"""
Tests for payer configuration module
"""

import pytest
from app.config.payer_config import PayerConfig, get_payer_config, get_all_payer_names, PAYER_CONFIGS


class TestPayerConfig:
    """Test PayerConfig dataclass"""
    
    def test_payer_config_creation(self):
        """Test creating a PayerConfig instance"""
        config = PayerConfig(
            name="Test Payer",
            base_url="https://test.com",
            pa_lookup_url="https://test.com/lookup",
            policy_urls=["https://test.com/policy1"],
            rate_limit_per_minute=30,
            timeout_seconds=60
        )
        
        assert config.name == "Test Payer"
        assert config.base_url == "https://test.com"
        assert config.pa_lookup_url == "https://test.com/lookup"
        assert config.policy_urls == ["https://test.com/policy1"]
        assert config.rate_limit_per_minute == 30
        assert config.timeout_seconds == 60
    
    def test_payer_config_defaults(self):
        """Test PayerConfig with default values"""
        config = PayerConfig(
            name="Test Payer",
            base_url="https://test.com",
            pa_lookup_url="https://test.com/lookup",
            policy_urls=["https://test.com/policy1"]
        )
        
        assert config.rate_limit_per_minute == 60  # default
        assert config.timeout_seconds == 30  # default


class TestPayerConfigFunctions:
    """Test payer configuration functions"""
    
    def test_get_payer_config_anthem(self):
        """Test getting Anthem configuration"""
        config = get_payer_config("anthem")
        
        assert config is not None
        assert config.name == "Anthem"
        assert "anthem.com" in config.base_url
        assert config.rate_limit_per_minute == 30
    
    def test_get_payer_config_aetna(self):
        """Test getting Aetna configuration"""
        config = get_payer_config("aetna")
        
        assert config is not None
        assert config.name == "Aetna"
        assert "aetna.com" in config.base_url
        assert config.rate_limit_per_minute == 40
    
    def test_get_payer_config_uhc(self):
        """Test getting UHC configuration"""
        config = get_payer_config("united_healthcare")
        
        assert config is not None
        assert config.name == "United Healthcare"
        assert "uhcprovider.com" in config.base_url
        assert config.rate_limit_per_minute == 50
    
    def test_get_payer_config_case_insensitive(self):
        """Test case insensitive payer name lookup"""
        config1 = get_payer_config("ANTHEM")
        config2 = get_payer_config("Anthem")
        config3 = get_payer_config("anthem")
        
        assert config1 == config2 == config3
        assert config1 is not None
    
    def test_get_payer_config_with_spaces(self):
        """Test payer name with spaces gets normalized"""
        config = get_payer_config("United Healthcare")
        
        assert config is not None
        assert config.name == "United Healthcare"
    
    def test_get_payer_config_invalid(self):
        """Test getting configuration for invalid payer"""
        config = get_payer_config("invalid_payer")
        assert config is None
    
    def test_get_payer_config_empty_string(self):
        """Test getting configuration for empty string"""
        config = get_payer_config("")
        assert config is None
    
    def test_get_payer_config_none(self):
        """Test getting configuration for None"""
        config = get_payer_config(None)
        assert config is None
    
    def test_get_all_payer_names(self):
        """Test getting all payer names"""
        payer_names = get_all_payer_names()
        
        assert isinstance(payer_names, list)
        assert len(payer_names) >= 3
        assert "Anthem" in payer_names
        assert "Aetna" in payer_names
        assert "United Healthcare" in payer_names
    
    def test_payer_configs_completeness(self):
        """Test that all configured payers have required fields"""
        for payer_key, config in PAYER_CONFIGS.items():
            assert isinstance(config.name, str)
            assert len(config.name) > 0
            
            assert isinstance(config.base_url, str)
            assert config.base_url.startswith("https://")
            
            assert isinstance(config.pa_lookup_url, str)
            assert config.pa_lookup_url.startswith("https://")
            
            assert isinstance(config.policy_urls, list)
            assert len(config.policy_urls) > 0
            
            assert isinstance(config.rate_limit_per_minute, int)
            assert config.rate_limit_per_minute > 0
            
            assert isinstance(config.timeout_seconds, int)
            assert config.timeout_seconds > 0
    
    def test_payer_config_urls_valid_format(self):
        """Test that all URLs in config are properly formatted"""
        for payer_key, config in PAYER_CONFIGS.items():
            # Base URL should be HTTPS
            assert config.base_url.startswith("https://")
            assert not config.base_url.endswith("/")  # No trailing slash
            
            # PA lookup URL should be HTTPS
            assert config.pa_lookup_url.startswith("https://")
            
            # All policy URLs should be HTTPS
            for policy_url in config.policy_urls:
                assert policy_url.startswith("https://")
    
    def test_payer_config_rate_limits_reasonable(self):
        """Test that rate limits are within reasonable bounds"""
        for payer_key, config in PAYER_CONFIGS.items():
            assert 10 <= config.rate_limit_per_minute <= 200
            assert 10 <= config.timeout_seconds <= 120