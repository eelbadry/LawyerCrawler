#!/usr/bin/env python3
"""
Immigration Lawyer Scraper
Main application script for scraping lawyer data from multiple websites
"""

import sys
import time
import logging
from typing import List, Dict, Any
from scraper_core import LawyerScraper

def main():
    """Main entry point for the scraper application"""
    print("Immigration Lawyer Scraper Starting...")
    
    # Set up logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('scraper.log'),
            logging.StreamHandler(sys.stdout)
        ]
    )
    
    try:
        # Initialize the scraper
        scraper = LawyerScraper()
        
        # Run the scraping process
        scraper.run_scraping_process()
        
        print("Scraping completed successfully!")
        
    except Exception as e:
        logging.error(f"Scraping failed with error: {str(e)}")
        print(f"Error: {str(e)}")
        sys.exit(1)

if __name__ == "__main__":
    main()