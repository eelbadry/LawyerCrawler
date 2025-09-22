"""
Justia data provider for the lawyer scraper system
"""

import logging
from typing import List, Dict
from data_providers import LawyerDataProvider
from justia_scraper import JustiaScraper

class JustiaProvider(LawyerDataProvider):
    """Justia.com provider for immigration lawyer data"""
    
    def __init__(self, justia_scraper):
        self.justia_scraper = justia_scraper
        self.enabled = True  # Enabled by default since it's more accessible than Avvo
    
    def get_name(self) -> str:
        return "Justia.com"
    
    def is_enabled(self) -> bool:
        return self.enabled
    
    def enable(self):
        """Enable Justia provider"""
        self.enabled = True
        logging.info("Justia provider enabled")
    
    def disable(self):
        """Disable Justia provider"""
        self.enabled = False
    
    def search_lawyers(self, city: str, state: str) -> List[Dict[str, str]]:
        """Search lawyers using Justia scraper"""
        if not self.enabled:
            logging.info(f"Justia provider is disabled, skipping {city}, {state}")
            return []
        
        return self.justia_scraper.scrape_location(city, state, max_pages=2)