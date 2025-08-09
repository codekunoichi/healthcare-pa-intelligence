from app.models.pa_models import ResearchRequest, ResearchResult, PARequirement, PAStatus
from app.factories.payer_factory import create_payer_strategy
import logging

logger = logging.getLogger(__name__)

class PAOrchestrator:
    def __init__(self, anthropic_api_key: str):
        self.anthropic_api_key = anthropic_api_key
    
    async def research_pa_requirements(self, request: ResearchRequest) -> ResearchResult:
        """Orchestrate the full PA research workflow using payer-specific strategies"""
        try:
            logger.info(f"Starting PA research for {request.cpt_code} with {request.payer}")
            
            # Create payer-specific strategy
            strategy = create_payer_strategy(request.payer, self.anthropic_api_key)
            
            if not strategy:
                logger.error(f"No strategy available for payer: {request.payer}")
                return self._create_error_result(request, f"Unsupported payer: {request.payer}")
            
            # Use strategy to research PA requirements
            async with strategy:
                requirement = await strategy.research_cpt_code(request.cpt_code)
            
            # Calculate confidence score based on strategy results
            confidence_score = self._calculate_confidence_from_requirement(requirement)
            
            # Determine sources from requirement
            sources = [requirement.url] if requirement.url else []
            
            return ResearchResult(
                request=request,
                requirement=requirement,
                confidence_score=confidence_score,
                sources=sources
            )
            
        except Exception as e:
            logger.error(f"Error in PA research orchestration: {e}")
            return self._create_error_result(request, str(e))
    
    def _create_unknown_result(self, request: ResearchRequest) -> ResearchResult:
        """Create result when no sources found"""
        requirement = PARequirement(
            cpt_code=request.cpt_code,
            description=f"Research for {request.cpt_code}",
            payer=request.payer,
            status=PAStatus.UNKNOWN
        )
        
        return ResearchResult(
            request=request,
            requirement=requirement,
            confidence_score=0.0,
            sources=[]
        )
    
    def _create_error_result(self, request: ResearchRequest, error: str) -> ResearchResult:
        """Create result for error cases"""
        requirement = PARequirement(
            cpt_code=request.cpt_code,
            description=f"Error researching {request.cpt_code}: {error}",
            payer=request.payer,
            status=PAStatus.UNKNOWN
        )
        
        return ResearchResult(
            request=request,
            requirement=requirement,
            confidence_score=0.0,
            sources=[]
        )
    
    async def get_supported_payers(self) -> list[str]:
        """Get list of supported payers"""
        from app.factories.payer_factory import PayerStrategyFactory
        supported = PayerStrategyFactory.get_supported_payers()
        return list(supported.values())
    
    async def validate_payer(self, payer_name: str) -> bool:
        """Check if a payer is supported"""
        from app.factories.payer_factory import PayerStrategyFactory
        return PayerStrategyFactory.is_payer_supported(payer_name)
    
    def _calculate_confidence_from_requirement(self, requirement: PARequirement) -> float:
        """Calculate confidence score based on requirement details"""
        base_score = 0.6  # Higher base score for strategy-based approach
        
        # Increase confidence if status is definitive (not unknown)
        status_bonus = 0.2 if requirement.status != PAStatus.UNKNOWN else 0
        
        # Increase confidence if we have detailed criteria
        criteria_bonus = 0.1 if requirement.criteria and len(requirement.criteria) > 0 else 0
        
        # Increase confidence if we have documentation requirements
        doc_bonus = 0.1 if requirement.documentation_required else 0
        
        return min(base_score + status_bonus + criteria_bonus + doc_bonus, 1.0)