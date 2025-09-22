#!/usr/bin/env python3
"""
Test the exact logic from my updated Justia scraper to see what's happening
"""

import requests
from bs4 import BeautifulSoup
import re

# Test the actual page we know has lawyers
url = "https://lawyers.justia.com/lawyers/immigration-law/nc/apex"
print(f"Testing MY SCRAPER LOGIC on: {url}")

# Set up realistic headers like the actual scraper
headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
    'Accept-Language': 'en-US,en;q=0.9',
}

try:
    response = requests.get(url, headers=headers, timeout=30)
    print(f"Status Code: {response.status_code}")
    
    if response.status_code == 200:
        soup = BeautifulSoup(response.content, 'html.parser')
        
        print("\n=== TESTING MY NEW SCRAPER LOGIC ===")
        
        # This is exactly what my updated scraper does:
        lawyer_containers = []
        
        # Look for lawyer profile links (debug showed 156 of these)
        profile_links = soup.find_all('a', href=re.compile(r'/lawyer/.*'))
        print(f"Found {len(profile_links)} lawyer profile links")
        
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
        
        print(f"Found {len(lawyer_containers)} unique lawyer containers")
        
        # Show details of first few containers
        for i, container in enumerate(lawyer_containers[:3]):
            print(f"\n--- Container {i+1} ---")
            print(f"Tag: {container.name}")
            print(f"Classes: {container.get('class', [])}")
            print(f"Text preview: {container.get_text(strip=True)[:200]}...")
            
            # Test name extraction
            name_element = container.find('a', href=re.compile(r'/lawyer/.*'))
            if name_element:
                print(f"Found name element: {name_element.get_text(strip=True)}")
            else:
                print("No name element found")
            
            # Test phone extraction
            phone_element = container.find('a', href=re.compile(r'tel:'))
            if phone_element:
                print(f"Found phone element: {phone_element.get_text(strip=True)} -> {phone_element.get('href')}")
            else:
                print("No phone element found")
                
            print("---")

except Exception as e:
    print(f"Error: {e}")