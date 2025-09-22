"""
Data provider abstraction for different lawyer directory sources
"""

import logging
import time
from typing import List, Dict, Optional
from abc import ABC, abstractmethod

class LawyerDataProvider(ABC):
    """Abstract base class for lawyer data providers"""
    
    @abstractmethod
    def get_name(self) -> str:
        """Return the provider name"""
        pass
    
    @abstractmethod
    def is_enabled(self) -> bool:
        """Return whether this provider is enabled"""
        pass
    
    @abstractmethod
    def search_lawyers(self, city: str, state: str) -> List[Dict[str, str]]:
        """Search for immigration lawyers in a location"""
        pass

class MockDataProvider(LawyerDataProvider):
    """Mock data provider for testing the complete system"""
    
    def __init__(self):
        self.enabled = True
        # Sample lawyer data for testing
        self.sample_lawyers = [
            {
                "Name": "Sarah Johnson",
                "Organization Name": "Johnson Immigration Law",
                "Phone Number": "(919) 555-0123",
                "Email Address": "sarah@johnsonimmigration.com",
                "Website": "https://johnsonimmigration.com",
                "Address": "123 Main Street, Suite 100, Raleigh, NC 27601",
            },
            {
                "Name": "Michael Chen",
                "Organization Name": "Chen & Associates",
                "Phone Number": "(919) 555-0456",
                "Email Address": "mchen@chenlaw.com",
                "Website": "https://chenlaw.com",
                "Address": "456 Oak Avenue, Suite 200, Durham, NC 27707",
            },
            {
                "Name": "Maria Rodriguez",
                "Organization Name": "Rodriguez Legal Services",
                "Phone Number": "(919) 555-0789",
                "Email Address": "maria@rodriguezlegal.com",
                "Website": "https://rodriguezlegal.com",
                "Address": "789 Pine Street, Charlotte, NC 28202",
            }
        ]
    
    def get_name(self) -> str:
        return "Mock Data Provider (Demo)"
    
    def is_enabled(self) -> bool:
        return self.enabled
    
    def search_lawyers(self, city: str, state: str) -> List[Dict[str, str]]:
        """Return sample lawyers with location populated"""
        location = f"{city}, {state}"
        lawyers = []
        
        # Simulate network delay
        time.sleep(1)
        
        # Return different numbers of lawyers based on location for realism
        num_lawyers = min(len(self.sample_lawyers), max(1, len(city) % 4))  # 1-3 lawyers
        
        for i in range(num_lawyers):
            lawyer = self.sample_lawyers[i].copy()
            lawyer["Location"] = location
            # Keep the original name for proper deduplication by email
            # Remove the "practicing in" text that was causing deduplication issues
            lawyers.append(lawyer)
        
        logging.info(f"Mock provider returned {len(lawyers)} lawyers for {location}")
        return lawyers

class AvvoProvider(LawyerDataProvider):
    """Avvo.com provider (disabled by default due to blocking)"""
    
    def __init__(self, avvo_scraper):
        self.avvo_scraper = avvo_scraper
        self.enabled = False  # Disabled by default
    
    def get_name(self) -> str:
        return "Avvo.com"
    
    def is_enabled(self) -> bool:
        return self.enabled
    
    def enable(self):
        """Enable Avvo provider (use with caution)"""
        self.enabled = True
        logging.warning("Avvo provider enabled - this may result in 403 errors due to anti-bot protection")
    
    def disable(self):
        """Disable Avvo provider"""
        self.enabled = False
    
    def search_lawyers(self, city: str, state: str) -> List[Dict[str, str]]:
        """Search lawyers using Avvo scraper"""
        if not self.enabled:
            logging.info(f"Avvo provider is disabled, skipping {city}, {state}")
            return []
        
        return self.avvo_scraper.scrape_location(city, state, max_pages=3)

class GooglePlacesProvider(LawyerDataProvider):
    """Google Places API provider (requires API key)"""
    
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.enabled = bool(api_key)
    
    def get_name(self) -> str:
        return "Google Places API"
    
    def is_enabled(self) -> bool:
        return self.enabled and bool(self.api_key)
    
    def search_lawyers(self, city: str, state: str) -> List[Dict[str, str]]:
        """Search lawyers using Google Places API"""
        if not self.is_enabled():
            logging.info(f"Google Places provider not configured, skipping {city}, {state}")
            return []
        
        # TODO: Implement Google Places API integration
        # This would require the googlemaps library and API calls
        logging.info(f"Google Places API integration not yet implemented for {city}, {state}")
        return []

class ProviderManager:
    """Manages multiple data providers and their execution"""
    
    def __init__(self):
        self.providers: List[LawyerDataProvider] = []
    
    def add_provider(self, provider: LawyerDataProvider):
        """Add a data provider"""
        self.providers.append(provider)
        logging.info(f"Added provider: {provider.get_name()} (enabled: {provider.is_enabled()})")
    
    def get_enabled_providers(self) -> List[LawyerDataProvider]:
        """Get list of enabled providers"""
        return [p for p in self.providers if p.is_enabled()]
    
    def search_all_providers(self, city: str, state: str) -> List[Dict[str, str]]:
        """Search all enabled providers for lawyers"""
        all_lawyers = []
        enabled_providers = self.get_enabled_providers()
        
        if not enabled_providers:
            logging.warning("No enabled providers available")
            return []
        
        for provider in enabled_providers:
            try:
                logging.info(f"Searching {provider.get_name()} for lawyers in {city}, {state}")
                lawyers = provider.search_lawyers(city, state)
                all_lawyers.extend(lawyers)
                logging.info(f"{provider.get_name()} returned {len(lawyers)} lawyers")
            except Exception as e:
                logging.error(f"Error with provider {provider.get_name()}: {e}")
        
        return all_lawyers