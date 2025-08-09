"""
United Healthcare (UHC) specific Prior Authorization Strategy
"""

from typing import Dict, List
from bs4 import BeautifulSoup
import logging
from app.strategies.base_payer_strategy import BasePayerStrategy
from app.models.pa_models import PARequirement, PAStatus
import anthropic

logger = logging.getLogger(__name__)

class UnitedHealthcareStrategy(BasePayerStrategy):
    """United Healthcare specific implementation of PA research"""
    
    async def scrape_pa_requirements(self, cpt_code: str) -> List[Dict]:
        """Scrape UHC's prior authorization and advance notification requirements"""
        results = []
        
        try:
            # Primary PA lookup
            response = await self.session.get(self.config.pa_lookup_url)
            soup = BeautifulSoup(response.text, 'html.parser')
            
            relevant_content = self._extract_relevant_content(soup, cpt_code)
            
            results.append({
                'url': self.config.pa_lookup_url,
                'title': soup.find('title').text if soup.find('title') else 'UHC Prior Authorization',
                'content': relevant_content,
                'full_text': soup.get_text()[:2000]
            })
            
            # Check radiology-specific requirements
            if len(relevant_content) < 100 or self._is_imaging_code(cpt_code):
                for policy_url in self.config.policy_urls[:2]:
                    try:
                        policy_response = await self.session.get(policy_url)
                        policy_soup = BeautifulSoup(policy_response.text, 'html.parser')
                        policy_content = self._extract_relevant_content(policy_soup, cpt_code)
                        
                        if policy_content:
                            results.append({
                                'url': policy_url,
                                'title': policy_soup.find('title').text if policy_soup.find('title') else 'UHC Policy',
                                'content': policy_content,
                                'full_text': policy_soup.get_text()[:2000]
                            })
                    except Exception as e:
                        logger.warning(f"Failed to scrape UHC policy {policy_url}: {e}")
                        continue
            
            return results
            
        except Exception as e:
            logger.error(f"Error scraping UHC PA requirements: {e}")
            return []
    
    async def parse_pa_content(self, content: Dict, cpt_code: str) -> PARequirement:
        """Parse UHC content using AI extraction"""
        try:
            client = anthropic.Client(api_key=self.anthropic_api_key)
            
            prompt = self._build_uhc_extraction_prompt(cpt_code, content)
            
            response = client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=800,
                messages=[{"role": "user", "content": prompt}]
            )
            
            # Parse AI response
            extracted_info = self._parse_ai_response(response.content[0].text)
            
            # Check for Gold Card program exemptions
            if self._is_gold_card_eligible(cpt_code):
                extracted_info['description'] += ' (May be Gold Card eligible)'
            
            return PARequirement(
                cpt_code=cpt_code,
                description=extracted_info.get('description', f'UHC PA analysis for {cpt_code}'),
                payer=self.config.name,
                status=PAStatus(extracted_info.get('status', 'unknown')),
                criteria=extracted_info.get('criteria'),
                documentation_required=extracted_info.get('documentation_required'),
                url=content.get('url')
            )
            
        except Exception as e:
            logger.error(f"Error parsing UHC content: {e}")
            return await self._create_error_requirement(cpt_code, str(e))
    
    def get_pa_keywords(self) -> List[str]:
        """UHC-specific PA keywords"""
        return [
            'prior authorization', 'advance notification', 'preauthorization',
            'prior approval', 'authorization required', 'notification required',
            'gold card program', 'utilization management', 'medical necessity',
            'clinical review', 'coverage determination', 'precertification'
        ]
    
    def get_common_pa_cpt_codes(self) -> Dict[str, str]:
        """CPT codes commonly requiring PA with UHC"""
        return {
            # Advanced imaging (Over 100+ CPT codes require PA)
            '70553': 'MRI Brain - requires prior authorization',
            '72148': 'MRI Lumbar Spine - requires PA with clinical documentation',
            '73721': 'MRI Knee - requires prior authorization',
            '74177': 'CT Abdomen - requires prior authorization',
            '78815': 'PET Scan - requires oncology documentation',
            
            # Recently removed from PA requirements (as of 2023)
            '97110': 'Physical Therapy - PA requirements lifted for many codes',
            '97112': 'Neuromuscular Re-education - check current Gold Card status',
            
            # Surgical procedures
            '29881': 'Knee Arthroscopy - requires medical necessity documentation',
            '47562': 'Laparoscopic Cholecystectomy - may require PA',
            
            # DME (requirements updated frequently)
            'E0781': 'Ambulatory infusion pump - requires prior authorization',
            'E1390': 'Oxygen concentrator - requires medical necessity',
            
            # High-cost procedures
            '33533': 'Coronary bypass - requires cardiac evaluation and PA',
            '27447': 'Total knee replacement - requires medical necessity criteria',
            
            # Radiology (many codes on PA list)
            '76700': 'US Abdomen - may require PA depending on indication',
            '77067': 'Screening mammography - typically covered without PA'
        }
    
    def _build_uhc_extraction_prompt(self, cpt_code: str, content: Dict) -> str:
        """Build UHC-specific extraction prompt"""
        return f"""
You are analyzing United Healthcare's prior authorization requirements.

CPT Code: {cpt_code}
Content Source: {content.get('url', 'Unknown')}

Content to analyze:
{content.get('content', content.get('full_text', ''))}

UHC-specific context:
- UHC has eliminated PA requirements for 60+ radiology CPT codes (as of 2023)
- Gold Card program exempts qualified providers from PA for certain services
- Over 100 imaging CPT codes still require prior authorization
- Physical therapy PA requirements were reduced significantly in 2023-2024
- UHC uses both "prior authorization" and "advance notification" terminology
- Recent policy changes have streamlined many requirements

Consider recent UHC policy changes and Gold Card program when analyzing CPT {cpt_code}.

Respond in JSON format:
{{
    "status": "required|not_required|unknown",
    "description": "Brief analysis including any recent policy changes",
    "criteria": ["list of PA criteria if required"],
    "documentation_required": ["required documentation for PA"]
}}
"""
    
    def _is_imaging_code(self, cpt_code: str) -> bool:
        """Check if CPT code is for imaging services"""
        imaging_ranges = [
            (70010, 79999),  # Radiology codes
            (76000, 76999),  # Diagnostic ultrasound
        ]
        
        try:
            code_num = int(cpt_code)
            return any(start <= code_num <= end for start, end in imaging_ranges)
        except ValueError:
            return False
    
    def _is_gold_card_eligible(self, cpt_code: str) -> bool:
        """Check if code might be Gold Card program eligible"""
        # This would be updated based on UHC's current Gold Card list
        potential_gold_card_codes = [
            '97110', '97112', '97116', '97530',  # Some PT codes
            '99213', '99214', '99215',  # Office visits
            '90834', '90837',  # Behavioral health
        ]
        return cpt_code in potential_gold_card_codes
    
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
            logger.error(f"Error parsing UHC AI response: {e}")
            return {
                "status": "unknown",
                "description": "Could not parse UHC analysis",
                "criteria": None,
                "documentation_required": None
            }