"""
Base Strategy Pattern for Payer-specific Prior Authorization Logic
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional
import httpx
from bs4 import BeautifulSoup
import logging
from app.models.pa_models import PARequirement, PAStatus
from app.config.payer_config import PayerConfig

logger = logging.getLogger(__name__)

class BasePayerStrategy(ABC):
    """Abstract base class for payer-specific PA research strategies"""
    
    def __init__(self, config: PayerConfig, anthropic_api_key: str):
        self.config = config
        self.anthropic_api_key = anthropic_api_key
        self.session: Optional[httpx.AsyncClient] = None
    
    async def __aenter__(self):
        self.session = httpx.AsyncClient(
            timeout=self.config.timeout_seconds,
            headers=self._get_headers()
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.aclose()
    
    def _get_headers(self) -> Dict[str, str]:
        """Get HTTP headers for web scraping"""
        return {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive'
        }
    
    @abstractmethod
    async def scrape_pa_requirements(self, cpt_code: str) -> List[Dict]:
        """Scrape payer-specific PA requirements for a CPT code"""
        pass
    
    @abstractmethod
    async def parse_pa_content(self, content: Dict, cpt_code: str) -> PARequirement:
        """Parse scraped content into structured PA requirement"""
        pass
    
    @abstractmethod
    def get_pa_keywords(self) -> List[str]:
        """Get payer-specific keywords that indicate PA requirements"""
        pass
    
    @abstractmethod
    def get_common_pa_cpt_codes(self) -> Dict[str, str]:
        """Get commonly PA-required CPT codes for this payer"""
        pass
    
    async def research_cpt_code(self, cpt_code: str) -> PARequirement:
        """Main method to research PA requirements for a CPT code"""
        try:
            logger.info(f"Researching {cpt_code} for {self.config.name}")
            
            # Check if it's a commonly known PA-required code
            common_codes = self.get_common_pa_cpt_codes()
            if cpt_code in common_codes:
                return await self._create_known_requirement(cpt_code, common_codes[cpt_code])
            
            # Scrape website for requirements
            scraped_data = await self.scrape_pa_requirements(cpt_code)
            
            if not scraped_data:
                return await self._create_unknown_requirement(cpt_code)
            
            # Parse the scraped content
            requirement = await self.parse_pa_content(scraped_data[0], cpt_code)
            return requirement
            
        except Exception as e:
            logger.error(f"Error researching {cpt_code} for {self.config.name}: {e}")
            return await self._create_error_requirement(cpt_code, str(e))
    
    async def _create_known_requirement(self, cpt_code: str, status_info: str) -> PARequirement:
        """Create requirement for known PA codes"""
        return PARequirement(
            cpt_code=cpt_code,
            description=f"{cpt_code} - Known PA requirement",
            payer=self.config.name,
            status=PAStatus.REQUIRED,
            criteria=[status_info],
            documentation_required=["Medical necessity documentation required"],
            url=self.config.pa_lookup_url
        )
    
    async def _create_unknown_requirement(self, cpt_code: str) -> PARequirement:
        """Create requirement when status is unknown"""
        return PARequirement(
            cpt_code=cpt_code,
            description=f"PA status unknown for {cpt_code}",
            payer=self.config.name,
            status=PAStatus.UNKNOWN,
            url=self.config.pa_lookup_url
        )
    
    async def _create_error_requirement(self, cpt_code: str, error: str) -> PARequirement:
        """Create requirement for error cases"""
        return PARequirement(
            cpt_code=cpt_code,
            description=f"Error researching {cpt_code}: {error}",
            payer=self.config.name,
            status=PAStatus.UNKNOWN,
            url=self.config.pa_lookup_url
        )
    
    def _extract_relevant_content(self, soup: BeautifulSoup, cpt_code: str) -> str:
        """Extract content relevant to PA requirements"""
        pa_keywords = self.get_pa_keywords()
        
        # Get all text
        all_text = soup.get_text()
        
        # Find sentences containing PA keywords
        sentences = all_text.split('.')
        relevant_sentences = []
        
        for sentence in sentences:
            sentence_lower = sentence.lower()
            if any(keyword in sentence_lower for keyword in pa_keywords):
                relevant_sentences.append(sentence.strip())
            elif cpt_code in sentence:
                relevant_sentences.append(sentence.strip())
        
        return ' '.join(relevant_sentences[:10])  # Limit to first 10 relevant sentences