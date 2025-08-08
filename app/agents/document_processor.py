from bs4 import BeautifulSoup
import re
from typing import Dict, List
import logging

logger = logging.getLogger(__name__)

class DocumentProcessor:
    def __init__(self):
        pass
    
    async def process_html_content(self, raw_content: Dict) -> Dict:
        """Process HTML content and extract clean text"""
        try:
            if 'text' not in raw_content:
                return raw_content
            
            # Clean up the text
            text = raw_content['text']
            
            # Remove excessive whitespace
            text = re.sub(r'\s+', ' ', text)
            
            # Extract sections that might contain PA information
            pa_keywords = [
                'prior authorization', 'preauthorization', 'pre-authorization',
                'precertification', 'pre-certification', 'approval required',
                'authorization required', 'prior approval'
            ]
            
            relevant_sections = []
            sentences = text.split('.')
            
            for sentence in sentences:
                if any(keyword in sentence.lower() for keyword in pa_keywords):
                    relevant_sections.append(sentence.strip())
            
            processed_content = {
                **raw_content,
                'cleaned_text': text.strip(),
                'relevant_sections': relevant_sections,
                'pa_keywords_found': [kw for kw in pa_keywords if kw in text.lower()]
            }
            
            return processed_content
            
        except Exception as e:
            logger.error(f"Error processing document: {e}")
            return {**raw_content, 'processing_error': str(e)}
    
    async def extract_cpt_mentions(self, content: Dict, cpt_code: str) -> List[str]:
        """Extract sentences that mention the specific CPT code"""
        mentions = []
        text = content.get('cleaned_text', '')
        
        # Look for CPT code mentions
        pattern = rf'\b{cpt_code}\b'
        sentences = text.split('.')
        
        for sentence in sentences:
            if re.search(pattern, sentence, re.IGNORECASE):
                mentions.append(sentence.strip())
        
        return mentions