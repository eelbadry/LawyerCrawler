"""
Justia-specific scraper implementation for immigration lawyers
Justia is more accessible than Avvo and has 12M+ monthly visitors
"""

import re
import time
import logging
import requests
from typing import Dict, List, Optional
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

class JustiaScraper:
    """Scraper specifically for Justia.com immigration lawyer listings"""
    
    def __init__(self, session: requests.Session):
        self.session = session
        self.base_url = "https://lawyers.justia.com"
        
        # Update session with realistic headers
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
            'Cache-Control': 'no-cache',
            'Pragma': 'no-cache',
            'Referer': 'https://www.google.com/'
        })
        
    def format_city_for_url(self, city: str) -> str:
        """Format city name for Justia URL (lowercase, dashes)"""
        return city.lower().replace(' ', '-').replace('_', '-')
    
    def build_search_url(self, city: str, state: str) -> str:
        """Build Justia immigration lawyer search URL for a location"""
        formatted_city = self.format_city_for_url(city)
        state_lower = state.lower()
        # Justia URL format: /lawyers/immigration-law/{state}/{city}
        return f"{self.base_url}/lawyers/immigration-law/{state_lower}/{formatted_city}"
    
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
            
            # Extract lawyer name - look for lawyer profile links first
            name_element = lawyer_element.find('a', href=re.compile(r'/lawyer/.*'))
            if not name_element:
                # Fallback to headings or bold text that might contain names
                name_element = lawyer_element.find(['h1', 'h2', 'h3', 'h4', 'strong', 'b'])
            
            if name_element:
                name_text = name_element.get_text(strip=True)
                # Filter out common CTA/link text that isn't a lawyer name
                cta_patterns = [
                    r'^read more.*$', r'^view.*profile.*$', r'^view.*lawyer.*$', 
                    r'^profile$', r'^website$', r'^contact.*$', r'^call.*$',
                    r'^email.*$', r'^save$', r'^compare$', r'^show.*$',
                    r'^top rated.*\d+/\d+$', r'^premium$', r'^lawyer$'
                ]
                
                is_cta = any(re.match(pattern, name_text, re.IGNORECASE) for pattern in cta_patterns)
                if not is_cta and len(name_text) > 2:  # Valid lawyer names are longer than 2 chars
                    # Clean up name by removing common suffixes and descriptors
                    cleaned_name = name_text
                    # Remove rating suffixes like "- Top Rated Lawyer 10/10"
                    cleaned_name = re.sub(r'\s*-\s*Top Rated Lawyer \d+/\d+.*$', '', cleaned_name, flags=re.IGNORECASE)
                    # Remove location/title suffixes like "- Cary, NC Immigration Attorney"
                    cleaned_name = re.sub(r'\s*-\s*[A-Za-z\s]+,\s*[A-Z]{2}\s+Immigration\s+(Attorney|Lawyer).*$', '', cleaned_name, flags=re.IGNORECASE)
                    # Remove "with X years" suffixes  
                    cleaned_name = re.sub(r'\s*-\s*.* with \d+ years.*$', '', cleaned_name, flags=re.IGNORECASE)
                    # Remove other common suffixes
                    cleaned_name = re.sub(r'\s*-\s*(Attorney|Lawyer|Esq\.?).*$', '', cleaned_name, flags=re.IGNORECASE)
                    
                    # Only accept if it looks like a real name (contains letters and common name characters)
                    if re.match(r'^[A-Za-z\s\.\-\']+$', cleaned_name.strip()) and len(cleaned_name.strip()) > 2:
                        lawyer_data['Name'] = cleaned_name.strip()
            
            # Extract organization/firm name
            firm_element = lawyer_element.find(['div', 'span', 'p'], class_=re.compile(r'firm|company|practice', re.I))
            if firm_element:
                lawyer_data['Organization Name'] = firm_element.get_text(strip=True)
            else:
                # Sometimes firm name is in a different structure
                firm_text = lawyer_element.find(text=re.compile(r'Law|Attorney|Legal|Firm|PLLC|LLC|PC|PA'))
                if firm_text:
                    lawyer_data['Organization Name'] = firm_text.strip()
            
            # Extract phone number - look for tel: links first (most reliable)
            phone_element = lawyer_element.find('a', href=re.compile(r'tel:'))
            if not phone_element:
                # Search for phone patterns in text
                phone_text_elem = lawyer_element.find(text=re.compile(r'\(\d{3}\)\s?\d{3}-\d{4}|\d{3}-\d{3}-\d{4}'))
                if phone_text_elem:
                    phone_element = phone_text_elem
            
            if phone_element:
                if hasattr(phone_element, 'get') and phone_element.get('href'):
                    # It's a tel: link - extract phone from href
                    tel_href = phone_element.get('href', '')
                    digits = re.sub(r'\D', '', tel_href)  # Remove non-digits
                    if len(digits) == 10:  # US phone number
                        lawyer_data['Phone Number'] = f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
                    elif len(digits) == 11 and digits[0] == '1':  # US with country code
                        lawyer_data['Phone Number'] = f"({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
                else:
                    # It's text content
                    phone_text = str(phone_element)
                    phone_match = re.search(r'\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', phone_text)
                    if phone_match:
                        lawyer_data['Phone Number'] = phone_match.group(0)
            
            # Extract profile URL/website - use the main lawyer profile link
            profile_link = lawyer_element.find('a', href=re.compile(r'/lawyer/.*'))
            if profile_link:
                profile_url = profile_link.get('href')
                if profile_url and not profile_url.startswith('http'):
                    profile_url = urljoin(self.base_url, profile_url)
                lawyer_data['Website'] = profile_url
            
            # Extract address information - look for structured address data
            element_text = lawyer_element.get_text()
            
            # Comprehensive address patterns with proper ordering and separator handling
            address_patterns = [
                # 1. Suite with standard street type (with pipe separator): "5540 Centerview Drive | Suite 200 Raleigh, NC 27606"
                r'(\d+\s+[A-Za-z\.\s]+(?:Street|St\.?|Avenue|Ave\.?|Road|Rd\.?|Boulevard|Blvd\.?|Drive|Dr\.?|Way|Lane|Ln\.?|Court|Ct\.?|Circle|Cir\.?|Plaza|Plz\.?|Parkway|Pkwy\.?))\s*\|\s*(?:Suite|Ste\.?|Unit|#)\s*[\w\d]+\s*([A-Za-z\s]+),\s*([A-Z]{2})\s*(\d{5}(?:-\d{4})?)',
                # 2. Suite with standard street type (comma-separated): "126 N. Salem Street, Suite 204, Apex, NC 27502"
                r'(\d+\s+[A-Za-z\.\s]+(?:Street|St\.?|Avenue|Ave\.?|Road|Rd\.?|Boulevard|Blvd\.?|Drive|Dr\.?|Way|Lane|Ln\.?|Court|Ct\.?|Circle|Cir\.?|Plaza|Plz\.?|Parkway|Pkwy\.?))\s*,\s*(?:Suite|Ste\.?|Unit|#)\s*[\w\d]+\s*[\s,]*([A-Za-z\s]+),\s*([A-Z]{2})\s*(\d{5}(?:-\d{4})?)',
                # 3. Standard street type with optional comma: "410 North Boylan Ave Raleigh, NC 27603" or "123 Main St, City, ST ZIP"
                r'(\d+\s+[A-Za-z\.\s]+(?:Street|St\.?|Avenue|Ave\.?|Road|Rd\.?|Boulevard|Blvd\.?|Drive|Dr\.?|Way|Lane|Ln\.?|Court|Ct\.?|Circle|Cir\.?|Plaza|Plz\.?|Parkway|Pkwy\.?))\s*,?\s*([A-Za-z\s]+),\s*([A-Z]{2})\s*(\d{5}(?:-\d{4})?)',
                # 4. Special suffix-less street names: "1400 Crescent Green, Cary, NC 27518"
                r'(\d+\s+[A-Za-z\.\s]+(?:Green|Park|Place|Commons|Center|Square|Point|Ridge|Heights|Hills|Grove|Glen|Creek|Valley|Woods|Lakes|Gardens?))\s*,?\s*([A-Za-z\s]+),\s*([A-Z]{2})\s*(\d{5}(?:-\d{4})?)',
                # 5. PO Box format: "PO Box 123, Raleigh, NC 27601"
                r'(P\.?O\.?\s*Box\s+\d+)\s*,\s*([A-Za-z\s]+),\s*([A-Z]{2})\s*(\d{5}(?:-\d{4})?)',
                # 6. Generic fallback for any street pattern (last resort to avoid false positives)
                r'(\d+\s+[A-Za-z\.\s\-]{4,})\s*,\s*([A-Za-z\s]+),\s*([A-Z]{2})\s*(\d{5}(?:-\d{4})?)'
            ]
            
            for pattern in address_patterns:
                address_match = re.search(pattern, element_text, re.IGNORECASE)
                if address_match:
                    # Clean up the address with improved separator handling
                    address_str = address_match.group(0).strip()
                    # Replace pipe separators with commas for better formatting
                    address_str = re.sub(r'\s*\|\s*', ', ', address_str)
                    # Normalize suite/unit formatting
                    address_str = re.sub(r'\b(Ste|Suite|Unit|#)\.?\s*', 'Suite ', address_str, flags=re.IGNORECASE)
                    # Fix missing separators: "Suite 215Charlotte" -> "Suite 215, Charlotte"
                    address_str = re.sub(r'(Suite\s+\d+)([A-Za-z])', r'\1, \2', address_str)
                    # Fix missing space after suite number: "Suite215" -> "Suite 215"
                    address_str = re.sub(r'Suite(\d+)', r'Suite \1', address_str)
                    lawyer_data['Address'] = address_str
                    logging.info(f"Extracted address: {address_str}")
                    break
            
            # Only return if we have a valid lawyer name (not empty and not CTA text)
            if lawyer_data['Name'] and lawyer_data['Name'].strip():
                # Use name as organization if no organization found
                if not lawyer_data['Organization Name']:
                    lawyer_data['Organization Name'] = lawyer_data['Name']
                
                # Always try to fetch profile data for state-aware address selection and missing data
                if lawyer_data['Website']:
                    # Check if we need to fetch missing data or verify address state
                    needs_phone = not lawyer_data['Phone Number'] or lawyer_data['Phone Number'].strip() == ''
                    needs_address = not lawyer_data['Address'] or lawyer_data['Address'].strip() == ''
                    
                    # Extract state from location for state-aware address filtering
                    search_state = location.split(', ')[-1].strip() if ', ' in location else ''
                    needs_state_filtering = bool(search_state and lawyer_data['Address'])
                    
                    if needs_phone or needs_address or needs_state_filtering:
                        logging.debug(f"Fetching profile data for {lawyer_data['Name']} - needs_phone: {needs_phone}, needs_address: {needs_address}, needs_state_filtering: {needs_state_filtering}")
                        self.fetch_missing_profile_data(lawyer_data, search_state)
                
                return lawyer_data
            
        except Exception as e:
            logging.warning(f"Error extracting lawyer data: {e}")
        
        return None
    
    def fetch_missing_profile_data(self, lawyer_data: Dict[str, str], search_state: str = ''):
        """Fetch missing phone/address data from lawyer's profile page with state-aware address filtering"""
        try:
            profile_url = lawyer_data['Website']
            if not profile_url:
                return
                
            # Always fetch profile data for address extraction (addresses are typically only on profile pages)
            logging.info(f"Fetching profile data from {profile_url}")
            time.sleep(1)  # Brief delay to be respectful
            response = self.session.get(profile_url, timeout=15)
            
            if response.status_code == 200:
                soup = BeautifulSoup(response.content, 'html.parser')
                
                # Extract phone if missing
                if not lawyer_data['Phone Number']:
                    tel_link = soup.find('a', href=re.compile(r'tel:'))
                    if tel_link and tel_link.get('href'):
                        tel_href = str(tel_link.get('href', ''))
                        digits = re.sub(r'\D', '', tel_href)
                        if len(digits) == 10:
                            lawyer_data['Phone Number'] = f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
                            logging.info(f"Found phone: {lawyer_data['Phone Number']}")
                
                # ALWAYS extract ALL addresses from profile page for state-aware filtering
                page_text = soup.get_text()
                all_addresses = self.extract_all_addresses(page_text)
                
                if all_addresses:
                    # Filter addresses to prefer those in the search state
                    best_address = self.select_best_address(all_addresses, search_state)
                    if best_address:
                        lawyer_data['Address'] = best_address
                        logging.info(f"Selected address: {best_address} (search state: {search_state})")
                        
        except Exception as e:
            logging.warning(f"Error fetching profile data: {e}")
    
    def extract_all_addresses(self, page_text: str) -> List[str]:
        """Extract all addresses from profile page text using comprehensive patterns"""
        addresses = []
        
        # Updated patterns to capture complete addresses including suite numbers
        address_patterns = [
            # 1. Well-formatted suite: "5801 Executive Center Drive, Suite 114, Charlotte, NC 28212"
            r'(\d+\s+[A-Za-z\.\s]+(?:Street|St\.?|Avenue|Ave\.?|Road|Rd\.?|Boulevard|Blvd\.?|Drive|Dr\.?|Way|Lane|Ln\.?|Court|Ct\.?|Circle|Cir\.?|Plaza|Plz\.?|Parkway|Pkwy\.?)\s*,\s*(?:Suite|Ste\.?|Unit|#)\s*[\w\d]+\s*,\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?)',
            # 2. Street type with period + space + suite (no comma): "10150 Mallard Creek Rd. Suite 105, Charlotte, NC 28262"
            r'(\d+\s+[A-Za-z\.\s]+(?:Street|St\.?|Avenue|Ave\.?|Road|Rd\.?|Boulevard|Blvd\.?|Drive|Dr\.?|Way|Lane|Ln\.?|Court|Ct\.?|Circle|Cir\.?|Plaza|Plz\.?|Parkway|Pkwy\.?)\.\s+(?:Suite|Ste\.?|Unit|#)\s*[\w\d]+\s*,\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?)',
            # 3. Missing space before zip: "Charlotte, NC28217" (Alex V Muntean format)
            r'(\d+\s+[A-Za-z\.\s]+(?:Street|St\.?|Avenue|Ave\.?|Road|Rd\.?|Boulevard|Blvd\.?|Drive|Dr\.?|Way|Lane|Ln\.?|Court|Ct\.?|Circle|Cir\.?|Plaza|Plz\.?|Parkway|Pkwy\.?)\s*(?:Suite|Ste\.?|Unit|#)\s*[\w\d]+\s*[A-Za-z\s]+,\s*[A-Z]{2}\d{5}(?:-\d{4})?)',
            # 4. Multi-line address with suite: reconstruct from components like "205 Regency Executive Park Dr." + "Suite 510" + "Charlotte, NC28217"
            r'(\d+\s+[A-Za-z\.\s]+(?:Executive|Regency|Colony|Corporate|Business|Office|Industrial|Technology|Science)\s+[A-Za-z\.\s]*(?:Park|Place|Center|Drive|Dr\.?|Road|Rd\.?|Way|Circle|Court|Ct\.?|Avenue|Ave\.?|Boulevard|Blvd\.?|Street|St\.?)\s*(?:Suite|Ste\.?|Unit|#)\s*[\w\d]+\s*[A-Za-z\s]+,\s*[A-Z]{2}\d{5}(?:-\d{4})?)',
            # 5. Malformed suite (missing comma): "126 N. Salem Street, Suite 204 Apex, NC 27502US"
            r'(\d+\s+[A-Za-z\.\s]+(?:Street|St\.?|Avenue|Ave\.?|Road|Rd\.?|Boulevard|Blvd\.?|Drive|Dr\.?|Way|Lane|Ln\.?|Court|Ct\.?|Circle|Cir\.?|Plaza|Plz\.?|Parkway|Pkwy\.?)\s*,\s*(?:Suite|Ste\.?|Unit|#)\s*[\w\d]+\s+[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?(?:\s*(?:US|United States))?)',
            # 6. Pipe separator suite: "5540 Centerview Drive | Suite 200 Raleigh, NC 27606"
            r'(\d+\s+[A-Za-z\.\s]+(?:Street|St\.?|Avenue|Ave\.?|Road|Rd\.?|Boulevard|Blvd\.?|Drive|Dr\.?|Way|Lane|Ln\.?|Court|Ct\.?|Circle|Cir\.?|Plaza|Plz\.?|Parkway|Pkwy\.?)\s*\|\s*(?:Suite|Ste\.?|Unit|#)\s*[\w\d]+\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?)',
            # 7. Standard street format with flexible spacing: "410 North Boylan Ave Raleigh, NC 27603"
            r'(\d+\s+[A-Za-z\.\s]+(?:Street|St\.?|Avenue|Ave\.?|Road|Rd\.?|Boulevard|Blvd\.?|Drive|Dr\.?|Way|Lane|Ln\.?|Court|Ct\.?|Circle|Cir\.?|Plaza|Plz\.?|Parkway|Pkwy\.?)\s*,?\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?)',
            # 8. Special suffix-less streets with flexible spacing: "21 West Colony Place"
            r'(\d+\s+[A-Za-z\.\s]+(?:Green|Park|Place|Commons|Center|Square|Point|Ridge|Heights|Hills|Grove|Glen|Creek|Valley|Woods|Lakes|Gardens?)\s*,?\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?(?:\s*(?:US|United States))?)',
            # 9. Boulevard/Boulevard variant addresses
            r'(\d+\s+[A-Za-z\.\s]*(?:Jr\.?\s+)?(?:Blvd\.?|Boulevard)\s*[A-Za-z\s]*,?\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?)',
            # 10. PO Box format
            r'(P\.?O\.?\s*Box\s+\d+\s*,\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?)'
        ]
        
        # Find all matches for all patterns using full address capture
        for pattern in address_patterns:
            matches = re.findall(pattern, page_text, re.IGNORECASE)
            for match in matches:
                if isinstance(match, tuple):
                    # If pattern returns tuple, take the first element (full address)
                    address_str = match[0].strip()
                else:
                    # Single match
                    address_str = match.strip()
                
                if address_str:
                    # Apply normalization
                    normalized_address = self.normalize_address(address_str)
                    if normalized_address and normalized_address not in addresses:
                        addresses.append(normalized_address)
        
        logging.info(f"Found {len(addresses)} unique addresses: {addresses}")
        return addresses
    
    def normalize_address(self, address_str: str) -> str:
        """Apply Justia-specific address normalization and formatting"""
        # Remove trailing country codes: "27502US" -> "27502"
        address_str = re.sub(r'(\d{5}(?:-\d{4})?)\s*(?:US|United States)\s*$', r'\1', address_str)
        # Fix missing comma before city: "Suite 204 Apex" -> "Suite 204, Apex"
        address_str = re.sub(r'(Suite\s+\d+)\s+([A-Za-z])', r'\1, \2', address_str)
        # Replace pipe separators with commas for better formatting
        address_str = re.sub(r'\s*\|\s*', ', ', address_str)
        # Normalize suite/unit formatting
        address_str = re.sub(r'\b(Ste|Suite|Unit|#)\.?\s*', 'Suite ', address_str, flags=re.IGNORECASE)
        # Fix missing space after suite number: "Suite215" -> "Suite 215"
        address_str = re.sub(r'Suite(\d+)', r'Suite \1', address_str)
        return address_str.strip()
    
    def select_best_address(self, addresses: List[str], search_state: str) -> str:
        """Select the best address from a list, preferring addresses in the search state"""
        if not addresses:
            return ''
        
        if len(addresses) == 1:
            return addresses[0]
        
        # If no search state specified, return the first address
        if not search_state:
            return addresses[0]
        
        # Look for addresses in the search state (case-insensitive)
        search_state_upper = search_state.upper()
        state_matches = []
        other_addresses = []
        
        for address in addresses:
            # Extract state from address (look for state abbreviation pattern)
            state_match = re.search(r'\b([A-Z]{2})\s+\d{5}', address)
            if state_match:
                address_state = state_match.group(1).upper()
                if address_state == search_state_upper:
                    state_matches.append(address)
                else:
                    other_addresses.append(address)
            else:
                other_addresses.append(address)
        
        # Prefer addresses in the search state, fallback to others
        if state_matches:
            logging.info(f"Selected address in search state {search_state}: {state_matches[0]}")
            return state_matches[0]
        else:
            logging.info(f"No address found in search state {search_state}, using: {other_addresses[0]}")
            return other_addresses[0]
    
    def scrape_page(self, url: str, location: str) -> List[Dict[str, str]]:
        """Scrape a single page of Justia results"""
        lawyers = []
        
        try:
            logging.info(f"Fetching {url}")
            # Add delay to be respectful
            time.sleep(3)  
            response = self.session.get(url, timeout=30)
            
            if response.status_code == 403:
                logging.warning(f"Access denied (403) for {url}, Justia may be blocking automated requests")
                return []
            elif response.status_code == 404:
                logging.warning(f"Page not found (404) for {url}, location may not have listings")
                return []
                
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Find lawyer listings - based on debug analysis of actual Justia structure
            lawyer_containers = []
            
            # Look for lawyer profile links (debug showed 156 of these)
            profile_links = soup.find_all('a', href=re.compile(r'/lawyer/.*'))
            logging.info(f"Found {len(profile_links)} lawyer profile links")
            
            # Get unique parent containers for each lawyer
            seen_containers = set()
            for link in profile_links:
                # Find the main container - could be a div with specific structure
                container = link.find_parent(['div', 'article', 'section'])
                if container and id(container) not in seen_containers:
                    # Look for containers that seem to have lawyer info (phone, name, etc.)
                    container_text = container.get_text()
                    if ('immigration' in container_text.lower() or 
                        'lawyer' in container_text.lower() or 
                        'attorney' in container_text.lower() or
                        re.search(r'\(\d{3}\)\s?\d{3}-\d{4}', container_text)):  # Has phone number
                        lawyer_containers.append(container)
                        seen_containers.add(id(container))
            
            logging.info(f"Found {len(lawyer_containers)} unique lawyer containers")
            
            # Extract data from each container - increased limit to capture more lawyers  
            for container in lawyer_containers[:75]:  # Increased from 40 to 75 to catch Ravi Manne at position 68
                lawyer_data = self.extract_lawyer_data(container, location)
                if lawyer_data:
                    lawyers.append(lawyer_data)
            
            logging.info(f"Found {len(lawyers)} lawyers on Justia page")
            
        except requests.exceptions.RequestException as e:
            logging.error(f"Request error for {url}: {e}")
        except Exception as e:
            logging.error(f"Error scraping Justia page {url}: {e}")
        
        return lawyers
    
    def scrape_location(self, city: str, state: str, max_pages: int = 1) -> List[Dict[str, str]]:
        """Scrape immigration lawyers from Justia for a specific location"""
        all_lawyers = []
        location = f"{city}, {state}"
        
        for page in range(1, max_pages + 1):
            if page == 1:
                url = self.build_search_url(city, state)
            else:
                # Justia pagination typically adds ?page=N
                base_url = self.build_search_url(city, state)
                url = f"{base_url}?page={page}"
            
            lawyers = self.scrape_page(url, location)
            
            if not lawyers:
                logging.info(f"No lawyers found on page {page}, stopping pagination")
                break
                
            all_lawyers.extend(lawyers)
            
            # If we got fewer lawyers than expected, there might not be more pages
            if len(lawyers) < 10:  # Assume pages typically have 10+ results
                break
        
        logging.info(f"Total lawyers found for {location}: {len(all_lawyers)}")
        return all_lawyers