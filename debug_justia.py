#!/usr/bin/env python3
"""
Debug script to test Justia scraping and see what HTML structure we're working with
"""

import requests
from bs4 import BeautifulSoup
import re

# Test the actual page we know has lawyers
url = "https://lawyers.justia.com/lawyers/immigration-law/nc/apex"
print(f"Testing URL: {url}")

# Set up realistic headers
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
        
        print("\n=== TESTING DIFFERENT SELECTORS ===")
        
        # Test various selectors to see what we find
        selectors_to_test = [
            'div[class*="lawyer"]',
            'div[class*="attorney"]', 
            'div[class*="listing"]',
            'div[class*="profile"]',
            '.lawyer-item',
            '.attorney-listing',
            '.profile-card',
            'a[href*="/lawyers/"]'  # Direct lawyer links
        ]
        
        for selector in selectors_to_test:
            elements = soup.select(selector)
            print(f"{selector}: Found {len(elements)} elements")
            if elements:
                # Show first element's structure
                first_el = elements[0]
                print(f"  First element tag: {first_el.name}")
                print(f"  First element classes: {first_el.get('class', [])}")
                print(f"  First element text preview: {first_el.get_text(strip=True)[:100]}...")
                print(f"  HTML preview: {str(first_el)[:200]}...")
                print()
        
        print("\n=== LOOKING FOR LAWYER PROFILE LINKS ===")
        profile_links = soup.find_all('a', href=re.compile(r'/lawyer/.*'))
        print(f"Found {len(profile_links)} lawyer profile links")
        
        if profile_links:
            print("First few lawyer links:")
            for i, link in enumerate(profile_links[:3]):
                print(f"  {i+1}. {link.get('href')} - {link.get_text(strip=True)}")
                parent = link.find_parent(['div', 'article', 'section'])
                if parent:
                    print(f"     Parent: {parent.name} with classes: {parent.get('class', [])}")
        
        print("\n=== LOOKING FOR PHONE NUMBERS ===")
        phone_links = soup.find_all('a', href=re.compile(r'tel:'))
        print(f"Found {len(phone_links)} phone links")
        for phone in phone_links[:3]:
            print(f"  Phone: {phone.get('href')} - {phone.get_text(strip=True)}")
            
    else:
        print(f"Failed to fetch page: {response.status_code}")
        print(f"Response: {response.text[:500]}")

except Exception as e:
    print(f"Error: {e}")