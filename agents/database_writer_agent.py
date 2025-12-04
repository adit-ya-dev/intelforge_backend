"""
Database Writer Agent
"""

from crewai import Agent
from langchain_openai import ChatOpenAI

from config.settings import settings
from utils.logger import logger

# Tools temporarily commented out
# # from tools.supabase_tool import (
# #     insert_research_paper_tool,
# #     insert_patent_tool,
# #     insert_startup_tool
# # )


def create_database_writer_agent() -> Agent:
    """Create a database writer agent"""
    
    logger.info("Creating Database Writer Agent")
    
    llm = ChatOpenAI(
        model=settings.CHEAP_AI_MODEL,
        temperature=0.1,
        api_key=settings.OPENAI_API_KEY
    )
    
    agent = Agent(
        role="Database Operations Specialist",
        goal="Store classified data in Supabase database",
        backstory="Meticulous database administrator with expertise in data quality",
        tools=[],  # Empty for now
        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=3,
        memory=False
    )
    
    logger.info("✅ Database Writer Agent created")
    return agent