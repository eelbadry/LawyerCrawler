#!/usr/bin/env python3
"""
Debug script to test phone and address extraction from Brian J. Reilly's actual page
"""

import requests
from bs4 import BeautifulSoup
import re

# Test the actual profile page for Brian J. Reilly to see what data is available
url = "https://lawyers.justia.com/lawyer/brian-j-reilly-1499467"
print(f"Testing Brian J. Reilly's profile: {url}")

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
}

try:
    response = requests.get(url, headers=headers, timeout=30)
    print(f"Status: {response.status_code}")
    
    if response.status_code == 200:
        soup = BeautifulSoup(response.content, 'html.parser')
        
        print("\n=== LOOKING FOR PHONE NUMBERS ===")
        # Look for tel: links
        tel_links = soup.find_all('a', href=re.compile(r'tel:'))
        print(f"Found {len(tel_links)} tel: links")
        for tel in tel_links:
            print(f"  Tel link: {tel.get('href')} -> {tel.get_text(strip=True)}")
            
        # Look for phone patterns in text
        phone_patterns = [
            r'\(\d{3}\)\s?\d{3}-\d{4}',
            r'\d{3}-\d{3}-\d{4}',
            r'\(\d{3}\)\s?\d{3}\.\d{4}'
        ]
        
        page_text = soup.get_text()
        for pattern in phone_patterns:
            matches = re.findall(pattern, page_text)
            if matches:
                print(f"  Pattern {pattern}: {matches}")
        
        print("\n=== LOOKING FOR ADDRESSES ===")
        # Look for address patterns
        address_patterns = [
            r'\d+\s+[A-Za-z\s]+(?:Drive|Dr|Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Way|Lane|Ln|Court|Ct|Circle|Cir|Plaza|Plz|Parkway|Pkwy)\s*[|,]\s*(?:Suite|Ste\.?|Unit|#)?\s*\w*\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}',
            r'\d+\s+[A-Za-z\s]+(?:Drive|Dr|Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Way|Lane|Ln|Court|Ct|Circle|Cir|Plaza|Plz|Parkway|Pkwy)\s*,?\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}'
        ]
        
        for i, pattern in enumerate(address_patterns):
            matches = re.findall(pattern, page_text, re.IGNORECASE)
            if matches:
                print(f"  Pattern {i+1}: {matches}")
                
        # Show key sections of the page
        print("\n=== PAGE STRUCTURE SAMPLE ===")
        print(page_text[:1000] + "...")
        
except Exception as e:
    print(f"Error: {e}")