"""
Web Scraper Tool for CrewAI
============================
General-purpose web scraping tool for extracting content from websites.

Features:
- Scrape any URL and extract text content
- Extract specific elements (titles, paragraphs, links, tables)
- Parse HTML with BeautifulSoup
- Handle JavaScript-heavy sites with Selenium (optional)
- Rate limiting and error handling
- Clean and format extracted text

Author: IntelForge
Compatible with: CrewAI 1.5.0+
"""

import time
import json
from typing import Dict, List, Optional, Any
from datetime import datetime
import requests
from bs4 import BeautifulSoup
from crewai_tools import tool 

from utils.logger import logger


# Rate limiting
_last_request_time = 0
_rate_limit_seconds = 2  # 2 seconds between requests


def _wait_for_rate_limit():
    """Enforce rate limiting between requests."""
    global _last_request_time
    current_time = time.time()
    time_since_last = current_time - _last_request_time
    
    if time_since_last < _rate_limit_seconds:
        sleep_time = _rate_limit_seconds - time_since_last
        time.sleep(sleep_time)
    
    _last_request_time = time.time()


def _clean_text(text: str) -> str:
    """Clean and normalize text content."""
    if not text:
        return ""
    
    # Remove extra whitespace
    text = " ".join(text.split())
    
    # Remove common unwanted characters
    text = text.replace('\xa0', ' ')  # Non-breaking space
    text = text.replace('\u200b', '')  # Zero-width space
    
    return text.strip()


@tool("Scrape Website")
def scrape_website(url: str) -> str:
    """
    Scrape a website and extract its main content.
    
    Args:
        url: The URL of the website to scrape (must include http:// or https://)
    
    Returns:
        JSON string with scraped content including:
        - title: Page title
        - text: Main text content
        - links: List of links found
        - metadata: Additional metadata
    
    Example:
        result = scrape_website("https://example.com")
        data = json.loads(result)
        print(data["title"])
    """
    try:
        _wait_for_rate_limit()
        
        logger.info(f"🌐 Scraping website: {url}")
        
        # Send request with proper headers
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
        }
        
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        # Parse HTML
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Extract title
        title = soup.find('title')
        title = _clean_text(title.get_text()) if title else "No title found"
        
        # Remove script and style elements
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()
        
        # Extract main text content
        text_content = soup.get_text(separator='\n', strip=True)
        text_content = _clean_text(text_content)
        
        # Extract links
        links = []
        for link in soup.find_all('a', href=True):
            href = link['href']
            link_text = _clean_text(link.get_text())
            if href.startswith('http') and link_text:
                links.append({
                    "text": link_text,
                    "url": href
                })
        
        # Extract metadata
        description = soup.find('meta', attrs={'name': 'description'})
        description = description['content'] if description and 'content' in description.attrs else None
        
        keywords = soup.find('meta', attrs={'name': 'keywords'})
        keywords = keywords['content'] if keywords and 'content' in keywords.attrs else None
        
        result = {
            "success": True,
            "url": url,
            "title": title,
            "description": description,
            "keywords": keywords,
            "text": text_content[:5000],  # Limit to first 5000 chars
            "full_text_length": len(text_content),
            "links": links[:20],  # Limit to first 20 links
            "links_count": len(links),
            "scraped_at": datetime.now().isoformat()
        }
        
        logger.info(f"✅ Successfully scraped: {title}")
        return json.dumps(result, indent=2)
        
    except requests.exceptions.RequestException as e:
        error_msg = f"Request error: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return json.dumps({
            "success": False,
            "url": url,
            "error": error_msg
        })
    except Exception as e:
        error_msg = f"Scraping error: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return json.dumps({
            "success": False,
            "url": url,
            "error": error_msg
        })


@tool("Extract Specific Elements")
def extract_elements(input_data: str) -> str:
    """
    Extract specific HTML elements from a webpage.
    
    Args:
        input_data: JSON string with:
            - url: Website URL
            - elements: List of element types to extract (e.g., ["h1", "p", "table"])
            - class_name: Optional CSS class to filter by
            - id_name: Optional ID to filter by
    
    Returns:
        JSON string with extracted elements
    
    Example:
        input_data = json.dumps({
            "url": "https://example.com",
            "elements": ["h1", "h2", "p"],
            "class_name": "article-content"
        })
        result = extract_elements(input_data)
    """
    try:
        data = json.loads(input_data)
        url = data["url"]
        elements = data.get("elements", ["p"])
        class_name = data.get("class_name")
        id_name = data.get("id_name")
        
        _wait_for_rate_limit()
        
        logger.info(f"🔍 Extracting elements from: {url}")
        
        # Send request
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        # Parse HTML
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find container if class or id specified
        container = soup
        if class_name:
            container = soup.find(class_=class_name) or soup
        elif id_name:
            container = soup.find(id=id_name) or soup
        
        # Extract specified elements
        extracted = {}
        for element_type in elements:
            found_elements = container.find_all(element_type)
            extracted[element_type] = [
                _clean_text(elem.get_text()) 
                for elem in found_elements 
                if elem.get_text().strip()
            ]
        
        result = {
            "success": True,
            "url": url,
            "elements": extracted,
            "total_elements": sum(len(v) for v in extracted.values())
        }
        
        logger.info(f"✅ Extracted {result['total_elements']} elements")
        return json.dumps(result, indent=2)
        
    except Exception as e:
        error_msg = f"Extraction error: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return json.dumps({
            "success": False,
            "error": error_msg
        })


@tool("Extract Tables")
def extract_tables(url: str) -> str:
    """
    Extract all tables from a webpage.
    
    Args:
        url: Website URL containing tables
    
    Returns:
        JSON string with all tables found as 2D arrays
    
    Example:
        result = extract_tables("https://example.com/data")
        data = json.loads(result)
        for i, table in enumerate(data["tables"]):
            print(f"Table {i+1}:")
            print(table)
    """
    try:
        _wait_for_rate_limit()
        
        logger.info(f"📊 Extracting tables from: {url}")
        
        # Send request
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        # Parse HTML
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Find all tables
        tables_data = []
        tables = soup.find_all('table')
        
        for table in tables:
            # Extract headers
            headers = []
            header_row = table.find('thead')
            if header_row:
                headers = [_clean_text(th.get_text()) for th in header_row.find_all(['th', 'td'])]
            
            # Extract rows
            rows = []
            tbody = table.find('tbody') or table
            for tr in tbody.find_all('tr'):
                cells = [_clean_text(td.get_text()) for td in tr.find_all(['td', 'th'])]
                if cells and any(cells):  # Skip empty rows
                    rows.append(cells)
            
            if rows or headers:
                table_data = {
                    "headers": headers,
                    "rows": rows,
                    "row_count": len(rows)
                }
                tables_data.append(table_data)
        
        result = {
            "success": True,
            "url": url,
            "tables": tables_data,
            "table_count": len(tables_data)
        }
        
        logger.info(f"✅ Extracted {len(tables_data)} tables")
        return json.dumps(result, indent=2)
        
    except Exception as e:
        error_msg = f"Table extraction error: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return json.dumps({
            "success": False,
            "url": url,
            "error": error_msg
        })


@tool("Get Page Links")
def get_page_links(input_data: str) -> str:
    """
    Extract all links from a webpage with optional filtering.
    
    Args:
        input_data: JSON string with:
            - url: Website URL
            - filter_domain: Optional - only return links to this domain
            - internal_only: Optional - only return internal links (default: False)
    
    Returns:
        JSON string with all links found
    
    Example:
        input_data = json.dumps({
            "url": "https://example.com",
            "internal_only": True
        })
        result = get_page_links(input_data)
    """
    try:
        data = json.loads(input_data)
        url = data["url"]
        filter_domain = data.get("filter_domain")
        internal_only = data.get("internal_only", False)
        
        _wait_for_rate_limit()
        
        logger.info(f"🔗 Extracting links from: {url}")
        
        # Send request
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        # Parse HTML
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Extract base domain for internal link checking
        from urllib.parse import urlparse
        base_domain = urlparse(url).netloc
        
        # Extract all links
        links = []
        for link in soup.find_all('a', href=True):
            href = link['href']
            link_text = _clean_text(link.get_text())
            
            # Make relative URLs absolute
            if href.startswith('/'):
                href = f"https://{base_domain}{href}"
            elif not href.startswith('http'):
                continue
            
            # Apply filters
            link_domain = urlparse(href).netloc
            
            if internal_only and link_domain != base_domain:
                continue
            
            if filter_domain and filter_domain not in href:
                continue
            
            links.append({
                "text": link_text or "No text",
                "url": href,
                "domain": link_domain,
                "is_internal": link_domain == base_domain
            })
        
        result = {
            "success": True,
            "url": url,
            "links": links,
            "link_count": len(links),
            "base_domain": base_domain
        }
        
        logger.info(f"✅ Found {len(links)} links")
        return json.dumps(result, indent=2)
        
    except Exception as e:
        error_msg = f"Link extraction error: {str(e)}"
        logger.error(f"❌ {error_msg}")
        return json.dumps({
            "success": False,
            "error": error_msg
        })


# Batch scraping utility
def scrape_multiple_urls(urls: List[str]) -> List[Dict]:
    """
    Scrape multiple URLs in sequence (not a CrewAI tool, helper function).
    
    Args:
        urls: List of URLs to scrape
    
    Returns:
        List of scraped results
    """
    results = []
    for url in urls:
        result_json = scrape_website(url)
        result = json.loads(result_json)
        results.append(result)
        
        # Extra delay between URLs
        time.sleep(1)
    
    return results


if __name__ == "__main__":
    # Test the scraper
    print("Testing Web Scraper Tool...")
    
    # Test 1: Basic scraping
    print("\n1. Testing basic scraping...")
    result = scrape_website("https://example.com")
    data = json.loads(result)
    print(f"Title: {data.get('title')}")
    print(f"Success: {data.get('success')}")
    
    # Test 2: Extract elements
    print("\n2. Testing element extraction...")
    input_data = json.dumps({
        "url": "https://example.com",
        "elements": ["h1", "p"]
    })
    result = extract_elements(input_data)
    data = json.loads(result)
    print(f"Elements found: {data.get('total_elements')}")
    
    print("\n✅ All tests completed!")