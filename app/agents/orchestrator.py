from .web_scraper import WebScrapingAgent
from .document_processor import DocumentProcessor
from .extraction_agent import ExtractionAgent
from app.models.pa_models import ResearchRequest, ResearchResult, PARequirement, PAStatus
import logging

logger = logging.getLogger(__name__)

class PAOrchestrator:
    def __init__(self, anthropic_api_key: str):
        self.anthropic_api_key = anthropic_api_key
        self.document_processor = DocumentProcessor()
        self.extraction_agent = ExtractionAgent(anthropic_api_key)
    
    async def research_pa_requirements(self, request: ResearchRequest) -> ResearchResult:
        """Orchestrate the full PA research workflow"""
        try:
            logger.info(f"Starting PA research for {request.cpt_code} with {request.payer}")
            
            # Step 1: Web scraping
            async with WebScrapingAgent() as scraper:
                raw_sources = await scraper.scrape_multiple_sources(request.cpt_code)
            
            if not raw_sources:
                return self._create_unknown_result(request)
            
            # Step 2: Document processing
            processed_docs = []
            for source in raw_sources:
                processed = await self.document_processor.process_html_content(source)
                processed_docs.append(processed)
            
            # Step 3: Extraction using AI
            requirement = await self.extraction_agent.extract_pa_requirements(
                request.cpt_code, request.payer, processed_docs
            )
            
            # Calculate confidence score
            confidence_score = self._calculate_confidence(requirement, processed_docs)
            
            return ResearchResult(
                request=request,
                requirement=requirement,
                confidence_score=confidence_score,
                sources=[doc.get('url', '') for doc in processed_docs]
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
    
    def _calculate_confidence(self, requirement: PARequirement, sources: list) -> float:
        """Calculate confidence score based on sources and extracted data"""
        base_score = 0.5
        
        # Increase confidence if we have multiple sources
        source_bonus = min(len(sources) * 0.1, 0.3)
        
        # Increase confidence if we have detailed criteria
        criteria_bonus = 0.2 if requirement.criteria and len(requirement.criteria) > 0 else 0
        
        # Increase confidence if we have documentation requirements
        doc_bonus = 0.1 if requirement.documentation_required else 0
        
        return min(base_score + source_bonus + criteria_bonus + doc_bonus, 1.0)