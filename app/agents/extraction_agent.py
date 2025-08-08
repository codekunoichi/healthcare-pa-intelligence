import anthropic
from app.models.pa_models import PARequirement, PAStatus
from typing import List, Dict
import json
import logging

logger = logging.getLogger(__name__)

class ExtractionAgent:
    def __init__(self, api_key: str):
        self.client = anthropic.Client(api_key=api_key)
    
    async def extract_pa_requirements(self, cpt_code: str, payer: str, processed_docs: List[Dict]) -> PARequirement:
        """Extract structured PA requirements using Claude API"""
        try:
            # Combine all processed document content
            combined_content = self._combine_document_content(processed_docs)
            
            prompt = self._build_extraction_prompt(cpt_code, payer, combined_content)
            
            response = self.client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}]
            )
            
            # Parse the response
            extracted_data = self._parse_extraction_response(response.content[0].text)
            
            # Create PARequirement object
            requirement = PARequirement(
                cpt_code=cpt_code,
                description=extracted_data.get('description', f'Analysis for {cpt_code}'),
                payer=payer,
                status=PAStatus(extracted_data.get('status', 'unknown')),
                criteria=extracted_data.get('criteria'),
                documentation_required=extracted_data.get('documentation_required'),
                url=extracted_data.get('source_url')
            )
            
            return requirement
            
        except Exception as e:
            logger.error(f"Error in AI extraction: {e}")
            return self._create_default_requirement(cpt_code, payer)
    
    def _combine_document_content(self, processed_docs: List[Dict]) -> str:
        """Combine content from all processed documents"""
        combined = []
        
        for doc in processed_docs:
            if 'relevant_sections' in doc:
                combined.extend(doc['relevant_sections'])
            elif 'cleaned_text' in doc:
                # Take first 1000 chars if no relevant sections found
                combined.append(doc['cleaned_text'][:1000])
        
        return '\n'.join(combined)
    
    def _build_extraction_prompt(self, cpt_code: str, payer: str, content: str) -> str:
        """Build prompt for Claude to extract PA requirements"""
        return f"""
You are a healthcare RCM expert analyzing prior authorization requirements.

Task: Analyze the following content to determine if CPT code {cpt_code} requires prior authorization from {payer}.

Content to analyze:
{content}

Please provide your analysis in the following JSON format:
{{
    "status": "required" | "not_required" | "unknown",
    "description": "Brief description of the finding",
    "criteria": ["list", "of", "criteria", "if", "PA", "required"],
    "documentation_required": ["list", "of", "required", "documentation"],
    "source_url": "url if available"
}}

Healthcare context:
- CPT {cpt_code} is for office visits/evaluation and management
- Prior authorization is typically required for expensive procedures, not routine office visits
- If the content doesn't specifically mention {cpt_code} requiring PA, it likely doesn't require it

Respond only with the JSON object.
"""
    
    def _parse_extraction_response(self, response_text: str) -> Dict:
        """Parse Claude's JSON response"""
        try:
            # Extract JSON from response
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            
            if start_idx >= 0 and end_idx > start_idx:
                json_str = response_text[start_idx:end_idx]
                return json.loads(json_str)
            else:
                raise ValueError("No JSON found in response")
                
        except Exception as e:
            logger.error(f"Error parsing AI response: {e}")
            return {
                "status": "unknown",
                "description": "Error parsing AI response",
                "criteria": None,
                "documentation_required": None,
                "source_url": None
            }
    
    def _create_default_requirement(self, cpt_code: str, payer: str) -> PARequirement:
        """Create default requirement when extraction fails"""
        return PARequirement(
            cpt_code=cpt_code,
            description=f"Could not determine PA requirements for {cpt_code}",
            payer=payer,
            status=PAStatus.UNKNOWN
        )