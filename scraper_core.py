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
        
        # Load existing data for deduplication
        self.load_existing_data()
        
    def load_existing_data(self):
        """Load existing lawyers data for deduplication"""
        try:
            with open('lawyers-scraped.csv', 'r', newline='', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    # Create a unique key based on name and organization
                    key = f"{row['Name'].strip().lower()}|{row['Organization Name'].strip().lower()}"
                    self.existing_lawyers.add(key)
                    self.scraped_lawyers.append(row)
            logging.info(f"Loaded {len(self.existing_lawyers)} existing lawyers for deduplication")
        except FileNotFoundError:
            logging.info("No existing lawyers file found, starting fresh")
        except Exception as e:
            logging.error(f"Error loading existing data: {e}")
    
    def is_duplicate(self, name: str, organization: str) -> bool:
        """Check if a lawyer is already in our dataset"""
        key = f"{name.strip().lower()}|{organization.strip().lower()}"
        return key in self.existing_lawyers
    
    def add_lawyer(self, lawyer_data: Dict[str, str]):
        """Add a lawyer to our dataset if not duplicate"""
        if not self.is_duplicate(lawyer_data['Name'], lawyer_data['Organization Name']):
            key = f"{lawyer_data['Name'].strip().lower()}|{lawyer_data['Organization Name'].strip().lower()}"
            self.existing_lawyers.add(key)
            self.scraped_lawyers.append(lawyer_data)
            return True
        return False
    
    def save_data(self):
        """Save all scraped data to CSV"""
        if not self.scraped_lawyers:
            logging.warning("No data to save")
            return
            
        fieldnames = ['Name', 'Organization Name', 'Phone Number', 'Email Address', 'Website', 'Location']
        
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
        """Get locations sorted by household income (placeholder for now)"""
        # TODO: Implement Census API integration
        locations = []
        try:
            with open('locations-of-interest.csv', 'r') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    locations.append({'city': row['city'], 'state': row['state']})
        except FileNotFoundError:
            logging.error("locations-of-interest.csv not found")
        
        # For now, return as-is. Will implement income sorting later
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
                
                try:
                    if site == "www.avvo.com":
                        scraped_count = self.scrape_avvo(location_str)
                        total_scraped += scraped_count
                        logging.info(f"Scraped {scraped_count} lawyers from {location_str}")
                    else:
                        logging.warning(f"No scraper implemented for {site}")
                    
                    # Rate limiting delay
                    time.sleep(self.base_delay)
                    
                except Exception as e:
                    logging.error(f"Error scraping {location_str} on {site}: {e}")
                    continue
        
        logging.info(f"Total lawyers scraped: {total_scraped}")
        self.save_data()
    
    def scrape_avvo(self, location: str) -> int:
        """Avvo-specific scraper implementation"""
        # This is a placeholder implementation
        # TODO: Implement actual Avvo scraping logic
        logging.info(f"Scraping Avvo for immigration lawyers in {location}")
        
        # Placeholder: return 0 for now
        return 0