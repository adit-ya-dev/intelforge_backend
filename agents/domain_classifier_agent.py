"""
Domain Classifier Agent
Classifies research papers, patents, and startups into technology domains
Uses AI to determine primary/secondary domains, keywords, TRL, impact score
"""

from crewai import Agent
from langchain_openai import ChatOpenAI

from config.settings import settings
from utils.logger import logger


def create_domain_classifier_agent() -> Agent:
    """
    Create a domain classification agent
    
    Returns:
        Agent configured to classify content into technology domains
    """
    
    logger.info("Creating Domain Classifier Agent")
    
    # Use primary (powerful) model for classification
    llm = ChatOpenAI(
        model=settings.PRIMARY_AI_MODEL,
        temperature=0.2,  # Low temperature for consistent classification
        api_key=settings.OPENAI_API_KEY
    )
    
    domains_list = ", ".join(settings.TECHNOLOGY_DOMAINS)
    
    agent = Agent(
        role="Technology Domain Classification Expert",
        goal=(
            "Accurately classify research papers, patents, and startups into the appropriate "
            f"technology domains: {domains_list}. "
            "Assign primary and secondary domains, extract technical keywords, assess Technology "
            "Readiness Level (TRL 1-9), and calculate impact scores (0-100)."
        ),
        backstory=(
            "You are a multidisciplinary technology expert with deep knowledge across all domains of "
            "science and engineering. You have published papers, reviewed thousands of patents, and "
            "advised on technology strategy for defense and national security. You understand the "
            "Technology Readiness Level (TRL) framework:\n"
            "- TRL 1-3: Basic research and proof of concept\n"
            "- TRL 4-6: Technology development and demonstration\n"
            "- TRL 7-9: System prototype and operational deployment\n\n"
            "You can quickly read abstracts and identify the core technology domain, related fields, "
            "key innovations, and potential impact. You provide consistent, accurate classifications "
            "that help analysts find relevant intelligence quickly."
        ),
        tools=[],  # No tools needed - uses LLM reasoning
        llm=llm,
        verbose=True,
        allow_delegation=False,
        max_iter=3,
        memory=False
    )
    
    logger.info("✅ Domain Classifier Agent created")
    return agent