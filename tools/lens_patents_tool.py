"""
Lens.org Patents Tool for CrewAI
=================================
CrewAI tool for searching and fetching patents from Lens.org API.

Lens.org API Documentation: https://docs.api.lens.org/
Rate Limits: 50 requests per minute with free API token
Requires API token: https://www.lens.org/lens/user/subscriptions
"""

import time
import json
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import requests
from crewai_tools import tool 

from utils.logger import logger
from config.settings import settings


# Rate limiting configuration
LENS_RATE_LIMIT_SECONDS = 1.2  # 50 requests per minute
_last_request_time = 0


def _rate_limit():
    """Ensure rate limiting between Lens.org API requests."""
    global _last_request_time
    current_time = time.time()
    time_since_last_request = current_time - _last_request_time
    
    if time_since_last_request < LENS_RATE_LIMIT_SECONDS:
        sleep_time = LENS_RATE_LIMIT_SECONDS - time_since_last_request
        logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f} seconds")
        time.sleep(sleep_time)
    
    _last_request_time = time.time()


def _parse_lens_patent(patent_data: Dict) -> Optional[Dict]:
    """
    Parse a patent from Lens.org API response.
    
    Args:
        patent_data: Dictionary containing patent data from API
        
    Returns:
        Standardized patent dictionary or None if parsing fails
    """
    try:
        # Extract basic information
        lens_id = patent_data.get("lens_id")
        
        # Extract title
        title = patent_data.get("title", "")
        if isinstance(title, list):
            title = title[0] if title else ""
        
        # Extract abstract
        abstract = patent_data.get("abstract", "")
        if isinstance(abstract, list):
            abstract = abstract[0] if abstract else ""
        
        # Extract patent numbers
        publication_number = patent_data.get("publication_number")
        doc_key = patent_data.get("doc_key")
        
        # Extract inventors
        inventors = []
        applicants = patent_data.get("applicant", [])
        for applicant in applicants:
            if applicant.get("extracted_name"):
                name = applicant["extracted_name"].get("value", "")
                if name:
                    inventors.append(name)
        
        # Extract assignee (first applicant organization)
        assignee = None
        for applicant in applicants:
            if applicant.get("residence"):
                assignee = applicant.get("extracted_name", {}).get("value")
                break
        
        # Extract dates
        filing_date = patent_data.get("date_published")  # Filing date
        grant_date = patent_data.get("date_published")   # Publication date (grant)
        
        # Extract jurisdictions
        jurisdictions = patent_data.get("jurisdiction", [])
        country_code = jurisdictions[0] if jurisdictions else "US"
        
        # Extract classifications
        classifications = []
        cpc_classifications = patent_data.get("classification_cpc", [])
        for cpc in cpc_classifications[:5]:  # Limit to first 5
            if isinstance(cpc, dict):
                symbol = cpc.get("symbol", "")
                if symbol:
                    classifications.append(symbol)
            elif isinstance(cpc, str):
                classifications.append(cpc)
        
        # Extract legal status
        legal_status = patent_data.get("legal_status", "unknown")
        
        # Build URL
        url = f"https://www.lens.org/lens/patent/{lens_id}"
        
        # Build patent dictionary
        patent = {
            "title": title,
            "abstract": abstract,
            "inventors": inventors[:10],  # Limit inventors
            "patent_number": publication_number or doc_key or lens_id,
            "filing_date": filing_date,
            "grant_date": grant_date,
            "source": "lens",
            "url": url,
            "assignee": assignee,
            "classifications": classifications,
            "country_code": country_code,
            "status": legal_status,
            "lens_id": lens_id,
        }
        
        return patent
        
    except Exception as e:
        logger.error(f"Error parsing Lens patent: {str(e)}")
        return None


@tool("Search Lens Patents")
def search_lens_patents(query_params: str) -> str:
    """
    Search for patents on Lens.org.
    
    Requires LENS_API_TOKEN in environment variables.
    Get your token at: https://www.lens.org/lens/user/subscriptions
    
    Input should be a JSON string with the following parameters:
    - query (required): Search query string
    - max_results (optional): Maximum number of results to return (default: 10, max: 100)
    - from_date (optional): Start date for filing date filter (YYYY-MM-DD)
    - to_date (optional): End date for filing date filter (YYYY-MM-DD)
    - jurisdiction (optional): Filter by jurisdiction/country (e.g., "US", "EP", "CN")
    - applicants (optional): Filter by applicant/assignee name
    - legal_status (optional): Filter by legal status (e.g., "Active", "Expired")
    - classification (optional): Filter by patent classification (e.g., "G06F")
    
    Returns: JSON string with list of patents matching the query.
    
    Example input:
    {
        "query": "quantum computing cryptography",
        "max_results": 20,
        "from_date": "2020-01-01",
        "jurisdiction": "US",
        "legal_status": "Active"
    }
    
    Common jurisdictions:
    - US: United States
    - EP: European Patent Office
    - WO: World Intellectual Property Organization
    - CN: China
    - JP: Japan
    """
    try:
        # Check for API token
        if not hasattr(settings, "LENS_API_TOKEN") or not settings.LENS_API_TOKEN:
            error_msg = "LENS_API_TOKEN not found in environment variables. Get your token at https://www.lens.org/lens/user/subscriptions"
            logger.error(error_msg)
            return json.dumps({"success": False, "error": error_msg})
        
        # Parse input parameters
        params = json.loads(query_params) if isinstance(query_params, str) else query_params
        
        # Validate required fields
        if "query" not in params or not params["query"]:
            error_msg = "Missing required field: query"
            logger.error(error_msg)
            return json.dumps({"success": False, "error": error_msg})
        
        query = params["query"]
        max_results = min(params.get("max_results", 10), 100)
        from_date = params.get("from_date")
        to_date = params.get("to_date")
        jurisdiction = params.get("jurisdiction")
        applicants = params.get("applicants")
        legal_status = params.get("legal_status")
        classification = params.get("classification")
        
        # Apply rate limiting
        _rate_limit()
        
        # Build Lens.org API request
        base_url = "https://api.lens.org/patent/search"
        
        # Build query object
        query_obj = {
            "query": {
                "bool": {
                    "must": [
                        {
                            "multi_match": {
                                "query": query,
                                "fields": ["title", "abstract", "description"],
                                "type": "best_fields"
                            }
                        }
                    ]
                }
            },
            "size": max_results,
            "sort": [{"date_published": "desc"}]
        }
        
        # Add optional filters
        filters = []
        
        if from_date or to_date:
            date_filter = {"range": {"date_published": {}}}
            if from_date:
                date_filter["range"]["date_published"]["gte"] = from_date
            if to_date:
                date_filter["range"]["date_published"]["lte"] = to_date
            filters.append(date_filter)
        
        if jurisdiction:
            filters.append({"term": {"jurisdiction": jurisdiction}})
        
        if applicants:
            filters.append({"match": {"applicant.extracted_name.value": applicants}})
        
        if legal_status:
            filters.append({"term": {"legal_status": legal_status}})
        
        if classification:
            filters.append({"prefix": {"classification_cpc.symbol": classification}})
        
        if filters:
            query_obj["query"]["bool"]["filter"] = filters
        
        # Set up headers
        headers = {
            "Authorization": f"Bearer {settings.LENS_API_TOKEN}",
            "Content-Type": "application/json"
        }
        
        logger.info(f"Searching Lens.org with query: '{query}' (max_results={max_results})")
        
        # Make request
        response = requests.post(
            base_url,
            json=query_obj,
            headers=headers,
            timeout=30
        )
        
        # Handle rate limiting
        if response.status_code == 429:
            logger.warning("Lens.org rate limit hit, waiting 60 seconds...")
            time.sleep(60)
            response = requests.post(base_url, json=query_obj, headers=headers, timeout=30)
        
        response.raise_for_status()
        
        # Parse response
        data = response.json()
        raw_patents = data.get("data", [])
        
        if not raw_patents:
            logger.warning(f"No results found for query: '{query}'")
            return json.dumps({
                "success": True,
                "count": 0,
                "patents": [],
                "message": "No patents found matching the query"
            })
        
        # Parse patents
        patents = []
        for patent_data in raw_patents:
            patent = _parse_lens_patent(patent_data)
            if patent and patent.get("abstract"):  # Only include patents with abstracts
                patents.append(patent)
        
        logger.info(f"Successfully fetched {len(patents)} patents from Lens.org")
        
        return json.dumps({
            "success": True,
            "count": len(patents),
            "patents": patents,
            "query": query,
            "source": "lens",
            "total_results": data.get("total", len(patents))
        }, default=str)
        
    except requests.exceptions.RequestException as e:
        error_msg = f"Network error while fetching from Lens.org: {str(e)}"
        logger.error(error_msg)
        
        # Check if it's an auth error
        if "401" in str(e) or "403" in str(e):
            error_msg += " - Check your LENS_API_TOKEN"
        
        return json.dumps({"success": False, "error": error_msg})
    except json.JSONDecodeError as e:
        error_msg = f"Invalid JSON input or response: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})
    except Exception as e:
        error_msg = f"Unexpected error in Lens.org search: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})


@tool("Get Lens Patent Details")
def get_lens_patent_details(lens_id: str) -> str:
    """
    Get detailed information about a specific patent from Lens.org.
    
    Input: lens_id (Lens.org patent ID)
    
    Returns: JSON string with detailed patent information.
    
    Example: "123-456-789-012-345"
    """
    try:
        # Check for API token
        if not hasattr(settings, "LENS_API_TOKEN") or not settings.LENS_API_TOKEN:
            error_msg = "LENS_API_TOKEN not found in environment variables"
            logger.error(error_msg)
            return json.dumps({"success": False, "error": error_msg})
        
        # Apply rate limiting
        _rate_limit()
        
        # Build API URL
        base_url = f"https://api.lens.org/patent/{lens_id}"
        
        # Set up headers
        headers = {
            "Authorization": f"Bearer {settings.LENS_API_TOKEN}",
            "Content-Type": "application/json"
        }
        
        logger.info(f"Fetching patent details for Lens ID: {lens_id}")
        
        # Make request
        response = requests.get(base_url, headers=headers, timeout=30)
        
        if response.status_code == 404:
            error_msg = f"Patent not found: {lens_id}"
            logger.warning(error_msg)
            return json.dumps({"success": False, "error": error_msg})
        
        response.raise_for_status()
        
        # Parse response
        patent_data = response.json()
        patent = _parse_lens_patent(patent_data)
        
        if not patent:
            error_msg = "Failed to parse patent data"
            logger.error(error_msg)
            return json.dumps({"success": False, "error": error_msg})
        
        logger.info(f"Successfully fetched details for patent: {lens_id}")
        
        return json.dumps({
            "success": True,
            "patent": patent,
            "source": "lens"
        }, default=str)
        
    except requests.exceptions.RequestException as e:
        error_msg = f"Network error while fetching patent details: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})
    except Exception as e:
        error_msg = f"Unexpected error fetching patent details: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})


# Utility function for batch searches
def batch_search_lens(queries: List[str], max_results_per_query: int = 10) -> List[Dict]:
    """
    Perform multiple Lens.org searches with rate limiting.
    
    Args:
        queries: List of search query strings
        max_results_per_query: Maximum results per query
        
    Returns:
        List of all unique patents found
    """
    all_patents = []
    
    for query in queries:
        try:
            query_params = {
                "query": query,
                "max_results": max_results_per_query
            }
            
            result = search_lens_patents(json.dumps(query_params))
            result_dict = json.loads(result)
            
            if result_dict.get("success"):
                patents = result_dict.get("patents", [])
                all_patents.extend(patents)
                logger.info(f"Batch search: Found {len(patents)} patents for query '{query}'")
            else:
                logger.warning(f"Batch search failed for query '{query}': {result_dict.get('error')}")
                
        except Exception as e:
            logger.error(f"Error in batch search for query '{query}': {str(e)}")
            continue
    
    # Remove duplicates based on Lens ID
    unique_patents = []
    seen_ids = set()
    
    for patent in all_patents:
        lens_id = patent.get("lens_id")
        if lens_id and lens_id not in seen_ids:
            seen_ids.add(lens_id)
            unique_patents.append(patent)
    
    logger.info(f"Batch search completed: {len(unique_patents)} unique patents from {len(queries)} queries")
    return unique_patents