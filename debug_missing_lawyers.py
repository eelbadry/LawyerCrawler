#!/usr/bin/env python3
"""
Debug script to investigate missing lawyers and addresses
"""

import requests
from bs4 import BeautifulSoup
import re
import time

def debug_apex_lawyers():
    """Debug what lawyers are found in Apex, NC and why some might be missing"""
    
    # Create session like JustiaScraper does
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
    })
    
    url = "https://lawyers.justia.com/lawyers/immigration-law/nc/apex"
    
    print(f"=== DEBUGGING APEX, NC LAWYERS ===")
    print(f"URL: {url}")
    
    try:
        response = session.get(url, timeout=30)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find all potential lawyer containers using different selectors
        containers = soup.find_all(['div', 'li', 'article'], class_=re.compile(r'lawyer|result|listing|profile', re.I))
        print(f"Found {len(containers)} potential containers with lawyer-related classes")
        
        # Look for "Ravi Manne" specifically in page text
        page_text = soup.get_text()
        if "Ravi Manne" in page_text:
            print("✅ 'Ravi Manne' found in page text!")
        else:
            print("❌ 'Ravi Manne' NOT found in page text")
            
        # Look for all names that contain "Ravi" or "Manne"
        ravi_matches = re.findall(r'[A-Za-z\s]*(?:Ravi|Manne)[A-Za-z\s]*', page_text, re.IGNORECASE)
        print(f"Names containing 'Ravi' or 'Manne': {ravi_matches}")
        
        # Check our current parsing logic - simulate what scraper does
        # Look for containers with lawyer info
        print(f"\n=== SIMULATING CURRENT SCRAPER LOGIC ===")
        
        # This is what our current scraper looks for
        container_selectors = [
            'div[class*="result"]',
            'div[class*="listing"]', 
            'li[class*="lawyer"]',
            'div[class*="lawyer"]'
        ]
        
        found_containers = []
        for selector in container_selectors:
            elements = soup.select(selector)
            found_containers.extend(elements)
            print(f"Selector '{selector}': {len(elements)} containers")
            
        # Try to find lawyer names in these containers
        lawyer_names = []
        for container in found_containers[:20]:  # Limit to first 20 to avoid spam
            # Look for profile links which usually contain names
            profile_link = container.find('a', href=re.compile(r'/lawyer/.*'))
            if profile_link:
                name = profile_link.get_text(strip=True)
                lawyer_names.append(name)
                
        print(f"Extracted {len(lawyer_names)} lawyer names from containers:")
        for name in lawyer_names[:10]:  # Show first 10
            print(f"  - {name}")
            
        # Look for specific patterns that might indicate more lawyers
        print("\n=== CHECKING FOR ADDITIONAL PATTERNS ===")
        
        # Check for profile links
        profile_links = soup.find_all('a', href=re.compile(r'/lawyer/.*'))
        print(f"Found {len(profile_links)} profile links total")
        
        # Look for different container patterns
        div_containers = soup.find_all('div', class_=re.compile(r'result|item|card|profile', re.I))
        print(f"Found {len(div_containers)} div containers with result/item/card/profile classes")
        
    except Exception as e:
        print(f"Error: {e}")

def debug_karina_address():
    """Debug why Karina Garcia Herhusky's address isn't being extracted"""
    
    profile_url = "https://lawyers.justia.com/lawyer/karina-garcia-herhusky-1531603"
    print(f"\n=== DEBUGGING KARINA GARCIA HERHUSKY ADDRESS ===")
    print(f"Profile URL: {profile_url}")
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
    }
    
    try:
        response = requests.get(profile_url, headers=headers, timeout=30)
        soup = BeautifulSoup(response.content, 'html.parser')
        page_text = soup.get_text()
        
        # Look for the specific address mentioned by user
        expected_address = "126 N. Salem Street, Suite 204 Apex, NC 27502"
        if expected_address in page_text:
            print(f"✅ Expected address found: {expected_address}")
        else:
            print(f"❌ Expected address NOT found: {expected_address}")
            
        # Look for variations
        if "126 N. Salem" in page_text:
            print("✅ '126 N. Salem' found in page")
        if "Salem Street" in page_text:
            print("✅ 'Salem Street' found in page")
        if "Suite 204" in page_text:
            print("✅ 'Suite 204' found in page")
        if "Apex, NC 27502" in page_text:
            print("✅ 'Apex, NC 27502' found in page")
            
        # Test our current address patterns
        address_patterns = [
            r'\d+\s+[A-Za-z\s\.]+(?:Drive|Dr|Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Way|Lane|Ln|Court|Ct|Circle|Cir|Plaza|Plz|Parkway|Pkwy)\s*[|,]\s*(?:Suite|Ste\.?|Unit|#)?\s*\w*\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?',
            r'\d+\s+[A-Za-z\s\.]+(?:Drive|Dr|Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Way|Lane|Ln|Court|Ct|Circle|Cir|Plaza|Plz|Parkway|Pkwy)\s*,?\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?',
            r'\d+\s+[A-Za-z\s\.]+(?:Drive|Dr|Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Way|Lane|Ln|Court|Ct|Circle|Cir|Plaza|Plz|Parkway|Pkwy),?\s*(?:Suite|Ste\.?|Unit|#)\s*\w+,?\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?'
        ]
        
        print("\n=== TESTING ADDRESS PATTERNS ===")
        for i, pattern in enumerate(address_patterns, 1):
            matches = re.findall(pattern, page_text, re.IGNORECASE)
            print(f"Pattern {i}: {len(matches)} matches")
            for match in matches:
                print(f"  - {match}")
                
        # Look for address sections in HTML
        print("\n=== LOOKING FOR ADDRESS IN HTML STRUCTURE ===")
        
        # Common address-related classes/ids
        address_selectors = [
            '[class*="address"]',
            '[class*="location"]',
            '[class*="contact"]',
            '[id*="address"]',
            '[id*="location"]'
        ]
        
        for selector in address_selectors:
            elements = soup.select(selector)
            if elements:
                print(f"Found {len(elements)} elements with selector '{selector}'")
                for elem in elements[:3]:  # Show first 3
                    print(f"  - {elem.get_text(strip=True)[:100]}...")
        
        # Show a sample of the page content around addresses
        print("\n=== SAMPLE PAGE CONTENT (first 2000 chars) ===")
        print(page_text[:2000])
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    debug_apex_lawyers()
    debug_karina_address()