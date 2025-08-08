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
        result = await orchestrator.research_pa_requirements(request)
        return result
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