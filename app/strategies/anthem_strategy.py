"""
Anthem-specific Prior Authorization Strategy
"""

from typing import Dict, List
from bs4 import BeautifulSoup
import logging
from app.strategies.base_payer_strategy import BasePayerStrategy
from app.models.pa_models import PARequirement, PAStatus
import anthropic

logger = logging.getLogger(__name__)

class AnthemStrategy(BasePayerStrategy):
    """Anthem-specific implementation of PA research"""
    
    async def scrape_pa_requirements(self, cpt_code: str) -> List[Dict]:
        """Scrape Anthem's PA lookup tool and policy pages"""
        results = []
        
        try:
            # Primary lookup tool
            response = await self.session.get(self.config.pa_lookup_url)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            relevant_content = self._extract_relevant_content(soup, cpt_code)
            
            results.append({
                'url': self.config.pa_lookup_url,
                'title': soup.find('title').text if soup.find('title') else 'Anthem PA Lookup',
                'content': relevant_content,
                'full_text': soup.get_text()[:2000]  # Limit text size
            })
            
            # Try additional policy URLs if primary doesn't have enough info
            if len(relevant_content) < 100:  # If not much relevant content found
                for policy_url in self.config.policy_urls[:2]:  # Limit to 2 additional URLs
                    try:
                        policy_response = await self.session.get(policy_url)
                        policy_soup = BeautifulSoup(policy_response.text, 'html.parser')
                        policy_content = self._extract_relevant_content(policy_soup, cpt_code)
                        
                        if policy_content:
                            results.append({
                                'url': policy_url,
                                'title': policy_soup.find('title').text if policy_soup.find('title') else 'Anthem Policy',
                                'content': policy_content,
                                'full_text': policy_soup.get_text()[:2000]
                            })
                    except Exception as e:
                        logger.warning(f"Failed to scrape {policy_url}: {e}")
                        continue
            
            return results
            
        except Exception as e:
            logger.error(f"Error scraping Anthem PA requirements: {e}")
            return []
    
    async def parse_pa_content(self, content: Dict, cpt_code: str) -> PARequirement:
        """Parse Anthem content using AI extraction"""
        try:
            client = anthropic.Client(api_key=self.anthropic_api_key)
            
            prompt = self._build_anthem_extraction_prompt(cpt_code, content)
            
            response = client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=800,
                messages=[{"role": "user", "content": prompt}]
            )
            
            # Parse AI response
            extracted_info = self._parse_ai_response(response.content[0].text)
            
            return PARequirement(
                cpt_code=cpt_code,
                description=extracted_info.get('description', f'Anthem PA analysis for {cpt_code}'),
                payer=self.config.name,
                status=PAStatus(extracted_info.get('status', 'unknown')),
                criteria=extracted_info.get('criteria'),
                documentation_required=extracted_info.get('documentation_required'),
                url=content.get('url')
            )
            
        except Exception as e:
            logger.error(f"Error parsing Anthem content: {e}")
            return await self._create_error_requirement(cpt_code, str(e))
    
    def get_pa_keywords(self) -> List[str]:
        """Anthem-specific PA keywords"""
        return [
            'prior authorization', 'preauthorization', 'pre-authorization',
            'precertification', 'pre-certification', 'approval required',
            'authorization required', 'prior approval', 'certification required',
            'advance notification', 'medical necessity review'
        ]
    
    def get_common_pa_cpt_codes(self) -> Dict[str, str]:
        """CPT codes commonly requiring PA with Anthem"""
        return {
            # Advanced imaging
            '70553': 'MRI Brain - requires medical necessity documentation',
            '72148': 'MRI Lumbar Spine - requires conservative treatment documentation',
            '73721': 'MRI Knee - requires clinical examination findings',
            
            # Surgical procedures
            '29881': 'Knee Arthroscopy - requires failed conservative therapy',
            '27447': 'Total Knee Replacement - requires medical necessity criteria',
            
            # Specialized procedures
            '36415': 'Collection of venous blood by venipuncture - typically not required',
            '85025': 'Blood count; complete CBC - typically not required',
            
            # High-cost procedures
            '33533': 'Coronary artery bypass - requires cardiac evaluation',
            '47562': 'Laparoscopic cholecystectomy - may require medical necessity'
        }
    
    def _build_anthem_extraction_prompt(self, cpt_code: str, content: Dict) -> str:
        """Build Anthem-specific extraction prompt"""
        return f"""
You are analyzing Anthem's prior authorization requirements.

CPT Code: {cpt_code}
Content Source: {content.get('url', 'Unknown')}

Content to analyze:
{content.get('content', content.get('full_text', ''))}

Anthem-specific context:
- Anthem typically requires PA for advanced imaging (MRI, CT, PET)
- Surgical procedures often need medical necessity documentation
- Routine office visits (99213, 99214) typically don't require PA
- Physical therapy beyond standard visits may require PA

Analyze this content and determine Anthem's PA requirements for CPT {cpt_code}.

Respond in JSON format:
{{
    "status": "required|not_required|unknown",
    "description": "Brief analysis of findings",
    "criteria": ["list of PA criteria if required"],
    "documentation_required": ["required documentation if PA needed"]
}}
"""
    
    def _parse_ai_response(self, response_text: str) -> Dict:
        """Parse AI response with error handling"""
        import json
        try:
            # Extract JSON from response
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            
            if start_idx >= 0 and end_idx > start_idx:
                json_str = response_text[start_idx:end_idx]
                return json.loads(json_str)
            else:
                raise ValueError("No JSON found in AI response")
                
        except Exception as e:
            logger.error(f"Error parsing AI response: {e}")
            return {
                "status": "unknown",
                "description": "Could not parse AI analysis",
                "criteria": None,
                "documentation_required": None
            }