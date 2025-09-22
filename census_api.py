"""
Census Bureau API integration for fetching household income data
"""

import requests
import logging
from typing import List, Dict, Optional

class CensusAPI:
    """Handle Census Bureau API requests for household income data"""
    
    def __init__(self):
        self.base_url = "https://api.census.gov/data/2023/acs/acs5"  # Using 5-year data for more coverage
        # Note: No API key required for basic usage, but rate limited
        
        # State FIPS codes
        self.state_fips = {
            'NC': '37',  # North Carolina
            'NY': '36'   # New York
        }
    
    def get_places_income_data(self, state_abbr: str) -> Dict[str, float]:
        """
        Get median household income for all places (cities) in a state
        Returns dict with place names as keys and income as values
        """
        if state_abbr not in self.state_fips:
            logging.error(f"State {state_abbr} not supported")
            return {}
        
        state_fips = self.state_fips[state_abbr]
        
        # API query for median household income (B19013_001E) for all places in state
        url = f"{self.base_url}?get=NAME,B19013_001E&for=place:*&in=state:{state_fips}"
        logging.info(f"Querying Census API: {url}")
        
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            data = response.json()
            
            if not data or len(data) < 2:
                logging.warning(f"No data returned for state {state_abbr}")
                return {}
            
            # First row is headers, subsequent rows are data
            headers = data[0]
            place_income = {}
            
            for row in data[1:]:
                if len(row) >= 2:
                    place_name = row[0]  # NAME column
                    income_str = row[1]  # B19013_001E column
                    
                    # Parse place name (format: "City city, State Full Name")
                    # Since API is already scoped by state FIPS, all results are from the correct state
                    if ',' in place_name:
                        city_part = place_name.split(',')[0].strip()
                        # Remove various suffixes
                        suffixes = [' city', ' town', ' village', ' CDP', ' borough', ' township']
                        for suffix in suffixes:
                            if city_part.lower().endswith(suffix.lower()):
                                city_part = city_part[:-len(suffix)].strip()
                                break
                        
                        # Parse income (may be null for some places)
                        try:
                            if income_str and income_str != 'null':
                                income = float(income_str)
                                place_income[city_part] = income
                                logging.debug(f"Found income data for {city_part}: ${income:,.0f}")
                        except (ValueError, TypeError):
                            continue
            
            logging.info(f"Retrieved income data for {len(place_income)} places in {state_abbr}")
            return place_income
            
        except requests.exceptions.RequestException as e:
            logging.error(f"Error fetching Census data for {state_abbr}: {e}")
            return {}
        except Exception as e:
            logging.error(f"Error processing Census data for {state_abbr}: {e}")
            return {}
    
    def sort_locations_by_income(self, locations: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """
        Sort locations by median household income (highest first)
        """
        # Group locations by state to minimize API calls
        locations_by_state = {}
        for location in locations:
            state = location['state']
            if state not in locations_by_state:
                locations_by_state[state] = []
            locations_by_state[state].append(location)
        
        # Fetch income data for each state
        all_income_data = {}
        for state in locations_by_state.keys():
            income_data = self.get_places_income_data(state)
            all_income_data.update({f"{place}, {state}": income for place, income in income_data.items()})
        
        # Sort locations by income
        def get_income(location):
            city = location['city']
            state = location['state']
            
            # Try exact match first
            location_key = f"{city}, {state}"
            if location_key in all_income_data:
                return all_income_data[location_key]
            
            # Try case-insensitive match
            for key, income in all_income_data.items():
                if key.lower() == location_key.lower():
                    return income
            
            # Try partial match (in case of naming differences)
            city_lower = city.lower()
            for key, income in all_income_data.items():
                key_lower = key.lower()
                if city_lower in key_lower and state in key:
                    return income
            
            # Default income if not found (will be sorted last)
            logging.warning(f"Income data not found for {city}, {state}")
            return 0
        
        sorted_locations = sorted(locations, key=get_income, reverse=True)
        
        # Log the sorted order for debugging
        logging.info("Locations sorted by household income (highest to lowest):")
        for location in sorted_locations[:10]:  # Show top 10
            city = location['city']
            state = location['state']
            income = get_income(location)
            if income > 0:
                logging.info(f"  {city}, {state}: ${income:,.0f}")
            else:
                logging.info(f"  {city}, {state}: Income data not available")
        
        return sorted_locations