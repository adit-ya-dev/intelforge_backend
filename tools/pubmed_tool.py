"""
PubMed Tool for CrewAI
======================
CrewAI tool for searching and fetching biomedical research papers from PubMed.

PubMed E-utilities API Documentation: https://www.ncbi.nlm.nih.gov/books/NBK25501/
Rate Limits: 3 requests per second without API key, 10 requests per second with API key
"""

import time
import json
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import requests
from xml.etree import ElementTree as ET
from crewai_tools import tool 

from utils.logger import logger
from config.settings import settings


# Rate limiting configuration
PUBMED_RATE_LIMIT_SECONDS = 0.34  # ~3 requests per second
_last_request_time = 0


def _rate_limit():
    """Ensure rate limiting between PubMed API requests."""
    global _last_request_time
    current_time = time.time()
    time_since_last_request = current_time - _last_request_time
    
    if time_since_last_request < PUBMED_RATE_LIMIT_SECONDS:
        sleep_time = PUBMED_RATE_LIMIT_SECONDS - time_since_last_request
        logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f} seconds")
        time.sleep(sleep_time)
    
    _last_request_time = time.time()


def _search_pubmed_ids(query: str, max_results: int, min_date: Optional[str] = None, max_date: Optional[str] = None) -> List[str]:
    """
    Search PubMed and return list of PMIDs.
    
    Args:
        query: Search query
        max_results: Maximum number of results
        min_date: Minimum publication date (YYYY/MM/DD)
        max_date: Maximum publication date (YYYY/MM/DD)
        
    Returns:
        List of PubMed IDs (PMIDs)
    """
    _rate_limit()
    
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
    
    params = {
        "db": "pubmed",
        "term": query,
        "retmax": max_results,
        "retmode": "json",
        "sort": "relevance",
        "usehistory": "n"
    }
    
    if min_date:
        params["mindate"] = min_date
    if max_date:
        params["maxdate"] = max_date
    
    # Add API key if available
    if hasattr(settings, "PUBMED_API_KEY") and settings.PUBMED_API_KEY:
        params["api_key"] = settings.PUBMED_API_KEY
    
    try:
        response = requests.get(base_url, params=params, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        id_list = data.get("esearchresult", {}).get("idlist", [])
        
        return id_list
        
    except Exception as e:
        logger.error(f"Error searching PubMed: {str(e)}")
        return []


def _fetch_pubmed_details(pmids: List[str]) -> List[Dict]:
    """
    Fetch detailed information for a list of PMIDs.
    
    Args:
        pmids: List of PubMed IDs
        
    Returns:
        List of paper dictionaries
    """
    if not pmids:
        return []
    
    _rate_limit()
    
    base_url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
    
    params = {
        "db": "pubmed",
        "id": ",".join(pmids),
        "retmode": "xml"
    }
    
    # Add API key if available
    if hasattr(settings, "PUBMED_API_KEY") and settings.PUBMED_API_KEY:
        params["api_key"] = settings.PUBMED_API_KEY
    
    try:
        response = requests.get(base_url, params=params, timeout=30)
        response.raise_for_status()
        
        # Parse XML
        root = ET.fromstring(response.content)
        papers = []
        
        for article in root.findall(".//PubmedArticle"):
            paper = _parse_pubmed_article(article)
            if paper:
                papers.append(paper)
        
        return papers
        
    except Exception as e:
        logger.error(f"Error fetching PubMed details: {str(e)}")
        return []


def _parse_pubmed_article(article: ET.Element) -> Optional[Dict]:
    """
    Parse a PubMed article XML element.
    
    Args:
        article: XML element containing article data
        
    Returns:
        Standardized paper dictionary or None if parsing fails
    """
    try:
        # Extract PMID
        pmid_elem = article.find(".//PMID")
        pmid = pmid_elem.text if pmid_elem is not None else None
        
        # Extract title
        title_elem = article.find(".//ArticleTitle")
        title = title_elem.text if title_elem is not None else ""
        
        # Extract abstract
        abstract_parts = []
        for abstract_text in article.findall(".//AbstractText"):
            label = abstract_text.get("Label", "")
            text = abstract_text.text or ""
            if label:
                abstract_parts.append(f"{label}: {text}")
            else:
                abstract_parts.append(text)
        abstract = " ".join(abstract_parts).strip()
        
        # Extract authors
        authors = []
        for author in article.findall(".//Author"):
            last_name = author.find("LastName")
            fore_name = author.find("ForeName")
            if last_name is not None:
                name = last_name.text
                if fore_name is not None:
                    name = f"{fore_name.text} {name}"
                authors.append(name)
        
        # Extract publication date
        pub_date = article.find(".//PubDate")
        publication_date = None
        if pub_date is not None:
            year = pub_date.find("Year")
            month = pub_date.find("Month")
            day = pub_date.find("Day")
            
            if year is not None:
                year_text = year.text
                month_text = month.text if month is not None else "01"
                day_text = day.text if day is not None else "01"
                
                # Convert month name to number if needed
                month_map = {
                    "Jan": "01", "Feb": "02", "Mar": "03", "Apr": "04",
                    "May": "05", "Jun": "06", "Jul": "07", "Aug": "08",
                    "Sep": "09", "Oct": "10", "Nov": "11", "Dec": "12"
                }
                if month_text in month_map:
                    month_text = month_map[month_text]
                
                try:
                    publication_date = f"{year_text}-{month_text.zfill(2)}-{day_text.zfill(2)}"
                except:
                    publication_date = f"{year_text}-01-01"
        
        # Extract journal
        journal_elem = article.find(".//Journal/Title")
        journal_name = journal_elem.text if journal_elem is not None else None
        
        # Extract DOI
        doi = None
        for article_id in article.findall(".//ArticleId"):
            if article_id.get("IdType") == "doi":
                doi = article_id.text
                break
        
        # Extract keywords/mesh terms
        keywords = []
        for mesh_heading in article.findall(".//MeshHeading"):
            descriptor = mesh_heading.find("DescriptorName")
            if descriptor is not None:
                keywords.append(descriptor.text)
        
        # Build URL
        url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"
        
        # Check for free full text
        is_open_access = False
        for article_id in article.findall(".//ArticleId"):
            if article_id.get("IdType") == "pmc":
                is_open_access = True
                break
        
        # Build paper dictionary
        paper = {
            "title": title,
            "abstract": abstract,
            "authors": authors,
            "publication_date": publication_date,
            "source": "pubmed",
            "url": url,
            "pubmed_id": pmid,
            "doi": doi,
            "journal_name": journal_name,
            "keywords": keywords[:10],  # Limit to 10 keywords
            "is_open_access": is_open_access,
        }
        
        return paper
        
    except Exception as e:
        logger.error(f"Error parsing PubMed article: {str(e)}")
        return None


@tool("Search PubMed Papers")
def search_pubmed_papers(query_params: str) -> str:
    """
    Search for biomedical research papers on PubMed.
    
    Input should be a JSON string with the following parameters:
    - query (required): Search query string
      Supports field-specific searches:
      - [Title]: Title search
      - [Author]: Author search
      - [Journal]: Journal search
      - [MeSH Terms]: Medical Subject Headings
      Examples: "machine learning[Title]", "cancer treatment[MeSH Terms]"
    - max_results (optional): Maximum number of results to return (default: 10, max: 100)
    - min_date (optional): Minimum publication date (YYYY/MM/DD format)
    - max_date (optional): Maximum publication date (YYYY/MM/DD format)
    - days_back (optional): Only return papers from last N days (overrides date params)
    
    Returns: JSON string with list of papers matching the query.
    
    Example input:
    {
        "query": "CRISPR gene editing[Title/Abstract]",
        "max_results": 20,
        "days_back": 30
    }
    
    Common PubMed search tags:
    - [Title/Abstract]: Search in title or abstract
    - [Author]: Author name
    - [Journal]: Journal name
    - [MeSH Terms]: Medical Subject Headings
    - [Publication Type]: Article type (Review, Clinical Trial, etc.)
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
        min_date = params.get("min_date")
        max_date = params.get("max_date")
        days_back = params.get("days_back")
        
        # Calculate date range if days_back is specified
        if days_back:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days_back)
            min_date = start_date.strftime("%Y/%m/%d")
            max_date = end_date.strftime("%Y/%m/%d")
        
        logger.info(f"Searching PubMed with query: '{query}' (max_results={max_results})")
        
        # Search for PMIDs
        pmids = _search_pubmed_ids(query, max_results, min_date, max_date)
        
        if not pmids:
            logger.warning(f"No results found for query: '{query}'")
            return json.dumps({
                "success": True,
                "count": 0,
                "papers": [],
                "message": "No papers found matching the query"
            })
        
        logger.info(f"Found {len(pmids)} PMIDs, fetching details...")
        
        # Fetch details for PMIDs
        papers = _fetch_pubmed_details(pmids)
        
        # Filter out papers without abstracts
        papers = [p for p in papers if p.get("abstract")]
        
        logger.info(f"Successfully fetched {len(papers)} papers from PubMed")
        
        return json.dumps({
            "success": True,
            "count": len(papers),
            "papers": papers,
            "query": query,
            "source": "pubmed"
        }, default=str)
        
    except requests.exceptions.RequestException as e:
        error_msg = f"Network error while fetching from PubMed: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})
    except json.JSONDecodeError as e:
        error_msg = f"Invalid JSON input: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})
    except Exception as e:
        error_msg = f"Unexpected error in PubMed search: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})


# Utility function for batch searches
def batch_search_pubmed(queries: List[str], max_results_per_query: int = 10) -> List[Dict]:
    """
    Perform multiple PubMed searches with rate limiting.
    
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
            
            result = search_pubmed_papers(json.dumps(query_params))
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
    
    # Remove duplicates based on PMID
    unique_papers = []
    seen_ids = set()
    
    for paper in all_papers:
        pmid = paper.get("pubmed_id")
        if pmid and pmid not in seen_ids:
            seen_ids.add(pmid)
            unique_papers.append(paper)
    
    logger.info(f"Batch search completed: {len(unique_papers)} unique papers from {len(queries)} queries")
    return unique_papers