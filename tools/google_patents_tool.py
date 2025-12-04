"""
Google Patents Tool for CrewAI
==============================
CrewAI tool for searching and scraping patents from Google Patents.

Note: Google Patents does not have an official API, so this tool uses web scraping.
Be respectful of rate limits to avoid being blocked.
"""

import time
import json
import re
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import requests
from bs4 import BeautifulSoup

from crewai import tool

from utils.logger import logger
from config.settings import settings


# Rate limiting configuration - be conservative with scraping
GOOGLE_PATENTS_RATE_LIMIT_SECONDS = 5  # 5 seconds between requests
_last_request_time = 0


def _rate_limit():
    """Ensure rate limiting between Google Patents requests."""
    global _last_request_time
    current_time = time.time()
    time_since_last_request = current_time - _last_request_time
    
    if time_since_last_request < GOOGLE_PATENTS_RATE_LIMIT_SECONDS:
        sleep_time = GOOGLE_PATENTS_RATE_LIMIT_SECONDS - time_since_last_request
        logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f} seconds")
        time.sleep(sleep_time)
    
    _last_request_time = time.time()


def _parse_google_patent(patent_url: str) -> Optional[Dict]:
    """
    Scrape detailed information from a Google Patents page.
    
    Args:
        patent_url: Full URL to the patent page
        
    Returns:
        Dictionary with patent details or None if scraping fails
    """
    try:
        _rate_limit()
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        
        response = requests.get(patent_url, headers=headers, timeout=30)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, "html.parser")
        
        # Extract patent number from URL
        patent_number = patent_url.split("/patent/")[-1].split("/")[0]
        
        # Extract title
        title_elem = soup.find("h1", {"id": "title"})
        title = title_elem.text.strip() if title_elem else ""
        
        # Extract abstract
        abstract_elem = soup.find("div", {"class": "abstract"}) or soup.find("abstract")
        abstract = ""
        if abstract_elem:
            abstract = abstract_elem.get_text(strip=True)
        
        # Extract inventors
        inventors = []
        inventor_section = soup.find("dd", {"itemprop": "inventor"})
        if inventor_section:
            for inventor in inventor_section.find_all("span", {"itemprop": "name"}):
                inventors.append(inventor.text.strip())
        
        # Extract assignee
        assignee = None
        assignee_elem = soup.find("dd", {"itemprop": "assignee"})
        if assignee_elem:
            assignee_name = assignee_elem.find("span", {"itemprop": "name"})
            if assignee_name:
                assignee = assignee_name.text.strip()
        
        # Extract dates
        filing_date = None
        grant_date = None
        
        # Try to find filing date
        filing_elem = soup.find("time", {"itemprop": "filingDate"})
        if filing_elem:
            filing_date = filing_elem.get("datetime", "")
        
        # Try to find publication/grant date
        pub_elem = soup.find("time", {"itemprop": "publicationDate"})
        if pub_elem:
            grant_date = pub_elem.get("datetime", "")
        
        # Extract classifications
        classifications = []
        cpc_section = soup.find_all("span", {"itemprop": "Claim"})
        for cpc in cpc_section[:5]:  # Limit to first 5
            classification_text = cpc.text.strip()
            if classification_text:
                classifications.append(classification_text)
        
        # Determine country code from patent number
        country_code = "US"
        if patent_number.startswith("EP"):
            country_code = "EP"
        elif patent_number.startswith("WO"):
            country_code = "WO"
        elif patent_number.startswith("CN"):
            country_code = "CN"
        
        # Build patent dictionary
        patent = {
            "title": title,
            "abstract": abstract,
            "inventors": inventors,
            "patent_number": patent_number,
            "filing_date": filing_date,
            "grant_date": grant_date,
            "source": "google_patents",
            "url": patent_url,
            "assignee": assignee,
            "classifications": classifications,
            "country_code": country_code,
            "status": "granted",
        }
        
        return patent
        
    except Exception as e:
        logger.error(f"Error parsing Google Patent {patent_url}: {str(e)}")
        return None


@tool("Search Google Patents")
def search_google_patents(query_params: str) -> str:
    """
    Search for patents on Google Patents.
    
    WARNING: This tool uses web scraping and should be used sparingly to avoid being blocked.
    
    Input should be a JSON string with the following parameters:
    - query (required): Search query string
    - max_results (optional): Maximum number of results to return (default: 5, max: 20)
    - before_year (optional): Only return patents filed before this year
    - after_year (optional): Only return patents filed after this year
    - assignee (optional): Filter by assignee/company name
    - inventor (optional): Filter by inventor name
    
    Returns: JSON string with list of patents matching the query.
    
    Example input:
    {
        "query": "artificial intelligence deep learning",
        "max_results": 10,
        "after_year": 2020,
        "assignee": "Google"
    }
    
    Search tips:
    - Use specific technical terms for better results
    - Combine with assignee to find company-specific patents
    - Use year filters to focus on recent innovations
    """
    try:
        # Parse input parameters
        params = json.loads(query_params) if isinstance(query_params, str) else query_params
        
        # Validate required fields
        if "query" not in params or not params["query"]:
            error_msg = "Missing required field: query"
            logger.error(error_msg)
            return json.dumps({"success": False, "error": error_msg})
        
        query = params["query"]
        max_results = min(params.get("max_results", 5), 20)  # Cap at 20 to avoid excessive scraping
        before_year = params.get("before_year")
        after_year = params.get("after_year")
        assignee = params.get("assignee")
        inventor = params.get("inventor")
        
        # Build search query with filters
        search_terms = [query]
        
        if assignee:
            search_terms.append(f"assignee:{assignee}")
        if inventor:
            search_terms.append(f"inventor:{inventor}")
        if before_year:
            search_terms.append(f"before:priority {before_year}0101")
        if after_year:
            search_terms.append(f"after:priority {after_year}0101")
        
        full_query = " ".join(search_terms)
        
        logger.info(f"Searching Google Patents with query: '{full_query}' (max_results={max_results})")
        logger.warning("Using web scraping - be mindful of rate limits")
        
        # Apply rate limiting
        _rate_limit()
        
        # Build search URL
        search_url = f"https://patents.google.com/?q={requests.utils.quote(full_query)}"
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }
        
        # Make request to search page
        response = requests.get(search_url, headers=headers, timeout=30)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.content, "html.parser")
        
        # Find patent result links
        patent_links = []
        search_results = soup.find_all("article", class_="result")
        
        if not search_results:
            # Try alternative selector
            search_results = soup.find_all("search-result-item")
        
        for result in search_results[:max_results]:
            # Find link to patent
            link = result.find("a", href=True)
            if link and "/patent/" in link["href"]:
                patent_url = f"https://patents.google.com{link['href']}"
                if patent_url not in patent_links:
                    patent_links.append(patent_url)
        
        if not patent_links:
            logger.warning(f"No patent results found for query: '{query}'")
            return json.dumps({
                "success": True,
                "count": 0,
                "patents": [],
                "message": "No patents found matching the query. Try different search terms."
            })
        
        logger.info(f"Found {len(patent_links)} patent links, scraping details...")
        
        # Scrape details for each patent
        patents = []
        for patent_url in patent_links:
            patent = _parse_google_patent(patent_url)
            if patent and patent.get("abstract"):  # Only include patents with abstracts
                patents.append(patent)
            
            # Add extra delay to avoid overwhelming the server
            time.sleep(2)
        
        logger.info(f"Successfully scraped {len(patents)} patents from Google Patents")
        
        return json.dumps({
            "success": True,
            "count": len(patents),
            "patents": patents,
            "query": query,
            "source": "google_patents",
            "warning": "This data was obtained via web scraping. Use responsibly."
        }, default=str)
        
    except requests.exceptions.RequestException as e:
        error_msg = f"Network error while scraping Google Patents: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})
    except json.JSONDecodeError as e:
        error_msg = f"Invalid JSON input: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})
    except Exception as e:
        error_msg = f"Unexpected error in Google Patents search: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})


@tool("Get Google Patent Details")
def get_google_patent_details(patent_number: str) -> str:
    """
    Get detailed information about a specific patent from Google Patents.
    
    Input: patent_number (e.g., "US10123456B2", "EP1234567A1")
    
    Returns: JSON string with detailed patent information.
    
    Example: "US10123456B2"
    """
    try:
        # Build patent URL
        patent_url = f"https://patents.google.com/patent/{patent_number}"
        
        logger.info(f"Fetching patent details for: {patent_number}")
        
        # Scrape patent details
        patent = _parse_google_patent(patent_url)
        
        if not patent:
            error_msg = f"Failed to scrape patent details for {patent_number}"
            logger.error(error_msg)
            return json.dumps({"success": False, "error": error_msg})
        
        logger.info(f"Successfully fetched details for patent: {patent_number}")
        
        return json.dumps({
            "success": True,
            "patent": patent,
            "source": "google_patents"
        }, default=str)
        
    except Exception as e:
        error_msg = f"Error fetching Google Patent details: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})