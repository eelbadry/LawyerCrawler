#!/usr/bin/env python3
"""
Test specific name extraction for Ravi Manne to understand the failure
"""

import requests
from bs4 import BeautifulSoup
import re

def test_ravi_manne_extraction():
    """Test exactly why Ravi Manne's name isn't being extracted"""
    
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
    })
    
    url = "https://lawyers.justia.com/lawyers/immigration-law/nc/apex"
    
    try:
        response = session.get(url, timeout=30)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find Ravi Manne's profile link
        ravi_link = None
        for link in soup.find_all('a', href=re.compile(r'/lawyer/.*')):
            if 'ravi' in link.get_text().lower() and 'manne' in link.get_text().lower():
                ravi_link = link
                break
        
        if not ravi_link:
            print("❌ Ravi link not found")
            return
            
        print(f"✅ Found Ravi link: '{ravi_link.get_text()}'")
        print(f"URL: {ravi_link.get('href')}")
        
        # Get his container
        container = ravi_link.find_parent(['div', 'article', 'section'])
        if not container:
            print("❌ No container found")
            return
            
        print("✅ Container found")
        
        # Test the exact same extraction logic
        print("\n=== TESTING NAME EXTRACTION LOGIC ===")
        
        # Step 1: Find name element
        name_element = container.find('a', href=re.compile(r'/lawyer/.*'))
        print(f"Step 1 - Name element found: {name_element is not None}")
        if name_element:
            name_text = name_element.get_text(strip=True)
            print(f"  Raw name text: '{name_text}'")
            
            # Step 2: CTA filter
            cta_patterns = [
                r'^read more.*$', r'^view.*profile.*$', r'^view.*lawyer.*$', 
                r'^profile$', r'^website$', r'^contact.*$', r'^call.*$',
                r'^email.*$', r'^save$', r'^compare$', r'^show.*$',
                r'^top rated.*\d+/\d+$', r'^premium$', r'^lawyer$'
            ]
            
            is_cta = any(re.match(pattern, name_text, re.IGNORECASE) for pattern in cta_patterns)
            print(f"Step 2 - Is CTA: {is_cta}")
            if is_cta:
                for pattern in cta_patterns:
                    if re.match(pattern, name_text, re.IGNORECASE):
                        print(f"  Matched CTA pattern: {pattern}")
                        
            # Step 3: Length check
            length_ok = len(name_text) > 2
            print(f"Step 3 - Length > 2: {length_ok}")
            
            if not is_cta and length_ok:
                # Step 4: Name cleaning
                print(f"Step 4 - Cleaning name...")
                cleaned_name = name_text
                print(f"  Before cleaning: '{cleaned_name}'")
                
                # Apply each cleaning step
                original = cleaned_name
                cleaned_name = re.sub(r'\s*-\s*Top Rated Lawyer \d+/\d+.*$', '', cleaned_name, flags=re.IGNORECASE)
                if cleaned_name != original:
                    print(f"  After top rated removal: '{cleaned_name}'")
                    
                original = cleaned_name
                cleaned_name = re.sub(r'\s*-\s*[A-Za-z\s]+,\s*[A-Z]{2}\s+Immigration\s+(Attorney|Lawyer).*$', '', cleaned_name, flags=re.IGNORECASE)
                if cleaned_name != original:
                    print(f"  After location removal: '{cleaned_name}'")
                    
                original = cleaned_name
                cleaned_name = re.sub(r'\s*-\s*.* with \d+ years.*$', '', cleaned_name, flags=re.IGNORECASE)
                if cleaned_name != original:
                    print(f"  After years removal: '{cleaned_name}'")
                    
                original = cleaned_name
                cleaned_name = re.sub(r'\s*-\s*(Attorney|Lawyer|Esq\.?).*$', '', cleaned_name, flags=re.IGNORECASE)
                if cleaned_name != original:
                    print(f"  After attorney/lawyer removal: '{cleaned_name}'")
                
                print(f"  Final cleaned name: '{cleaned_name.strip()}'")
                
                # Step 5: Final validation
                final_name = cleaned_name.strip()
                regex_match = re.match(r'^[A-Za-z\s\.\-\']+$', final_name)
                length_final_ok = len(final_name) > 2
                
                print(f"Step 5 - Final validation:")
                print(f"  Regex match: {regex_match is not None}")
                print(f"  Length > 2: {length_final_ok}")
                print(f"  Would extract name: {regex_match is not None and length_final_ok}")
                
                if regex_match and length_final_ok:
                    print(f"✅ WOULD EXTRACT: '{final_name}'")
                else:
                    print("❌ WOULD NOT EXTRACT")
                    if not regex_match:
                        print(f"  Regex failed for: '{final_name}'")
                        # Show which characters failed
                        for char in final_name:
                            if not re.match(r'[A-Za-z\s\.\-\']', char):
                                print(f"  Invalid character: '{char}' (ASCII {ord(char)})")
            else:
                print("❌ Failed CTA or length check")
                
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    test_ravi_manne_extraction()