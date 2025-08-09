"""
Aetna-specific Prior Authorization Strategy
"""

from typing import Dict, List
from bs4 import BeautifulSoup
import logging
from app.strategies.base_payer_strategy import BasePayerStrategy
from app.models.pa_models import PARequirement, PAStatus
import anthropic

logger = logging.getLogger(__name__)

class AetnaStrategy(BasePayerStrategy):
    """Aetna-specific implementation of PA research"""
    
    async def scrape_pa_requirements(self, cpt_code: str) -> List[Dict]:
        """Scrape Aetna's precertification lists and policy bulletins"""
        results = []
        
        try:
            # Primary precertification lookup
            response = await self.session.get(self.config.pa_lookup_url)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            relevant_content = self._extract_relevant_content(soup, cpt_code)
            
            results.append({
                'url': self.config.pa_lookup_url,
                'title': soup.find('title').text if soup.find('title') else 'Aetna Precertification',
                'content': relevant_content,
                'full_text': soup.get_text()[:2000]
            })
            
            # Check clinical policy bulletins for specific procedures
            if len(relevant_content) < 100:
                for policy_url in self.config.policy_urls[:2]:
                    try:
                        policy_response = await self.session.get(policy_url)
                        policy_soup = BeautifulSoup(policy_response.text, 'html.parser')
                        policy_content = self._extract_relevant_content(policy_soup, cpt_code)
                        
                        if policy_content:
                            results.append({
                                'url': policy_url,
                                'title': policy_soup.find('title').text if policy_soup.find('title') else 'Aetna Policy',
                                'content': policy_content,
                                'full_text': policy_soup.get_text()[:2000]
                            })
                    except Exception as e:
                        logger.warning(f"Failed to scrape Aetna policy {policy_url}: {e}")
                        continue
            
            return results
            
        except Exception as e:
            logger.error(f"Error scraping Aetna PA requirements: {e}")
            return []
    
    async def parse_pa_content(self, content: Dict, cpt_code: str) -> PARequirement:
        """Parse Aetna content using AI extraction"""
        try:
            client = anthropic.Client(api_key=self.anthropic_api_key)
            
            prompt = self._build_aetna_extraction_prompt(cpt_code, content)
            
            response = client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=800,
                messages=[{"role": "user", "content": prompt}]
            )
            
            # Parse AI response
            extracted_info = self._parse_ai_response(response.content[0].text)
            
            return PARequirement(
                cpt_code=cpt_code,
                description=extracted_info.get('description', f'Aetna PA analysis for {cpt_code}'),
                payer=self.config.name,
                status=PAStatus(extracted_info.get('status', 'unknown')),
                criteria=extracted_info.get('criteria'),
                documentation_required=extracted_info.get('documentation_required'),
                url=content.get('url')
            )
            
        except Exception as e:
            logger.error(f"Error parsing Aetna content: {e}")
            return await self._create_error_requirement(cpt_code, str(e))
    
    def get_pa_keywords(self) -> List[str]:
        """Aetna-specific PA keywords"""
        return [
            'precertification', 'prior authorization', 'preauthorization',
            'prior approval', 'authorization required', 'certification required',
            'advance approval', 'medical necessity', 'clinical review',
            'utilization management', 'coverage determination'
        ]
    
    def get_common_pa_cpt_codes(self) -> Dict[str, str]:
        """CPT codes commonly requiring PA with Aetna"""
        return {
            # Advanced imaging (Aetna requires PA for most advanced imaging)
            '70553': 'MRI Brain - precertification required for medical necessity',
            '72148': 'MRI Lumbar Spine - requires clinical documentation',
            '73721': 'MRI Knee - requires prior conservative treatment',
            '78815': 'PET Scan - requires oncology documentation',
            
            # Physical Therapy (Aetna has specific PT requirements)
            '97110': 'Physical Therapy - may require PA beyond standard visits',
            '97112': 'Neuromuscular Re-education - requires medical necessity',
            '97530': 'Therapeutic Activities - may need precertification',
            
            # Surgical procedures
            '29881': 'Knee Arthroscopy - requires failed conservative therapy documentation',
            '47562': 'Laparoscopic Cholecystectomy - may require medical review',
            
            # DME (Durable Medical Equipment)
            'E0781': 'Ambulatory infusion pump - requires prior authorization',
            'E1390': 'Oxygen concentrator - requires medical necessity documentation',
            
            # Specialized procedures
            '33533': 'Coronary bypass - requires cardiac evaluation',
            '27447': 'Total knee replacement - requires medical necessity criteria'
        }
    
    def _build_aetna_extraction_prompt(self, cpt_code: str, content: Dict) -> str:
        """Build Aetna-specific extraction prompt"""
        return f"""
You are analyzing Aetna's precertification and prior authorization requirements.

CPT Code: {cpt_code}
Content Source: {content.get('url', 'Unknown')}

Content to analyze:
{content.get('content', content.get('full_text', ''))}

Aetna-specific context:
- Aetna uses "precertification" terminology more than "prior authorization"
- PET, CT, and MRI scans typically require precertification
- Physical therapy beyond standard care requires authorization
- Durable medical equipment (DME) often requires precertification
- Genetic testing and specialized surgeries require approval
- Routine office visits and basic lab work typically don't require precertification

Analyze this content and determine Aetna's precertification requirements for CPT {cpt_code}.

Respond in JSON format:
{{
    "status": "required|not_required|unknown",
    "description": "Brief analysis of Aetna's requirements",
    "criteria": ["list of precertification criteria if required"],
    "documentation_required": ["required documentation for precertification"]
}}
"""
    
    def _parse_ai_response(self, response_text: str) -> Dict:
        """Parse AI response with error handling"""
        import json
        try:
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            
            if start_idx >= 0 and end_idx > start_idx:
                json_str = response_text[start_idx:end_idx]
                return json.loads(json_str)
            else:
                raise ValueError("No JSON found in AI response")
                
        except Exception as e:
            logger.error(f"Error parsing Aetna AI response: {e}")
            return {
                "status": "unknown",
                "description": "Could not parse Aetna analysis",
                "criteria": None,
                "documentation_required": None
            }