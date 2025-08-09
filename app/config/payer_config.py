"""
Payer Configuration - URLs and settings for different payers
"""

from dataclasses import dataclass
from typing import Dict, List, Optional

@dataclass
class PayerConfig:
    name: str
    base_url: str
    pa_lookup_url: str
    policy_urls: List[str]
    rate_limit_per_minute: int = 60
    timeout_seconds: int = 30

# Payer-specific configurations
PAYER_CONFIGS = {
    "anthem": PayerConfig(
        name="Anthem",
        base_url="https://providers.anthem.com",
        pa_lookup_url="https://providers.anthem.com/california-provider/claims/prior-authorization-lookup-tool",
        policy_urls=[
            "https://providers.anthem.com/california-provider/claims/prior-authorization-requirements",
            "https://providers.anthem.com/ohio-provider/resources/prior-authorization-requirements",
            "https://providers.anthem.com/new-york-provider/claims/prior-authorization-requirements"
        ],
        rate_limit_per_minute=30
    ),
    
    "aetna": PayerConfig(
        name="Aetna",
        base_url="https://www.aetna.com",
        pa_lookup_url="https://www.aetna.com/health-care-professionals/precertification/precertification-lists.html",
        policy_urls=[
            "https://www.aetna.com/health-care-professionals/clinical-policy-bulletins/medical-clinical-policy-bulletins.html",
            "https://www.aetna.com/cpb/medical/data/300_399/0325.html"  # Physical therapy policy
        ],
        rate_limit_per_minute=40
    ),
    
    "united_healthcare": PayerConfig(
        name="United Healthcare",
        base_url="https://www.uhcprovider.com",
        pa_lookup_url="https://www.uhcprovider.com/en/prior-auth-advance-notification.html",
        policy_urls=[
            "https://www.uhcprovider.com/en/prior-auth-advance-notification/radiology-prior-authorization.html",
            "https://www.uhcprovider.com/content/dam/provider/docs/public/prior-auth/pa-requirements/commercial/Commercial-Advance-Notification-Prior-Auth-Requirements-1-01-2024.pdf"
        ],
        rate_limit_per_minute=50
    )
}

def get_payer_config(payer_name: str) -> Optional[PayerConfig]:
    """Get configuration for a specific payer"""
    return PAYER_CONFIGS.get(payer_name.lower().replace(" ", "_"))

def get_all_payer_names() -> List[str]:
    """Get list of all supported payer names"""
    return [config.name for config in PAYER_CONFIGS.values()]