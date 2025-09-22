# Immigration Lawyer Scraper

## Overview

The Immigration Lawyer Scraper is a Python-based web scraping application designed to collect immigration lawyer information from multiple directory websites. The system scrapes lawyer data from sources like Avvo.com, processes locations by household income rankings using Census data, and outputs structured lawyer information to CSV files. The application features a modular provider architecture that allows for easy addition of new data sources, built-in deduplication to prevent duplicate entries, and intelligent location prioritization based on economic indicators.

## User Preferences

Preferred communication style: Simple, everyday language.

## Recent Changes

### September 22, 2025
- **Enhanced Deduplication**: Fixed deduplication logic to use email addresses instead of name+organization combinations, eliminating duplicate lawyers appearing across multiple cities (reduced from 52 duplicate entries to 3 unique lawyers)
- **Address Collection**: Added Address field to all data structures and providers, enabling collection of lawyer mailing addresses in CSV output
- **Improved Data Quality**: Clean lawyer data with proper deduplication across all 30 locations, ensuring each lawyer appears only once regardless of practice locations

## System Architecture

### Core Architecture
The application follows a modular, provider-based architecture with clear separation of concerns:

**Main Controller (`scraper_core.py`)**: Central orchestrator that manages the scraping workflow, coordinates between different providers, handles email-based data deduplication, and manages output generation.

**Provider Pattern (`data_providers.py`)**: Abstract base class system that allows pluggable data sources. Each provider implements standardized methods for searching lawyers, enabling easy addition of new directory websites without modifying core logic.

**Site-Specific Scrapers**: Dedicated scraper classes (like `AvvoScraper`) that handle the unique parsing requirements of each lawyer directory website, including custom URL building and HTML parsing logic.

### Data Processing Pipeline
The system processes data in a structured workflow:

1. **Location Prioritization**: Uses Census Bureau API to fetch household income data and rank cities by economic indicators before scraping
2. **Multi-Provider Scraping**: Iterates through enabled providers to collect lawyer data from multiple sources
3. **Deduplication**: Maintains persistent email-based deduplication using in-memory sets to prevent duplicate lawyer entries across runs and multiple cities
4. **Output Generation**: Exports results to structured CSV format with standardized columns

### Web Scraping Strategy
The application implements robust scraping practices:

**Session Management**: Uses persistent HTTP sessions with realistic browser headers to avoid detection and blocking
**Rate Limiting**: Built-in delays between requests (3-second default) to be respectful to target websites
**Error Handling**: Retry logic and comprehensive error handling for network issues and parsing failures
**Extensibility**: Provider pattern allows easy addition of new directory websites

### Data Sources Integration
**Census Bureau API Integration**: Fetches American Community Survey (ACS) data to rank locations by median household income, ensuring scraping focuses on economically relevant markets first.

**Mock Provider**: Includes testing provider with sample data to validate the complete system pipeline without making external requests.

## External Dependencies

### Web Scraping Libraries
- **requests**: HTTP client for making web requests and managing sessions
- **BeautifulSoup4**: HTML parsing and DOM navigation for extracting lawyer information from web pages
- **urllib.parse**: URL manipulation and construction for building search URLs

### Data Processing
- **pandas**: Data manipulation and CSV file operations for input/output processing
- **csv**: Native Python CSV handling for simpler file operations

### Government Data
- **Census Bureau API**: American Community Survey (ACS) 5-year estimates for median household income data (no API key required for basic usage, rate-limited)

### System Libraries
- **logging**: Application logging and debugging
- **time**: Request rate limiting and delays
- **re**: Regular expression processing for data cleaning
- **json**: Configuration and data serialization
- **sys**: System operations and exit codes

### Input/Output Files
- **sites-to-scrape.csv**: List of target websites for scraping
- **locations-of-interest.csv**: Cities and states to search (pre-populated with top 20 cities in NC and NY)
- **lawyers-scraped.csv**: Output file containing structured lawyer data with email-based deduplication, including fields: Name, Organization Name, Phone Number, Email Address, Website, Address, Location