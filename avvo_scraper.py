"""
Avvo-specific scraper implementation
"""

import re
import time
import logging
import requests
from typing import Dict, List, Optional
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

class AvvoScraper:
    """Scraper specifically for Avvo.com immigration lawyer listings"""
    
    def __init__(self, session: requests.Session):
        self.session = session
        self.base_url = "https://www.avvo.com"
        
        # Update session with better headers to avoid blocking
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Cache-Control': 'no-cache',
            'Pragma': 'no-cache',
            'sec-ch-ua': '"Not A(Brand";v="99", "Google Chrome";v="121", "Chromium";v="121"',
            'sec-ch-ua-mobile': '?0',
            'sec-ch-ua-platform': '"Windows"',
            'Sec-Fetch-Dest': 'document',
            'Sec-Fetch-Mode': 'navigate',
            'Sec-Fetch-Site': 'none',
            'Sec-Fetch-User': '?1',
            'Referer': 'https://www.google.com/'
        })
        
    def format_city_for_url(self, city: str) -> str:
        """Format city name for Avvo URL (lowercase, underscores)"""
        return city.lower().replace(' ', '_').replace('-', '_')
    
    def build_search_url(self, city: str, state: str) -> str:
        """Build Avvo immigration lawyer search URL for a location"""
        formatted_city = self.format_city_for_url(city)
        state_lower = state.lower()
        return f"{self.base_url}/immigration-lawyer/{state_lower}/{formatted_city}.html"
    
    def extract_lawyer_data(self, lawyer_element, location: str) -> Optional[Dict[str, str]]:
        """Extract lawyer data from a BeautifulSoup element"""
        try:
            lawyer_data = {
                'Name': '',
                'Organization Name': '',
                'Phone Number': '',
                'Email Address': 'email not found',
                'Website': '',
                'Address': '',
                'Location': location
            }
            
            # Extract lawyer name from link text or heading
            name_link = lawyer_element.find('a', href=re.compile(r'/attorneys/'))
            if name_link:
                lawyer_data['Name'] = name_link.get_text(strip=True)
            
            # Extract organization name
            org_elements = lawyer_element.find_all(text=re.compile(r'Law|Attorney|Legal|Firm|PLLC|LLC|PC|PA'))
            if org_elements:
                # Take the first organization-like text
                lawyer_data['Organization Name'] = org_elements[0].strip()
            
            # Extract phone number
            phone_link = lawyer_element.find('a', href=re.compile(r'tel:'))
            if phone_link:
                phone_text = phone_link.get_text(strip=True)
                # Extract phone number using regex
                phone_match = re.search(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', phone_text)
                if phone_match:
                    lawyer_data['Phone Number'] = phone_match.group(0)
            
            # Extract profile URL for potential email extraction
            profile_link = lawyer_element.find('a', href=re.compile(r'/attorneys/.*\.html'))
            if profile_link:
                profile_url = profile_link.get('href')
                if profile_url and not profile_url.startswith('http'):
                    profile_url = urljoin(self.base_url, profile_url)
                lawyer_data['Website'] = profile_url
            
            # Extract address information
            # Look for address patterns in the element text
            element_text = lawyer_element.get_text()
            address_patterns = [
                r'\d+\s+[A-Za-z\s]+(?:Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Drive|Dr|Way|Lane|Ln|Court|Ct|Circle|Cir|Plaza|Plz)\s*(?:,\s*Suite\s*\d+)?\s*,\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}',
                r'\d+\s+[A-Za-z\s]+,\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}',
                r'[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}'
            ]
            
            for pattern in address_patterns:
                address_match = re.search(pattern, element_text)
                if address_match:
                    lawyer_data['Address'] = address_match.group(0).strip()
                    break
            
            # Only return if we have at least a name
            if lawyer_data['Name']:
                # Use name as organization if no organization found
                if not lawyer_data['Organization Name']:
                    lawyer_data['Organization Name'] = lawyer_data['Name']
                return lawyer_data
            
        except Exception as e:
            logging.warning(f"Error extracting lawyer data: {e}")
        
        return None
    
    def scrape_page(self, url: str, location: str) -> List[Dict[str, str]]:
        """Scrape a single page of Avvo results"""
        lawyers = []
        
        try:
            logging.info(f"Fetching {url}")
            # Add longer delay and better headers for rate limiting  
            time.sleep(8)  # Longer delay to be respectful and avoid blocking
            response = self.session.get(url, timeout=30)
            
            if response.status_code == 403:
                logging.warning(f"Access denied (403) for {url}, Avvo may be blocking automated requests")
                return []
                
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find lawyer listings - they appear to be in various container elements
            # Look for elements containing lawyer information
            lawyer_elements = []
            
            # Try different selectors based on the HTML structure observed
            # Look for divs or sections that contain lawyer profile links
            potential_containers = soup.find_all(['div', 'section'], 
                                               text=re.compile(r'Immigration Lawyer|Licensed for \d+ years'))
            
            # Also look for elements with attorney profile links
            profile_links = soup.find_all('a', href=re.compile(r'/attorneys/.*\.html'))
            
            # Process profile links to find parent containers with lawyer info
            processed_urls = set()
            for link in profile_links:
                # Find the parent container that likely contains all lawyer info
                container = link.find_parent(['div', 'section', 'article'])
                if container and container not in processed_urls:
                    lawyer_data = self.extract_lawyer_data(container, location)
                    if lawyer_data:
                        lawyers.append(lawyer_data)
                        processed_urls.add(container)
            
            logging.info(f"Found {len(lawyers)} lawyers on page")
            
        except requests.exceptions.RequestException as e:
            logging.error(f"Error fetching {url}: {e}")
        except Exception as e:
            logging.error(f"Error parsing page {url}: {e}")
        
        return lawyers
    
    def scrape_location(self, city: str, state: str, max_pages: int = 3) -> List[Dict[str, str]]:
        """Scrape lawyers for a specific location (up to max_pages)"""
        location_str = f"{city}, {state}"
        all_lawyers = []
        
        # Build base URL
        base_url = self.build_search_url(city, state)
        
        for page in range(1, max_pages + 1):
            if page == 1:
                url = base_url
            else:
                # Avvo pagination (if it exists) - might need adjustment
                url = f"{base_url}?page={page}"
            
            lawyers = self.scrape_page(url, location_str)
            
            if not lawyers:
                logging.info(f"No lawyers found on page {page}, stopping pagination")
                break
            
            all_lawyers.extend(lawyers)
            
            # Rate limiting delay between pages
            if page < max_pages:
                time.sleep(2)
        
        logging.info(f"Total lawyers found for {location_str}: {len(all_lawyers)}")
        return all_lawyers
    
    def extract_email_from_profile(self, profile_url: str) -> Optional[str]:
        """Extract email from lawyer's profile page"""
        try:
            response = self.session.get(profile_url, timeout=20)
            response.raise_for_status()
            
            # Look for email patterns in the page content
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            emails = re.findall(email_pattern, response.text)
            
            if emails:
                # Return the first email found
                return emails[0]
            
        except Exception as e:
            logging.warning(f"Error extracting email from {profile_url}: {e}")
        
        return None