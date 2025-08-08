"""
Sample Prior Authorization Rules for Demo Purposes

This file contains examples of PA requirements that would be extracted
from payer websites. Used for demonstration and testing.
"""

from app.models.pa_models import PARequirement, PAStatus

# Sample Anthem PA requirements for different scenarios
SAMPLE_ANTHEM_RULES = [
    
    # CPT 99213 - Routine office visit (typically NO PA required)
    PARequirement(
        cpt_code="99213",
        description="Established patient office visit, 20-29 minutes",
        payer="Anthem",
        status=PAStatus.NOT_REQUIRED,
        criteria=None,
        documentation_required=None,
        url="https://providers.anthem.com/california-provider/claims/prior-authorization-lookup-tool",
        last_updated="2024-01-15"
    ),
    
    # CPT 70553 - MRI Brain (typically REQUIRES PA)
    PARequirement(
        cpt_code="70553",
        description="MRI Brain with and without contrast",
        payer="Anthem",
        status=PAStatus.REQUIRED,
        criteria=[
            "Medical necessity must be documented",
            "Conservative treatment attempted for 6 weeks minimum",
            "Specific clinical indications must be present",
            "Previous imaging results must be provided if available"
        ],
        documentation_required=[
            "Physician order with diagnosis",
            "Clinical notes supporting medical necessity",
            "Previous conservative treatment documentation",
            "Prior imaging reports if applicable"
        ],
        url="https://providers.anthem.com/california-provider/claims/prior-authorization-lookup-tool",
        last_updated="2024-01-15"
    ),
    
    # CPT 29881 - Arthroscopy knee (may require PA depending on criteria)
    PARequirement(
        cpt_code="29881",
        description="Arthroscopy, knee, surgical; with meniscectomy",
        payer="Anthem",
        status=PAStatus.REQUIRED,
        criteria=[
            "Failed conservative therapy for minimum 6 weeks",
            "Documented mechanical symptoms (locking, catching)",
            "MRI confirming meniscal tear appropriate for arthroscopic treatment",
            "No contraindications to surgery"
        ],
        documentation_required=[
            "Orthopedic evaluation with physical exam findings",
            "MRI report confirming meniscal pathology",
            "Documentation of conservative treatment failure",
            "Surgical plan and expected outcomes"
        ],
        url="https://providers.anthem.com/california-provider/claims/prior-authorization-lookup-tool",
        last_updated="2024-01-15"
    )
]

def get_sample_rule(cpt_code: str, payer: str = "Anthem") -> PARequirement:
    """Get a sample PA rule for demonstration"""
    for rule in SAMPLE_ANTHEM_RULES:
        if rule.cpt_code == cpt_code and rule.payer == payer:
            return rule
    
    # Return unknown status if not found
    return PARequirement(
        cpt_code=cpt_code,
        description=f"Sample lookup for {cpt_code}",
        payer=payer,
        status=PAStatus.UNKNOWN,
        criteria=None,
        documentation_required=None,
        url=None,
        last_updated="2024-01-15"
    )

# Realistic PA denial scenarios for demo
SAMPLE_DENIAL_SCENARIOS = [
    {
        "scenario": "CPT 70553 MRI denied - insufficient documentation",
        "cpt_code": "70553",
        "denial_reason": "CO-197: Precertification/authorization/notification absent",
        "resolution": "Submit PA request with clinical documentation showing medical necessity"
    },
    {
        "scenario": "CPT 29881 Arthroscopy denied - no conservative treatment",
        "cpt_code": "29881", 
        "denial_reason": "CO-16: Claim/service lacks information which is needed for adjudication",
        "resolution": "Provide documentation of 6+ weeks conservative treatment before resubmission"
    }
]