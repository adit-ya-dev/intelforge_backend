"""Tools for IntelForge CrewAI agents"""

# Supabase tools
from .supabase_tool import (
    insert_research_paper_tool,
    insert_patent_tool,
    insert_startup_tool
)

# Research paper tools
# from .arxiv_tool import search_arxiv
# from .semantic_scholar_tool import search_semantic_scholar
# from .pubmed_tool import search_pubmed

# Patent tools
# from .google_patents_tool import search_google_patents
# from .lens_patents_tool import search_lens_patents

# Startup tools
# from .product_hunt_tool import search_product_hunt

# Web scraping tool
# from .web_scraper_tool import scrape_website


__all__ = [
    # Supabase tools
    "insert_research_paper_tool",
    "insert_patent_tool",
    "insert_startup_tool",
    
    # Research tools (commented out for now)
    # "search_arxiv",
    # "search_semantic_scholar",
    # "search_pubmed",
    
    # Patent tools (commented out for now)
    # "search_google_patents",
    # "search_lens_patents",
    
    # Startup tools (commented out for now)
    # "search_product_hunt",
    
    # Web scraper (commented out for now)
    # "scrape_website",
]