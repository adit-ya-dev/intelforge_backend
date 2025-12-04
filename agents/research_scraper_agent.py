"""
Research Paper Scraper Agent
"""

from crewai import Agent
from langchain_openai import ChatOpenAI

from config.settings import settings
from utils.logger import logger

# Tools temporarily commented out
# # from tools.arxiv_tool import search_arxiv
# # from tools.semantic_scholar_tool import search_semantic_scholar
# # from tools.pubmed_tool import search_pubmed


def create_research_scraper_agent() -> Agent:
    """Create a research paper scraper agent"""
    
    logger.info("Creating Research Scraper Agent")
    
    llm = ChatOpenAI(
        model=settings.CHEAP_AI_MODEL,
        temperature=0.3,
        api_key=settings.OPENAI_API_KEY
    )
    
    agent = Agent(
        role="Research Paper Intelligence Specialist",
        goal="Discover the latest cutting-edge research papers",
        backstory="Expert research analyst with deep knowledge across multiple domains",
        tools=[],  # Empty for now
        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=5,
        memory=False
    )
    
    logger.info("✅ Research Scraper Agent created")
    return agent