from fastapi import APIRouter, HTTPException
from app.models.pa_models import ResearchRequest, ResearchResult
from app.agents.orchestrator import PAOrchestrator
import os
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()

# Initialize orchestrator (will need API key from environment)
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
if not ANTHROPIC_API_KEY:
    raise ValueError("ANTHROPIC_API_KEY environment variable is required")

orchestrator = PAOrchestrator(ANTHROPIC_API_KEY)

@router.post("/research", response_model=ResearchResult)
async def research_pa_requirements(request: ResearchRequest):
    """Research prior authorization requirements for a CPT code and payer"""
    try:
        # Validate payer is supported
        if not await orchestrator.validate_payer(request.payer):
            raise HTTPException(
                status_code=400, 
                detail=f"Unsupported payer: {request.payer}. Use /payers endpoint to see supported payers."
            )
        
        result = await orchestrator.research_pa_requirements(request)
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/payers")
async def get_supported_payers():
    """Get list of supported payers"""
    try:
        payers = await orchestrator.get_supported_payers()
        return {
            "supported_payers": payers,
            "total_count": len(payers)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/demo/anthem-99213")
async def demo_anthem_99213():
    """Demo endpoint showing Anthem PA research for CPT 99213"""
    request = ResearchRequest(cpt_code="99213", payer="Anthem")
    try:
        result = await orchestrator.research_pa_requirements(request)
        return {
            "demo": "Anthem CPT 99213 Research",
            "explanation": "CPT 99213 is a routine office visit that typically does not require prior authorization",
            "result": result
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/demo/multi-payer/{cpt_code}")
async def demo_multi_payer_research(cpt_code: str):
    """Demo endpoint showing PA research across multiple payers for a CPT code"""
    try:
        payers = ["Anthem", "Aetna", "United Healthcare"]
        results = {}
        
        for payer in payers:
            request = ResearchRequest(cpt_code=cpt_code, payer=payer)
            result = await orchestrator.research_pa_requirements(request)
            results[payer] = result
        
        return {
            "demo": f"Multi-payer PA research for CPT {cpt_code}",
            "cpt_code": cpt_code,
            "payers_analyzed": payers,
            "results": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/examples/sample-rules")
async def get_sample_rules():
    """Get sample PA rules for demonstration"""
    from examples.sample_pa_rules import get_supported_cpt_codes, get_all_sample_rules_by_payer
    
    try:
        supported_codes = get_supported_cpt_codes()
        sample_data = {}
        
        for payer in supported_codes.keys():
            sample_data[payer] = {
                "cpt_codes": supported_codes[payer],
                "sample_rules": [rule.dict() for rule in get_all_sample_rules_by_payer(payer)]
            }
        
        return {
            "description": "Sample PA rules for demonstration and testing",
            "payers": sample_data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))