"""
Patent Scraper Agent
"""

from crewai import Agent
from langchain_openai import ChatOpenAI

from config.settings import settings
from utils.logger import logger

# Tools temporarily commented out
# # from tools.google_patents_tool import search_google_patents
# # from tools.lens_patents_tool import search_lens_patents


def create_patent_scraper_agent() -> Agent:
    """Create a patent scraper agent"""
    
    logger.info("Creating Patent Scraper Agent")
    
    llm = ChatOpenAI(
        model=settings.CHEAP_AI_MODEL,
        temperature=0.3,
        api_key=settings.OPENAI_API_KEY
    )
    
    agent = Agent(
        role="Patent Intelligence Analyst",
        goal="Discover newly filed and granted patents",
        backstory="Seasoned patent analyst with expertise in IP strategy",
        tools=[],  # Empty for now
        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=5,
        memory=False
    )
    
    logger.info("✅ Patent Scraper Agent created")
    return agent