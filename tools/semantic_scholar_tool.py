"""
Semantic Scholar Tool for CrewAI
================================
CrewAI tool for searching and fetching research papers from Semantic Scholar.

Semantic Scholar API Documentation: https://api.semanticscholar.org/
Rate Limits: 100 requests per 5 minutes (no API key required)
             5,000 requests per 5 minutes (with API key)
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
SEMANTIC_SCHOLAR_RATE_LIMIT_SECONDS = 3  # 20 requests per minute = 3 seconds per request
_last_request_time = 0


def _rate_limit():
    """Ensure rate limiting between Semantic Scholar API requests."""
    global _last_request_time
    current_time = time.time()
    time_since_last_request = current_time - _last_request_time
    
    if time_since_last_request < SEMANTIC_SCHOLAR_RATE_LIMIT_SECONDS:
        sleep_time = SEMANTIC_SCHOLAR_RATE_LIMIT_SECONDS - time_since_last_request
        logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f} seconds")
        time.sleep(sleep_time)
    
    _last_request_time = time.time()


def _parse_semantic_scholar_paper(paper_data: Dict) -> Optional[Dict]:
    """
    Parse a paper from Semantic Scholar API response.
    
    Args:
        paper_data: Dictionary containing paper data from API
        
    Returns:
        Standardized paper dictionary or None if parsing fails
    """
    try:
        # Extract basic information
        paper_id = paper_data.get("paperId")
        title = paper_data.get("title", "").strip()
        abstract = paper_data.get("abstract", "").strip() if paper_data.get("abstract") else ""
        
        # Extract authors
        authors = []
        for author in paper_data.get("authors", []):
            author_name = author.get("name")
            if author_name:
                authors.append(author_name)
        
        # Extract publication info
        year = paper_data.get("year")
        publication_date = paper_data.get("publicationDate")
        
        # If no publication_date but we have year, construct date
        if not publication_date and year:
            publication_date = f"{year}-01-01"
        
        # Extract venue/journal
        venue = paper_data.get("venue", "")
        journal = paper_data.get("journal")
        journal_name = None
        if journal:
            journal_name = journal.get("name")
        elif venue:
            journal_name = venue
        
        # Extract URLs
        url = paper_data.get("url") or f"https://www.semanticscholar.org/paper/{paper_id}"
        open_access_pdf = paper_data.get("openAccessPdf")
        pdf_link = open_access_pdf.get("url") if open_access_pdf else None
        
        # Extract citation count
        citation_count = paper_data.get("citationCount", 0)
        
        # Extract fields of study (keywords)
        fields = paper_data.get("fieldsOfStudy", [])
        keywords = [field for field in fields if field] if fields else []
        
        # Extract DOI and other identifiers
        external_ids = paper_data.get("externalIds", {})
        doi = external_ids.get("DOI")
        arxiv_id = external_ids.get("ArXiv")
        pubmed_id = external_ids.get("PubMed")
        
        # Determine if open access
        is_open_access = paper_data.get("isOpenAccess", False) or (pdf_link is not None)
        
        # Build standardized paper dictionary
        paper = {
            "title": title,
            "abstract": abstract,
            "authors": authors,
            "publication_date": publication_date,
            "source": "semantic_scholar",
            "url": url,
            "pdf_link": pdf_link,
            "citations_count": citation_count,
            "keywords": keywords,
            "doi": doi,
            "journal_name": journal_name,
            "is_open_access": is_open_access,
            "semantic_scholar_id": paper_id,
            "arxiv_id": arxiv_id,
            "pubmed_id": pubmed_id,
            "year": year,
        }
        
        return paper
        
    except Exception as e:
        logger.error(f"Error parsing Semantic Scholar paper: {str(e)}")
        return None


@tool("Search Semantic Scholar")
def search_semantic_scholar(query_params: str) -> str:
    """
    Search for research papers on Semantic Scholar.
    
    Input should be a JSON string with the following parameters:
    - query (required): Search query string
    - max_results (optional): Maximum number of results to return (default: 10, max: 100)
    - year (optional): Filter by publication year (e.g., "2023" or "2020-2023")
    - fields_of_study (optional): Filter by field (e.g., "Computer Science", "Medicine")
    - publication_types (optional): Filter by type (e.g., "JournalArticle", "Conference")
    - min_citation_count (optional): Minimum number of citations required
    - open_access_only (optional): Only return open access papers (default: False)
    - sort (optional): Sort order - "relevance" or "citationCount" (default: "relevance")
    
    Returns: JSON string with list of papers matching the query.
    
    Example input:
    {
        "query": "neural networks optimization",
        "max_results": 20,
        "year": "2023-2024",
        "min_citation_count": 10,
        "fields_of_study": "Computer Science",
        "open_access_only": true
    }
    
    Available fields of study:
    - Computer Science, Medicine, Biology, Physics, Chemistry,
    - Engineering, Materials Science, Mathematics, Economics,
    - Psychology, Sociology, Political Science, etc.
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
        max_results = min(params.get("max_results", 10), 100)
        year = params.get("year")
        fields_of_study = params.get("fields_of_study")
        publication_types = params.get("publication_types")
        min_citation_count = params.get("min_citation_count")
        open_access_only = params.get("open_access_only", False)
        sort = params.get("sort", "relevance")
        
        # Apply rate limiting
        _rate_limit()
        
        # Build API URL and parameters
        base_url = "https://api.semanticscholar.org/graph/v1/paper/search"
        
        api_params = {
            "query": query,
            "limit": max_results,
            "fields": "paperId,title,abstract,authors,year,publicationDate,citationCount,venue,journal,url,openAccessPdf,isOpenAccess,fieldsOfStudy,externalIds"
        }
        
        # Add optional filters
        if year:
            api_params["year"] = year
        if fields_of_study:
            api_params["fieldsOfStudy"] = fields_of_study
        if publication_types:
            api_params["publicationTypes"] = publication_types
        if min_citation_count:
            api_params["minCitationCount"] = min_citation_count
        if open_access_only:
            api_params["openAccessPdf"] = ""
        
        # Set up headers (include API key if available)
        headers = {"User-Agent": "IntelForge/1.0"}
        if hasattr(settings, "SEMANTIC_SCHOLAR_API_KEY") and settings.SEMANTIC_SCHOLAR_API_KEY:
            headers["x-api-key"] = settings.SEMANTIC_SCHOLAR_API_KEY
        
        logger.info(f"Searching Semantic Scholar with query: '{query}' (max_results={max_results})")
        
        # Make request
        response = requests.get(
            base_url,
            params=api_params,
            headers=headers,
            timeout=30
        )
        
        # Handle rate limiting
        if response.status_code == 429:
            logger.warning("Semantic Scholar rate limit hit, waiting 60 seconds...")
            time.sleep(60)
            response = requests.get(base_url, params=api_params, headers=headers, timeout=30)
        
        response.raise_for_status()
        
        # Parse response
        data = response.json()
        raw_papers = data.get("data", [])
        
        if not raw_papers:
            logger.warning(f"No results found for query: '{query}'")
            return json.dumps({
                "success": True,
                "count": 0,
                "papers": [],
                "message": "No papers found matching the query"
            })
        
        # Parse papers
        papers = []
        for paper_data in raw_papers:
            paper = _parse_semantic_scholar_paper(paper_data)
            if paper and paper.get("abstract"):  # Only include papers with abstracts
                papers.append(paper)
        
        # Sort by citation count if requested
        if sort == "citationCount":
            papers.sort(key=lambda x: x.get("citations_count", 0), reverse=True)
        
        logger.info(f"Successfully fetched {len(papers)} papers from Semantic Scholar")
        
        return json.dumps({
            "success": True,
            "count": len(papers),
            "papers": papers,
            "query": query,
            "source": "semantic_scholar",
            "total_results": data.get("total", len(papers))
        }, default=str)
        
    except requests.exceptions.RequestException as e:
        error_msg = f"Network error while fetching from Semantic Scholar: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})
    except json.JSONDecodeError as e:
        error_msg = f"Invalid JSON input or response: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})
    except Exception as e:
        error_msg = f"Unexpected error in Semantic Scholar search: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})


@tool("Get Paper Details from Semantic Scholar")
def get_paper_details(paper_id: str) -> str:
    """
    Get detailed information about a specific paper from Semantic Scholar.
    
    Input: paper_id (Semantic Scholar ID, DOI, ArXiv ID, or PubMed ID)
    
    Returns: JSON string with detailed paper information including references and citations.
    
    Example: "10.1038/nature14539" or "649def34f8be52c8b66281af98ae884c09aef38b"
    """
    try:
        # Apply rate limiting
        _rate_limit()
        
        # Build API URL
        base_url = f"https://api.semanticscholar.org/graph/v1/paper/{paper_id}"
        
        params = {
            "fields": "paperId,title,abstract,authors,year,publicationDate,citationCount,venue,journal,url,openAccessPdf,isOpenAccess,fieldsOfStudy,externalIds,references,citations"
        }
        
        # Set up headers
        headers = {"User-Agent": "IntelForge/1.0"}
        if hasattr(settings, "SEMANTIC_SCHOLAR_API_KEY") and settings.SEMANTIC_SCHOLAR_API_KEY:
            headers["x-api-key"] = settings.SEMANTIC_SCHOLAR_API_KEY
        
        logger.info(f"Fetching paper details for ID: {paper_id}")
        
        # Make request
        response = requests.get(base_url, params=params, headers=headers, timeout=30)
        
        if response.status_code == 404:
            error_msg = f"Paper not found: {paper_id}"
            logger.warning(error_msg)
            return json.dumps({"success": False, "error": error_msg})
        
        response.raise_for_status()
        
        # Parse response
        paper_data = response.json()
        paper = _parse_semantic_scholar_paper(paper_data)
        
        if not paper:
            error_msg = "Failed to parse paper data"
            logger.error(error_msg)
            return json.dumps({"success": False, "error": error_msg})
        
        # Add references and citations counts
        paper["references_count"] = len(paper_data.get("references", []))
        paper["citations_list_count"] = len(paper_data.get("citations", []))
        
        logger.info(f"Successfully fetched details for paper: {paper.get('title', '')[:50]}...")
        
        return json.dumps({
            "success": True,
            "paper": paper,
            "source": "semantic_scholar"
        }, default=str)
        
    except requests.exceptions.RequestException as e:
        error_msg = f"Network error while fetching paper details: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})
    except Exception as e:
        error_msg = f"Unexpected error fetching paper details: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})


# Utility function for batch searches
def batch_search_semantic_scholar(queries: List[str], max_results_per_query: int = 10) -> List[Dict]:
    """
    Perform multiple Semantic Scholar searches with rate limiting.
    
    Args:
        queries: List of search query strings
        max_results_per_query: Maximum results per query
        
    Returns:
        List of all unique papers found
    """
    all_papers = []
    
    for query in queries:
        try:
            query_params = {
                "query": query,
                "max_results": max_results_per_query
            }
            
            result = search_semantic_scholar(json.dumps(query_params))
            result_dict = json.loads(result)
            
            if result_dict.get("success"):
                papers = result_dict.get("papers", [])
                all_papers.extend(papers)
                logger.info(f"Batch search: Found {len(papers)} papers for query '{query}'")
            else:
                logger.warning(f"Batch search failed for query '{query}': {result_dict.get('error')}")
                
        except Exception as e:
            logger.error(f"Error in batch search for query '{query}': {str(e)}")
            continue
    
    # Remove duplicates based on Semantic Scholar ID
    unique_papers = []
    seen_ids = set()
    
    for paper in all_papers:
        paper_id = paper.get("semantic_scholar_id")
        if paper_id and paper_id not in seen_ids:
            seen_ids.add(paper_id)
            unique_papers.append(paper)
    
    logger.info(f"Batch search completed: {len(unique_papers)} unique papers from {len(queries)} queries")
    return unique_papers