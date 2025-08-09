"""
Sample Prior Authorization Rules for Demo Purposes

This file contains examples of PA requirements that would be extracted
from payer websites. Used for demonstration and testing.
"""

from app.models.pa_models import PARequirement, PAStatus

# Sample PA requirements for different payers and scenarios

# Anthem PA Requirements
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

# Aetna PA Requirements
SAMPLE_AETNA_RULES = [
    # CPT 99213 - Routine office visit (NO PA required)
    PARequirement(
        cpt_code="99213",
        description="Established patient office visit, 20-29 minutes",
        payer="Aetna",
        status=PAStatus.NOT_REQUIRED,
        criteria=None,
        documentation_required=None,
        url="https://www.aetna.com/health-care-professionals/precertification/precertification-lists.html",
        last_updated="2024-01-15"
    ),
    
    # CPT 70553 - MRI Brain (REQUIRES precertification)
    PARequirement(
        cpt_code="70553",
        description="MRI Brain with and without contrast",
        payer="Aetna",
        status=PAStatus.REQUIRED,
        criteria=[
            "Clinical indication must support medical necessity",
            "Conservative treatment attempted when appropriate",
            "Prior imaging reviewed when available",
            "Specific neurological symptoms documented"
        ],
        documentation_required=[
            "Physician order with specific indication",
            "Clinical notes with neurological examination",
            "Previous imaging reports if applicable",
            "Documentation of failed conservative treatment"
        ],
        url="https://www.aetna.com/cpb/medical/data/300_399/0325.html",
        last_updated="2024-01-15"
    ),
    
    # CPT 97110 - Physical Therapy (may require precertification)
    PARequirement(
        cpt_code="97110",
        description="Therapeutic procedure, group (2 or more individuals)",
        payer="Aetna",
        status=PAStatus.REQUIRED,
        criteria=[
            "Medical necessity documented by physician",
            "Specific functional deficits identified",
            "Treatment goals clearly defined",
            "Expected duration of treatment specified"
        ],
        documentation_required=[
            "Physician referral with diagnosis",
            "Initial physical therapy evaluation",
            "Treatment plan with measurable goals",
            "Progress notes for continued treatment"
        ],
        url="https://www.aetna.com/cpb/medical/data/300_399/0325.html",
        last_updated="2024-01-15"
    )
]

# United Healthcare PA Requirements
SAMPLE_UHC_RULES = [
    # CPT 99213 - Routine office visit (NO PA required)
    PARequirement(
        cpt_code="99213",
        description="Established patient office visit, 20-29 minutes",
        payer="United Healthcare",
        status=PAStatus.NOT_REQUIRED,
        criteria=None,
        documentation_required=None,
        url="https://www.uhcprovider.com/en/prior-auth-advance-notification.html",
        last_updated="2024-01-15"
    ),
    
    # CPT 70553 - MRI Brain (REQUIRES PA)
    PARequirement(
        cpt_code="70553",
        description="MRI Brain with and without contrast",
        payer="United Healthcare",
        status=PAStatus.REQUIRED,
        criteria=[
            "Clinical symptoms support imaging necessity",
            "Previous imaging inadequate or unavailable",
            "Conservative treatment attempted when appropriate",
            "Imaging will change treatment plan"
        ],
        documentation_required=[
            "Provider clinical notes with symptoms",
            "Previous imaging reports if available",
            "Documentation of conservative treatment",
            "Specific clinical indication for contrast"
        ],
        url="https://www.uhcprovider.com/en/prior-auth-advance-notification/radiology-prior-authorization.html",
        last_updated="2024-01-15"
    ),
    
    # CPT 97110 - Physical Therapy (PA requirements reduced in 2023)
    PARequirement(
        cpt_code="97110",
        description="Therapeutic procedure, group (2 or more individuals)",
        payer="United Healthcare",
        status=PAStatus.NOT_REQUIRED,
        criteria=[
            "Gold Card program may apply to qualified providers",
            "Standard visit limits may apply without PA"
        ],
        documentation_required=None,
        url="https://www.uhcprovider.com/en/prior-auth-advance-notification.html",
        last_updated="2024-01-15"
    ),
    
    # CPT 74177 - CT Abdomen (REQUIRES PA)
    PARequirement(
        cpt_code="74177",
        description="CT Abdomen and pelvis with contrast",
        payer="United Healthcare",
        status=PAStatus.REQUIRED,
        criteria=[
            "Clinical symptoms support imaging necessity",
            "Less expensive imaging inadequate",
            "Specific indication for contrast enhancement",
            "Will impact treatment decisions"
        ],
        documentation_required=[
            "Clinical notes with abdominal symptoms",
            "Previous imaging results if available",
            "Justification for contrast use",
            "Treatment plan dependent on results"
        ],
        url="https://www.uhcprovider.com/en/prior-auth-advance-notification/radiology-prior-authorization.html",
        last_updated="2024-01-15"
    )
]

# Combined sample rules for all payers
ALL_SAMPLE_RULES = SAMPLE_ANTHEM_RULES + SAMPLE_AETNA_RULES + SAMPLE_UHC_RULES

def get_sample_rule(cpt_code: str, payer: str = "Anthem") -> PARequirement:
    """Get a sample PA rule for demonstration"""
    # Normalize payer name
    payer_normalized = payer.lower().replace(" ", "_")
    payer_map = {
        "anthem": "Anthem",
        "aetna": "Aetna", 
        "united_healthcare": "United Healthcare",
        "uhc": "United Healthcare",
        "unitedhealthcare": "United Healthcare"
    }
    
    target_payer = payer_map.get(payer_normalized, payer)
    
    # Search all rules for matching CPT and payer
    for rule in ALL_SAMPLE_RULES:
        if rule.cpt_code == cpt_code and rule.payer == target_payer:
            return rule
    
    # Return unknown status if not found
    return PARequirement(
        cpt_code=cpt_code,
        description=f"Sample lookup for {cpt_code}",
        payer=target_payer,
        status=PAStatus.UNKNOWN,
        criteria=None,
        documentation_required=None,
        url=None,
        last_updated="2024-01-15"
    )

def get_all_sample_rules_by_payer(payer: str) -> list[PARequirement]:
    """Get all sample rules for a specific payer"""
    payer_normalized = payer.lower().replace(" ", "_")
    payer_map = {
        "anthem": "Anthem",
        "aetna": "Aetna",
        "united_healthcare": "United Healthcare",
        "uhc": "United Healthcare",
        "unitedhealthcare": "United Healthcare"
    }
    
    target_payer = payer_map.get(payer_normalized, payer)
    
    return [rule for rule in ALL_SAMPLE_RULES if rule.payer == target_payer]

# Realistic PA denial scenarios for demo across multiple payers
SAMPLE_DENIAL_SCENARIOS = [
    # Anthem denials
    {
        "scenario": "CPT 70553 MRI denied - insufficient documentation",
        "payer": "Anthem",
        "cpt_code": "70553",
        "denial_reason": "CO-197: Precertification/authorization/notification absent",
        "resolution": "Submit PA request with clinical documentation showing medical necessity"
    },
    {
        "scenario": "CPT 29881 Arthroscopy denied - no conservative treatment",
        "payer": "Anthem",
        "cpt_code": "29881", 
        "denial_reason": "CO-16: Claim/service lacks information which is needed for adjudication",
        "resolution": "Provide documentation of 6+ weeks conservative treatment before resubmission"
    },
    
    # Aetna denials
    {
        "scenario": "CPT 97110 PT denied - no precertification",
        "payer": "Aetna",
        "cpt_code": "97110",
        "denial_reason": "CO-197: Precertification/authorization/notification absent",
        "resolution": "Obtain precertification with physician referral and treatment plan"
    },
    {
        "scenario": "CPT 70553 MRI denied - medical necessity not established",
        "payer": "Aetna",
        "cpt_code": "70553",
        "denial_reason": "CO-50: These are non-covered services because this is not deemed a medical necessity",
        "resolution": "Provide additional clinical documentation supporting medical necessity"
    },
    
    # United Healthcare denials
    {
        "scenario": "CPT 74177 CT denied - prior authorization missing",
        "payer": "United Healthcare",
        "cpt_code": "74177",
        "denial_reason": "CO-197: Precertification/authorization/notification absent",
        "resolution": "Submit prior authorization request with clinical justification"
    },
    {
        "scenario": "CPT 70553 MRI approved after appeal - Gold Card provider",
        "payer": "United Healthcare",
        "cpt_code": "70553",
        "denial_reason": "Initially denied for insufficient documentation",
        "resolution": "Provider qualified for Gold Card program - PA requirement waived"
    }
]

def get_denial_scenarios_by_payer(payer: str) -> list[dict]:
    """Get denial scenarios for a specific payer"""
    payer_normalized = payer.lower().replace(" ", "_")
    payer_map = {
        "anthem": "Anthem",
        "aetna": "Aetna",
        "united_healthcare": "United Healthcare",
        "uhc": "United Healthcare",
        "unitedhealthcare": "United Healthcare"
    }
    
    target_payer = payer_map.get(payer_normalized, payer)
    
    return [scenario for scenario in SAMPLE_DENIAL_SCENARIOS if scenario.get("payer") == target_payer]

def get_supported_cpt_codes() -> dict[str, list[str]]:
    """Get all CPT codes with sample data by payer"""
    result = {}
    
    for rule in ALL_SAMPLE_RULES:
        if rule.payer not in result:
            result[rule.payer] = []
        if rule.cpt_code not in result[rule.payer]:
            result[rule.payer].append(rule.cpt_code)
    
    return result