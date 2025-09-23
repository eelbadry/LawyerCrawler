#!/usr/bin/env python3
"""
Test the fixes by running scraper on Apex, NC only
"""

import requests
from justia_scraper import JustiaScraper
import logging

# Set up logging to see the debug messages
logging.basicConfig(level=logging.DEBUG)

def test_apex_fixes():
    """Test fixes on Apex, NC"""
    
    print("=== TESTING FIXES ON APEX, NC ===")
    
    # Create session and scraper
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,image/apng,*/*;q=0.8',
    })
    
    scraper = JustiaScraper(session)
    
    try:
        # Test scraping Apex, NC
        lawyers = scraper.scrape_location("Apex", "NC", max_pages=1)
        
        print(f"\n=== RESULTS ===")
        print(f"Total lawyers found: {len(lawyers)}")
        
        # Check for Ravi Manne
        ravi_found = False
        karina_has_address = False
        
        for lawyer in lawyers:
            print(f"\nLawyer: {lawyer['Name']}")
            print(f"  Phone: {lawyer['Phone Number']}")
            print(f"  Address: {lawyer['Address']}")
            print(f"  Website: {lawyer['Website']}")
            
            # Check for Ravi Manne
            if 'ravi' in lawyer['Name'].lower() and 'manne' in lawyer['Name'].lower():
                ravi_found = True
                print("  ✅ RAVI MANNE FOUND!")
                
            # Check for Karina's address
            if 'karina' in lawyer['Name'].lower() and 'garcia' in lawyer['Name'].lower():
                if lawyer['Address'] and lawyer['Address'].strip():
                    karina_has_address = True
                    print("  ✅ KARINA HAS ADDRESS!")
                else:
                    print("  ❌ Karina missing address")
        
        print(f"\n=== ISSUE VERIFICATION ===")
        print(f"Issue #1 - Ravi Manne found: {'✅ FIXED' if ravi_found else '❌ STILL MISSING'}")
        print(f"Issue #2 - Karina has address: {'✅ FIXED' if karina_has_address else '❌ STILL MISSING'}")
        
        # Show total count improvement
        print(f"\nTotal lawyers: {len(lawyers)} (previously was ~6)")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_apex_fixes()