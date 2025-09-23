#!/usr/bin/env python3
"""
Focused debug to understand exactly what's failing in the scraper
"""

import requests
from bs4 import BeautifulSoup
import re
import time

def debug_lawyer_extraction():
    """Debug the specific extraction process"""
    
    # Create session
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
    })
    
    url = "https://lawyers.justia.com/lawyers/immigration-law/nc/apex"
    
    print(f"=== DEBUGGING LAWYER EXTRACTION PROCESS ===")
    print(f"URL: {url}")
    
    try:
        response = session.get(url, timeout=30)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Step 1: Find profile links (same as current scraper)
        profile_links = soup.find_all('a', href=re.compile(r'/lawyer/.*'))
        print(f"\nStep 1: Found {len(profile_links)} profile links")
        
        # Step 2: Get parent containers (same as current scraper)
        seen_containers = set()
        lawyer_containers = []
        for link in profile_links:
            container = link.find_parent(['div', 'article', 'section'])
            if container and id(container) not in seen_containers:
                # Apply same filtering as current scraper
                container_text = container.get_text()
                if ('immigration' in container_text.lower() or 
                    'lawyer' in container_text.lower() or 
                    'attorney' in container_text.lower() or
                    re.search(r'\(\d{3}\)\s?\d{3}-\d{4}', container_text)):
                    lawyer_containers.append(container)
                    seen_containers.add(id(container))
        
        print(f"Step 2: Found {len(lawyer_containers)} unique lawyer containers")
        
        # Step 3: Extract lawyer data from containers
        print(f"\n=== EXTRACTING LAWYERS ===")
        lawyers_found = []
        
        for i, container in enumerate(lawyer_containers[:10]):  # Test first 10
            print(f"\nContainer {i+1}:")
            
            # Extract name (same logic as current scraper)
            name_element = container.find('a', href=re.compile(r'/lawyer/.*'))
            if not name_element:
                name_element = container.find(['h1', 'h2', 'h3', 'h4', 'strong', 'b'])
            
            lawyer_name = ""
            if name_element:
                name_text = name_element.get_text(strip=True)
                # Apply same filtering
                cta_patterns = [
                    r'^read more.*$', r'^view.*profile.*$', r'^view.*lawyer.*$', 
                    r'^profile$', r'^website$', r'^contact.*$', r'^call.*$',
                    r'^email.*$', r'^save$', r'^compare$', r'^show.*$',
                    r'^top rated.*\d+/\d+$', r'^premium$', r'^lawyer$'
                ]
                
                is_cta = any(re.match(pattern, name_text, re.IGNORECASE) for pattern in cta_patterns)
                if not is_cta and len(name_text) > 2:
                    # Clean up name
                    cleaned_name = name_text
                    cleaned_name = re.sub(r'\s*-\s*Top Rated Lawyer \d+/\d+.*$', '', cleaned_name, flags=re.IGNORECASE)
                    cleaned_name = re.sub(r'\s*-\s*[A-Za-z\s]+,\s*[A-Z]{2}\s+Immigration\s+(Attorney|Lawyer).*$', '', cleaned_name, flags=re.IGNORECASE)
                    
                    if re.match(r'^[A-Za-z\s\.\-\']+$', cleaned_name.strip()) and len(cleaned_name.strip()) > 2:
                        lawyer_name = cleaned_name.strip()
            
            print(f"  Name extracted: '{lawyer_name}'")
            
            if lawyer_name:
                # Get profile URL
                profile_url = ""
                if name_element and name_element.get('href'):
                    profile_url = name_element.get('href')
                    if not profile_url.startswith('http'):
                        profile_url = f"https://lawyers.justia.com{profile_url}"
                
                lawyers_found.append({
                    'name': lawyer_name,
                    'profile_url': profile_url
                })
                
        print(f"\n=== SUMMARY ===")
        print(f"Total lawyers extracted: {len(lawyers_found)}")
        for lawyer in lawyers_found:
            print(f"  - {lawyer['name']}")
            
        # Now check if "Ravi Manne" is in our results
        ravi_found = any("ravi" in lawyer['name'].lower() and "manne" in lawyer['name'].lower() 
                        for lawyer in lawyers_found)
        print(f"\nRavi Manne found in results: {'✅ YES' if ravi_found else '❌ NO'}")
        
        # If Ravi not found, let's see what we missed
        if not ravi_found:
            print("\n=== INVESTIGATING MISSED RAVI MANNE ===")
            
            # Look through all profile links for Ravi
            for link in profile_links:
                link_text = link.get_text(strip=True)
                if "ravi" in link_text.lower() and "manne" in link_text.lower():
                    print(f"Found Ravi link: '{link_text}' -> {link.get('href')}")
                    
                    # Check if this link's container was filtered out
                    container = link.find_parent(['div', 'article', 'section'])
                    if container:
                        container_text = container.get_text()
                        has_immigration = 'immigration' in container_text.lower()
                        has_lawyer = 'lawyer' in container_text.lower() 
                        has_attorney = 'attorney' in container_text.lower()
                        has_phone = bool(re.search(r'\(\d{3}\)\s?\d{3}-\d{4}', container_text))
                        
                        print(f"  Container has 'immigration': {has_immigration}")
                        print(f"  Container has 'lawyer': {has_lawyer}")
                        print(f"  Container has 'attorney': {has_attorney}")
                        print(f"  Container has phone: {has_phone}")
                        print(f"  Container would pass filter: {has_immigration or has_lawyer or has_attorney or has_phone}")
                        
                        # Show sample of container text
                        print(f"  Container text sample: {container_text[:200]}...")
        
    except Exception as e:
        print(f"Error: {e}")

def debug_karina_address_extraction():
    """Debug why Karina's address isn't being extracted during scraping"""
    
    profile_url = "https://lawyers.justia.com/lawyer/karina-garcia-herhusky-1531603"
    print(f"\n=== DEBUGGING KARINA ADDRESS EXTRACTION ===")
    
    # Simulate the exact same process as fetch_missing_profile_data
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
    })
    
    try:
        print("Simulating fetch_missing_profile_data process...")
        time.sleep(1)  # Same delay as in actual code
        response = session.get(profile_url, timeout=15)
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, 'html.parser')
            page_text = soup.get_text()
            
            # Test exact same patterns as in fetch_missing_profile_data
            address_patterns = [
                r'\d+\s+[A-Za-z\s\.]+(?:Drive|Dr|Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Way|Lane|Ln|Court|Ct|Circle|Cir|Plaza|Plz|Parkway|Pkwy)\s*[|,]\s*(?:Suite|Ste\.?|Unit|#)?\s*\w*\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?',
                r'\d+\s+[A-Za-z\s\.]+(?:Drive|Dr|Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Way|Lane|Ln|Court|Ct|Circle|Cir|Plaza|Plz|Parkway|Pkwy)\s*,?\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?',
                r'\d+\s+[A-Za-z\s\.]+(?:Drive|Dr|Street|St|Avenue|Ave|Road|Rd|Boulevard|Blvd|Way|Lane|Ln|Court|Ct|Circle|Cir|Plaza|Plz|Parkway|Pkwy),?\s*(?:Suite|Ste\.?|Unit|#)\s*\w+,?\s*[A-Za-z\s]+,\s*[A-Z]{2}\s*\d{5}(?:-\d{4})?'
            ]
            
            address_found = False
            for i, pattern in enumerate(address_patterns, 1):
                address_match = re.search(pattern, page_text, re.IGNORECASE)
                if address_match:
                    address = address_match.group(0).strip()
                    address = re.sub(r'\s*\|\s*', ', ', address)  # Replace | with comma
                    print(f"✅ Pattern {i} found address: '{address}'")
                    address_found = True
                    break
            
            if not address_found:
                print("❌ No address found with current patterns")
                
                # Let's see what we can find with looser patterns
                print("\nTrying looser patterns...")
                loose_patterns = [
                    r'\d+\s+N\.\s*Salem\s*Street[^,]*,\s*Suite\s*\d+[^,]*,\s*Apex,\s*NC\s*\d{5}',
                    r'126\s*N\.?\s*Salem[^,\n]*',
                    r'\d+[^,\n]*Salem[^,\n]*Suite[^,\n]*Apex[^,\n]*NC[^,\n]*\d{5}'
                ]
                
                for i, pattern in enumerate(loose_patterns, 1):
                    matches = re.findall(pattern, page_text, re.IGNORECASE)
                    print(f"Loose pattern {i}: {len(matches)} matches")
                    for match in matches:
                        print(f"  - {match}")
            
        else:
            print(f"HTTP {response.status_code} response")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    debug_lawyer_extraction()
    debug_karina_address_extraction()