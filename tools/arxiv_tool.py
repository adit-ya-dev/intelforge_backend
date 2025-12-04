"""
arXiv Tool for CrewAI
====================
CrewAI tool for searching and fetching research papers from arXiv.

arXiv API Documentation: https://arxiv.org/help/api/
Rate Limits: No official limit, but requests should be throttled to ~3 seconds between calls.
"""

import time
import json
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import requests
from xml.etree import ElementTree as ET

# ✅ FIXED IMPORT
from crewai import tool

from utils.logger import logger
from config.settings import settings


# Rate limiting - 3 seconds between requests
ARXIV_RATE_LIMIT_SECONDS = 3
_last_request_time = 0


def _rate_limit():
    """Ensure rate limiting between arXiv API requests."""
    global _last_request_time
    current_time = time.time()
    time_since_last_request = current_time - _last_request_time
    
    if time_since_last_request < ARXIV_RATE_LIMIT_SECONDS:
        sleep_time = ARXIV_RATE_LIMIT_SECONDS - time_since_last_request
        logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f} seconds")
        time.sleep(sleep_time)
    
    _last_request_time = time.time()


def _parse_arxiv_entry(entry: ET.Element) -> Optional[Dict]:
    """
    Parse a single arXiv entry from XML response.
    
    Args:
        entry: XML element containing paper data
        
    Returns:
        Dictionary with parsed paper data or None if parsing fails
    """
    try:
        # Namespace for arXiv API
        ns = {
            'atom': 'http://www.w3.org/2005/Atom',
            'arxiv': 'http://arxiv.org/schemas/atom'
        }
        
        # Extract basic information
        arxiv_id = entry.find('atom:id', ns).text.split('/abs/')[-1]
        title = entry.find('atom:title', ns).text.strip().replace('\n', ' ')
        summary = entry.find('atom:summary', ns).text.strip().replace('\n', ' ')
        
        # Extract authors
        authors = []
        for author in entry.findall('atom:author', ns):
            name = author.find('atom:name', ns)
            if name is not None:
                authors.append(name.text.strip())
        
        # Extract dates
        published = entry.find('atom:published', ns).text.split('T')[0]
        updated = entry.find('atom:updated', ns).text.split('T')[0]
        
        # Extract categories (tags)
        categories = []
        for category in entry.findall('atom:category', ns):
            term = category.get('term')
            if term:
                categories.append(term)
        
        # Extract links
        pdf_link = None
        abs_link = None
        for link in entry.findall('atom:link', ns):
            link_type = link.get('type')
            href = link.get('href')
            if link_type == 'application/pdf':
                pdf_link = href
            elif link_type == 'text/html':
                abs_link = href
        
        # Extract DOI if available
        doi = None
        doi_elem = entry.find('arxiv:doi', ns)
        if doi_elem is not None:
            doi = doi_elem.text
        
        # Extract comment (often contains journal info)
        comment = None
        comment_elem = entry.find('arxiv:comment', ns)
        if comment_elem is not None:
            comment = comment_elem.text
        
        # Build paper dictionary
        paper = {
            "title": title,
            "abstract": summary,
            "authors": authors,
            "publication_date": published,
            "updated_date": updated,
            "source": "arxiv",
            "url": abs_link or f"https://arxiv.org/abs/{arxiv_id}",
            "pdf_link": pdf_link,
            "arxiv_id": arxiv_id,
            "doi": doi,
            "keywords": categories,
            "comment": comment,
            "is_open_access": True,  # All arXiv papers are open access
        }
        
        return paper
        
    except Exception as e:
        logger.error(f"Error parsing arXiv entry: {str(e)}")
        return None


@tool("Search arXiv Papers")
def search_arxiv_papers(query_params: str) -> str:
    """
    Search for research papers on arXiv.
    
    Input should be a JSON string with the following parameters:
    - query (required): Search query string
      Supports field-specific searches:
      - ti: title
      - au: author
      - abs: abstract
      - cat: category
      Examples: "quantum computing", "ti:transformer au:vaswani", "cat:cs.AI"
    - max_results (optional): Maximum number of results to return (default: 10, max: 100)
    - start (optional): Starting index for pagination (default: 0)
    - sort_by (optional): Sort order - "relevance" or "lastUpdatedDate" (default: "relevance")
    - days_back (optional): Only return papers from last N days (default: None)
    
    Returns: JSON string with list of papers matching the query.
    
    Example input:
    {
        "query": "machine learning optimization",
        "max_results": 20,
        "sort_by": "lastUpdatedDate",
        "days_back": 30
    }
    
    Common arXiv categories:
    - cs.AI: Artificial Intelligence
    - cs.LG: Machine Learning
    - cs.CV: Computer Vision
    - cs.CL: Computation and Language (NLP)
    - cs.RO: Robotics
    - q-bio: Quantitative Biology
    - physics: Physics papers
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
        max_results = min(params.get("max_results", 10), 100)  # Cap at 100
        start = params.get("start", 0)
        sort_by = params.get("sort_by", "relevance")
        days_back = params.get("days_back")
        
        # Apply rate limiting
        _rate_limit()
        
        # Build arXiv API URL
        base_url = "http://export.arxiv.org/api/query"
        arxiv_params = {
            "search_query": query,
            "start": start,
            "max_results": max_results,
            "sortBy": sort_by,
            "sortOrder": "descending"
        }
        
        logger.info(f"Searching arXiv with query: '{query}' (max_results={max_results})")
        
        # Make request to arXiv API
        response = requests.get(
            base_url,
            params=arxiv_params,
            timeout=30,
            headers={"User-Agent": "IntelForge/1.0"}
        )
        response.raise_for_status()
        
        # Parse XML response
        root = ET.fromstring(response.content)
        ns = {'atom': 'http://www.w3.org/2005/Atom'}
        
        # Extract entries
        entries = root.findall('atom:entry', ns)
        
        if not entries:
            logger.warning(f"No results found for query: '{query}'")
            return json.dumps({
                "success": True,
                "count": 0,
                "papers": [],
                "message": "No papers found matching the query"
            })
        
        # Parse each entry
        papers = []
        for entry in entries:
            paper = _parse_arxiv_entry(entry)
            if paper:
                # Filter by date if days_back is specified
                if days_back:
                    paper_date = datetime.strptime(paper["publication_date"], "%Y-%m-%d")
                    cutoff_date = datetime.now() - timedelta(days=days_back)
                    if paper_date < cutoff_date:
                        continue
                
                papers.append(paper)
        
        logger.info(f"Successfully fetched {len(papers)} papers from arXiv")
        
        return json.dumps({
            "success": True,
            "count": len(papers),
            "papers": papers,
            "query": query,
            "source": "arxiv"
        }, default=str)
        
    except requests.exceptions.RequestException as e:
        error_msg = f"Network error while fetching from arXiv: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})
    except ET.ParseError as e:
        error_msg = f"Error parsing arXiv XML response: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})
    except json.JSONDecodeError as e:
        error_msg = f"Invalid JSON input: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})
    except Exception as e:
        error_msg = f"Unexpected error in arXiv search: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})


# Additional utility function for batch searches (not a CrewAI tool)
def batch_search_arxiv(queries: List[str], max_results_per_query: int = 10) -> List[Dict]:
    """
    Perform multiple arXiv searches in sequence with rate limiting.
    
    Args:
        queries: List of search query strings
        max_results_per_query: Maximum results per query
        
    Returns:
        List of all papers found across all queries
    """
    all_papers = []
    
    for query in queries:
        try:
            query_params = {
                "query": query,
                "max_results": max_results_per_query
            }
            
            result = search_arxiv_papers(json.dumps(query_params))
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
    
    # Remove duplicates based on arXiv ID
    unique_papers = []
    seen_ids = set()
    
    for paper in all_papers:
        arxiv_id = paper.get("arxiv_id")
        if arxiv_id and arxiv_id not in seen_ids:
            seen_ids.add(arxiv_id)
            unique_papers.append(paper)
    
    logger.info(f"Batch search completed: {len(unique_papers)} unique papers from {len(queries)} queries")
    return unique_papers