"""
Core scraper functionality for the Immigration Lawyer Scraper
"""

import csv
import json
import time
import logging
import requests
import pandas as pd
from typing import List, Dict, Any, Optional
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import re
from census_api import CensusAPI
from avvo_scraper import AvvoScraper
from data_providers import ProviderManager, MockDataProvider, AvvoProvider
from justia_provider import JustiaProvider
from justia_scraper import JustiaScraper

class LawyerScraper:
    """Main scraper class for collecting lawyer data"""
    
    def __init__(self):
        self.base_delay = 3  # 3 second delay between requests
        self.max_retries = 3
        self.scraped_lawyers = []
        self.existing_lawyers = set()  # For deduplication
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # Initialize Census API for income data
        self.census_api = CensusAPI()
        
        # Initialize data providers
        self.provider_manager = ProviderManager()
        
        # Add mock provider (disabled - user wants real data)
        # self.provider_manager.add_provider(MockDataProvider())
        
        # Add Avvo provider (disabled due to 403 blocking)
        self.avvo_scraper = AvvoScraper(self.session)
        avvo_provider = AvvoProvider(self.avvo_scraper)
        # avvo_provider.enable()  # Disabled due to 403 errors
        self.provider_manager.add_provider(avvo_provider)
        
        # Add Justia provider (enabled - more accessible alternative)
        self.justia_scraper = JustiaScraper(self.session)
        justia_provider = JustiaProvider(self.justia_scraper)
        justia_provider.enable()  # Enable Justia for real data
        self.provider_manager.add_provider(justia_provider)
        
        # Load existing data for deduplication
        self.load_existing_data()
        
    def load_existing_data(self):
        """Load existing lawyers data for deduplication"""
        try:
            with open('lawyers-scraped.csv', 'r', newline='', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    # Generate proper dedup key using same logic as get_dedup_key method
                    lawyer_data = {
                        'Email Address': row.get('Email Address', ''),
                        'Name': row.get('Name', ''),
                        'Phone Number': row.get('Phone Number', ''),
                        'Website': row.get('Website', ''),
                        'Organization Name': row.get('Organization Name', '')
                    }
                    dedup_key = self.get_dedup_key(lawyer_data)
                    self.existing_lawyers.add(dedup_key)
                    self.scraped_lawyers.append(row)
            logging.info(f"Loaded {len(self.existing_lawyers)} existing lawyers for deduplication")
        except FileNotFoundError:
            logging.info("No existing lawyers file found, starting fresh")
        except Exception as e:
            logging.error(f"Error loading existing data: {e}")
    
    def get_dedup_key(self, lawyer_data: Dict[str, str]) -> str:
        """Generate a deduplication key using multiple strategies"""
        email = lawyer_data.get('Email Address', '')
        name = lawyer_data.get('Name', '').lower().strip()
        phone = lawyer_data.get('Phone Number', '').strip()
        profile_url = lawyer_data.get('Website', '')
        
        # Priority order for dedup keys:
        # 1. Email (if not "email not found")
        # 2. Name + Phone (if phone exists)
        # 3. Profile URL (if exists)
        # 4. Name + Organization (fallback)
        
        if email != 'email not found' and email.strip():
            return f"email_{email.lower().strip()}"
        elif phone and phone != '':
            return f"name_phone_{name}_{phone}"
        elif profile_url and profile_url.strip():
            # Extract lawyer ID from profile URL for dedup
            import re
            url_match = re.search(r'/lawyer/([^/]+)$', profile_url)
            if url_match:
                return f"profile_{url_match.group(1)}"
            else:
                return f"url_{profile_url.lower().strip()}"
        else:
            # Fallback to name + organization
            org = lawyer_data.get('Organization Name', '').lower().strip()
            return f"name_org_{name}_{org}"
    
    def is_duplicate(self, lawyer_data: Dict[str, str]) -> bool:
        """Check if a lawyer is already in our dataset using multiple dedup strategies"""
        dedup_key = self.get_dedup_key(lawyer_data)
        return dedup_key in self.existing_lawyers
    
    def add_lawyer(self, lawyer_data: Dict[str, str]):
        """Add a lawyer to our dataset if not duplicate, or merge improved fields into existing entry"""
        dedup_key = self.get_dedup_key(lawyer_data)
        
        if dedup_key not in self.existing_lawyers:
            # New lawyer - add normally
            self.existing_lawyers.add(dedup_key)
            self.scraped_lawyers.append(lawyer_data)
            return True
        else:
            # Duplicate found - merge any improved fields into existing entry
            existing_lawyer = None
            for i, existing in enumerate(self.scraped_lawyers):
                if self.get_dedup_key(existing) == dedup_key:
                    existing_lawyer = self.scraped_lawyers[i]
                    break
            
            if existing_lawyer:
                # Merge fields that are newly populated or improved
                fields_to_merge = ['Phone Number', 'Email Address', 'Address', 'Website']
                updated = False
                
                for field in fields_to_merge:
                    new_value = lawyer_data.get(field, '').strip()
                    existing_value = existing_lawyer.get(field, '').strip()
                    
                    # Update if new value is better (not empty, not placeholder)
                    if (new_value and new_value != 'email not found' and 
                        (not existing_value or existing_value == 'email not found')):
                        logging.info(f"Updating {field} for {existing_lawyer['Name']}: '{existing_value}' -> '{new_value}'")
                        existing_lawyer[field] = new_value
                        updated = True
                
                return updated
            return False
    
    def save_data(self):
        """Save all scraped data to CSV"""
        if not self.scraped_lawyers:
            logging.warning("No data to save")
            return
            
        fieldnames = ['Name', 'Organization Name', 'Phone Number', 'Email Address', 'Website', 'Address', 'Location']
        
        with open('lawyers-scraped.csv', 'w', newline='', encoding='utf-8') as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(self.scraped_lawyers)
        
        logging.info(f"Saved {len(self.scraped_lawyers)} lawyers to lawyers-scraped.csv")
    
    def get_sites_to_scrape(self) -> List[str]:
        """Load sites from CSV file"""
        sites = []
        try:
            with open('sites-to-scrape.csv', 'r') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    sites.append(row['website'])
        except FileNotFoundError:
            logging.error("sites-to-scrape.csv not found")
        return sites
    
    def get_locations_sorted_by_income(self) -> List[Dict[str, str]]:
        """Get locations sorted by household income using Census Bureau API"""
        locations = []
        try:
            with open('locations-of-interest.csv', 'r') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    locations.append({'city': row['city'], 'state': row['state']})
        except FileNotFoundError:
            logging.error("locations-of-interest.csv not found")
            return []
        
        # Sort locations by household income using Census API
        if locations:
            logging.info("Sorting locations by household income...")
            sorted_locations = self.census_api.sort_locations_by_income(locations)
            return sorted_locations
        
        return locations
    
    def run_scraping_process(self):
        """Main scraping orchestration method"""
        sites = self.get_sites_to_scrape()
        locations = self.get_locations_sorted_by_income()
        
        if not sites:
            logging.error("No sites to scrape")
            return
        
        if not locations:
            logging.error("No locations to process")
            return
        
        total_scraped = 0
        
        for site in sites:
            logging.info(f"Starting to scrape site: {site}")
            
            for location in locations:
                location_str = f"{location['city']}, {location['state']}"
                logging.info(f"Processing location: {location_str}")
                
                # Retry logic with max_retries
                retry_count = 0
                while retry_count < self.max_retries:
                    try:
                        print(f"Processing {location_str} (total scraped so far: {total_scraped})")
                        
                        # Use provider manager instead of site-specific logic
                        city, state = location['city'], location['state']
                        lawyers = self.provider_manager.search_all_providers(city, state)
                        
                        scraped_count = 0
                        for lawyer in lawyers:
                            # Try to extract email if not found
                            if lawyer['Email Address'] == 'email not found' and lawyer['Website']:
                                email = self.extract_email_from_website(lawyer['Website'])
                                if email:
                                    lawyer['Email Address'] = email
                            
                            # Add lawyer if not duplicate
                            if self.add_lawyer(lawyer):
                                scraped_count += 1
                                logging.info(f"Added lawyer: {lawyer['Name']} - {lawyer['Organization Name']}")
                            else:
                                logging.debug(f"Skipped duplicate: {lawyer['Name']} - {lawyer['Organization Name']}")
                        
                        total_scraped += scraped_count
                        logging.info(f"Scraped {scraped_count} lawyers from {location_str}")
                        print(f"✓ Successfully scraped {scraped_count} lawyers from {location_str}")
                        
                        # Rate limiting delay
                        time.sleep(self.base_delay)
                        break  # Success, exit retry loop
                        
                    except Exception as e:
                        retry_count += 1
                        logging.error(f"Error scraping {location_str} (attempt {retry_count}/{self.max_retries}): {e}")
                        print(f"✗ Error on attempt {retry_count}/{self.max_retries} for {location_str}: {e}")
                        
                        if retry_count < self.max_retries:
                            wait_time = retry_count * 2  # Exponential backoff
                            logging.info(f"Retrying in {wait_time} seconds...")
                            time.sleep(wait_time)
                        else:
                            logging.error(f"Failed to scrape {location_str} after {self.max_retries} attempts")
                            print(f"✗ Failed to scrape {location_str} after {self.max_retries} attempts")
        
        logging.info(f"Total lawyers scraped: {total_scraped}")
        self.save_data()
    
    def scrape_avvo(self, location: str) -> int:
        """Avvo-specific scraper implementation"""
        logging.info(f"Scraping Avvo for immigration lawyers in {location}")
        
        try:
            # Parse city and state from location string
            city, state = location.split(', ')
            
            # Scrape lawyers from Avvo
            lawyers = self.avvo_scraper.scrape_location(city, state, max_pages=3)
            
            scraped_count = 0
            for lawyer in lawyers:
                # Try to extract email if not found
                if lawyer['Email Address'] == 'email not found' and lawyer['Website']:
                    email = self.extract_email_from_website(lawyer['Website'])
                    if email:
                        lawyer['Email Address'] = email
                
                # Add lawyer if not duplicate
                if self.add_lawyer(lawyer):
                    scraped_count += 1
                    logging.info(f"Added lawyer: {lawyer['Name']} - {lawyer['Organization Name']}")
                else:
                    logging.debug(f"Skipped duplicate: {lawyer['Name']} - {lawyer['Organization Name']}")
            
            return scraped_count
            
        except ValueError:
            logging.error(f"Invalid location format: {location}")
            return 0
        except Exception as e:
            logging.error(f"Error scraping Avvo for {location}: {e}")
            return 0
    
    def extract_email_from_website(self, website_url: str) -> Optional[str]:
        """Extract email from lawyer's website/profile page"""
        if not website_url:
            return None
        
        # Use Avvo scraper for Avvo profile pages
        if 'avvo.com' in website_url:
            return self.avvo_scraper.extract_email_from_profile(website_url)
        
        # For other websites, try basic email extraction
        try:
            response = self.session.get(website_url, timeout=15)
            response.raise_for_status()
            
            # Look for email patterns
            email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
            emails = re.findall(email_pattern, response.text)
            
            if emails:
                # Filter out common non-lawyer emails
                filtered_emails = [email for email in emails 
                                 if not any(skip in email.lower() for skip in 
                                          ['noreply', 'no-reply', 'admin', 'support', 'info@avvo'])]
                if filtered_emails:
                    return filtered_emails[0]
            
        except Exception as e:
            logging.warning(f"Error extracting email from {website_url}: {e}")
        
        return None