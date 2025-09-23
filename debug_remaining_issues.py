#!/usr/bin/env python3
"""
Debug the two remaining issues specifically
"""

import requests
from bs4 import BeautifulSoup
import re
import time

def debug_ravi_position():
    """Find exactly where Ravi Manne appears in the container list"""
    
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
    })
    
    url = "https://lawyers.justia.com/lawyers/immigration-law/nc/apex"
    
    try:
        response = session.get(url, timeout=30)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        print(f"=== FINDING RAVI MANNE'S POSITION ===")
        
        # Replicate exact same logic as the scraper
        profile_links = soup.find_all('a', href=re.compile(r'/lawyer/.*'))
        print(f"Found {len(profile_links)} profile links")
        
        seen_containers = set()
        lawyer_containers = []
        ravi_container_position = None
        
        for link in profile_links:
            container = link.find_parent(['div', 'article', 'section'])
            if container and id(container) not in seen_containers:
                container_text = container.get_text()
                if ('immigration' in container_text.lower() or 
                    'lawyer' in container_text.lower() or 
                    'attorney' in container_text.lower() or
                    re.search(r'\(\d{3}\)\s?\d{3}-\d{4}', container_text)):
                    
                    lawyer_containers.append(container)
                    seen_containers.add(id(container))
                    
                    # Check if this container has Ravi Manne
                    if 'ravi' in container_text.lower() and 'manne' in container_text.lower():
                        ravi_container_position = len(lawyer_containers)
                        print(f"✅ Found Ravi Manne at container position: {ravi_container_position}")
        
        print(f"Total containers found: {len(lawyer_containers)}")
        
        if ravi_container_position:
            print(f"Ravi position: {ravi_container_position}")
            print(f"Current limit: 40")
            print(f"Would be included: {'✅ YES' if ravi_container_position <= 40 else '❌ NO - BEYOND LIMIT'}")
            
            if ravi_container_position <= 40:
                print("⚠️  Ravi should be included but extraction is failing somehow")
                
                # Test extraction on his container specifically
                ravi_container = lawyer_containers[ravi_container_position - 1]
                
                # Test name extraction
                name_element = ravi_container.find('a', href=re.compile(r'/lawyer/.*'))
                if name_element:
                    name_text = name_element.get_text(strip=True)
                    print(f"Name text from container: '{name_text}'")
                    
                    # Test if it would pass extraction
                    cta_patterns = [
                        r'^read more.*$', r'^view.*profile.*$', r'^view.*lawyer.*$', 
                        r'^profile$', r'^website$', r'^contact.*$', r'^call.*$',
                        r'^email.*$', r'^save$', r'^compare$', r'^show.*$',
                        r'^top rated.*\d+/\d+$', r'^premium$', r'^lawyer$'
                    ]
                    
                    is_cta = any(re.match(pattern, name_text, re.IGNORECASE) for pattern in cta_patterns)
                    if not is_cta and len(name_text) > 2:
                        cleaned_name = name_text
                        cleaned_name = re.sub(r'\s*-\s*Top Rated Lawyer \d+/\d+.*$', '', cleaned_name, flags=re.IGNORECASE)
                        cleaned_name = re.sub(r'\s*-\s*[A-Za-z\s]+,\s*[A-Z]{2}\s+Immigration\s+(Attorney|Lawyer).*$', '', cleaned_name, flags=re.IGNORECASE)
                        cleaned_name = re.sub(r'\s*-\s*.* with \d+ years.*$', '', cleaned_name, flags=re.IGNORECASE)
                        cleaned_name = re.sub(r'\s*-\s*(Attorney|Lawyer|Esq\.?).*$', '', cleaned_name, flags=re.IGNORECASE)
                        
                        if re.match(r'^[A-Za-z\s\.\-\']+$', cleaned_name.strip()) and len(cleaned_name.strip()) > 2:
                            print(f"✅ Name would extract as: '{cleaned_name.strip()}'")
                        else:
                            print(f"❌ Name extraction would fail: '{cleaned_name.strip()}'")
                    else:
                        print("❌ Failed CTA or length check")
        else:
            print("❌ Ravi Manne not found in any container")
            
    except Exception as e:
        print(f"Error: {e}")

def debug_karina_address_detailed():
    """Debug Karina's specific address extraction in detail"""
    
    profile_url = "https://lawyers.justia.com/lawyer/karina-garcia-herhusky-1531603"
    print(f"\n=== DEBUGGING KARINA'S ADDRESS EXTRACTION ===")
    
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
    })
    
    try:
        time.sleep(1)  # Same as scraper
        response = session.get(profile_url, timeout=15)
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')
            page_text = soup.get_text()
            
            # Check if the expected address is in the page
            expected = "126 N. Salem Street, Suite 204 Apex, NC 27502"
            print(f"Expected address in page: {'✅' if expected in page_text else '❌'}")
            
            # Test the EXACT patterns from the scraper
            address_patterns = [
                r'\d+\s+[A-Za-z\s\.]+(?:Drive|Dr|Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Way|Lane|Ln|Court|Ct|Circle|Cir|Plaza|Plz|Parkway|Pkwy)\s*[|,]\s*(?:Suite|Ste\.?|Unit|#)?\s*\w*\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?',
                r'\d+\s+[A-Za-z\s\.]+(?:Drive|Dr|Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Way|Lane|Ln|Court|Ct|Circle|Cir|Plaza|Plz|Parkway|Pkwy)\s*,?\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?',
                r'\d+\s+[A-Za-z\s\.]+(?:Drive|Dr|Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Way|Lane|Ln|Court|Ct|Circle|Cir|Plaza|Plz|Parkway|Pkwy),?\s*(?:Suite|Ste\.?|Unit|#)\s*\w+,?\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?'
            ]
            
            found_address = False
            for i, pattern in enumerate(address_patterns, 1):
                address_match = re.search(pattern, page_text, re.IGNORECASE)
                if address_match:
                    address = address_match.group(0).strip()
                    address = re.sub(r'\s*\|\s*', ', ', address)
                    print(f"✅ Pattern {i} matched: '{address}'")
                    found_address = True
                    break
                else:
                    print(f"❌ Pattern {i} no match")
            
            if not found_address:
                print("\n=== INVESTIGATING WHY PATTERNS FAIL ===")
                
                # Show the exact text around the address
                salem_pos = page_text.find("126 N. Salem")
                if salem_pos >= 0:
                    context = page_text[salem_pos-50:salem_pos+150]
                    print(f"Context around address: '{context}'")
                    
                    # Try to find what's breaking the pattern
                    address_text = "126 N. Salem Street, Suite 204 Apex, NC 27502"
                    print(f"Testing exact address text: '{address_text}'")
                    
                    for i, pattern in enumerate(address_patterns, 1):
                        match = re.search(pattern, address_text, re.IGNORECASE)
                        print(f"Pattern {i} on exact text: {'✅' if match else '❌'}")
                        if match:
                            print(f"  Matched: '{match.group(0)}'")
            
        else:
            print(f"HTTP {response.status_code}")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    debug_ravi_position()
    debug_karina_address_detailed()