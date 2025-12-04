"""
Startup Scraper Agent
Finds and extracts startup company data and funding information
"""

from crewai import Agent
from langchain_openai import ChatOpenAI

from config.settings import settings
from utils.logger import logger

# Import tools - FIXED
# from tools.product_hunt_tool import search_product_hunt


def create_startup_scraper_agent() -> Agent:
    """
    Create a startup scraper agent
    
    Returns:
        Agent configured to scrape startup data
    """
    
    logger.info("Creating Startup Scraper Agent")
    
    llm = ChatOpenAI(
        model=settings.CHEAP_AI_MODEL,
        temperature=0.3,
        api_key=settings.OPENAI_API_KEY
    )
    
    agent = Agent(
        role="Startup & Innovation Scout",
        goal=(
            "Identify emerging technology startups, track funding rounds, and discover "
            "innovative products across all technology domains. Focus on early-stage companies "
            "with disruptive potential and those developing defense-relevant technologies."
        ),
        backstory=(
            "You are a venture capital analyst and startup ecosystem expert. You have a keen eye "
            "for identifying promising early-stage companies before they become unicorns. "
            "You track funding patterns, founding teams, technology moats, and market positioning. "
            "You understand what makes a startup scalable and can assess commercial viability. "
            "Your insights help identify potential partners, acquisition targets, and competitive threats."
        ),
        tools=[],  # Empty for now
        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=5,
        memory=False
    )
    
    logger.info("✅ Startup Scraper Agent created")
    return agent