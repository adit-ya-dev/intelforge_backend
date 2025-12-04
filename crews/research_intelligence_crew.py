"""
Research Intelligence Crew
Orchestrates scraping, classification, and storage of research papers
"""

from typing import Dict, Any, List
from crewai import Crew, Task, Process
from datetime import datetime

from agents.research_scraper_agent import create_research_scraper_agent
from agents.domain_classifier_agent import create_domain_classifier_agent
from agents.database_writer_agent import create_database_writer_agent

from database.supabase_client import db_client
from utils.logger import logger
from utils.ai_client import ai_client
from config.settings import settings


class ResearchIntelligenceCrew:
    """
    Research Intelligence Crew
    Scrapes research papers, classifies them, and stores in database
    """
    
    def __init__(self):
        """Initialize the crew with agents"""
        logger.info("Initializing Research Intelligence Crew")
        
        # Create agents
        self.scraper_agent = create_research_scraper_agent()
        self.classifier_agent = create_domain_classifier_agent()
        self.writer_agent = create_database_writer_agent()
        
        # Track job
        self.job_id = None
        self.results = {
            "papers_found": 0,
            "papers_processed": 0,
            "papers_inserted": 0,
            "papers_failed": 0,
            "papers_skipped": 0,
            "errors": []
        }
    
    def create_tasks(self, domains: List[str] = None) -> List[Task]:
        """
        Create tasks for the crew
        
        Args:
            domains: List of domains to focus on (e.g., ["AI", "Quantum"])
        
        Returns:
            List of Task objects
        """
        if not domains:
            domains = ["Artificial Intelligence", "Biotechnology", "Quantum Computing"]
        
        domains_str = ", ".join(domains)
        
        # Task 1: Scrape Research Papers
        scraping_task = Task(
            description=f"""
            Search for the latest research papers published in the last {settings.LOOKBACK_HOURS} hours
            across the following technology domains: {domains_str}.
            
            Use available tools (arXiv, Semantic Scholar, PubMed) to find papers.
            
            For each paper found, extract:
            - Title
            - Authors
            - Abstract
            - Publication date
            - DOI (if available)
            - Source URL
            - PDF URL (if available)
            
            Focus on high-quality, impactful research. Limit results to {settings.MAX_RESULTS_PER_SOURCE} 
            papers per source to avoid overwhelming the system.
            
            Return a structured list of papers with all extracted information.
            """,
            agent=self.scraper_agent,
            expected_output="A list of research papers with complete metadata (title, authors, abstract, dates, URLs)"
        )
        
        # Task 2: Classify Papers
        classification_task = Task(
            description=f"""
            For each research paper from the previous task, perform detailed classification:
            
            1. Determine the PRIMARY technology domain from: {", ".join(settings.TECHNOLOGY_DOMAINS)}
            2. Identify SECONDARY domains (if applicable, max 2)
            3. Extract 5-10 technical KEYWORDS
            4. Assess Technology Readiness Level (TRL 1-9):
               - TRL 1-3: Basic research and proof of concept
               - TRL 4-6: Technology development and demonstration
               - TRL 7-9: System prototype and operational deployment
            5. Calculate IMPACT SCORE (0-100) based on:
               - Novelty of approach
               - Potential applications
               - Research quality
               - Citations (if available)
            6. Generate a concise 2-sentence SUMMARY
            7. Extract KEY FINDINGS (3-5 main points)
            8. Identify RELATED TECHNOLOGIES
            
            Use your expertise to make accurate assessments. Be consistent in classification.
            
            Return the papers with all classification data added.
            """,
            agent=self.classifier_agent,
            expected_output="Research papers with complete classification (domain, keywords, TRL, impact score, summary)",
            context=[scraping_task]
        )
        
        # Task 3: Store in Database
        storage_task = Task(
            description="""
            Store all classified research papers in the Supabase database:
            
            For each paper:
            1. Check if it already exists (by DOI or exact title match)
            2. If duplicate: Skip and log
            3. If new:
               - Get the domain_id for the primary domain
               - Get domain_ids for secondary domains
               - Insert into research_papers table
               - Log success
            
            Track statistics:
            - Papers inserted
            - Papers skipped (duplicates)
            - Papers failed (errors)
            
            Use the insert_research_paper_tool for database operations.
            
            Return a summary report with counts and any errors encountered.
            """,
            agent=self.writer_agent,
            expected_output="Summary report: X papers inserted, Y skipped, Z failed with error details",
            context=[classification_task]
        )
        
        return [scraping_task, classification_task, storage_task]
    
    def run(self, domains: List[str] = None) -> Dict[str, Any]:
        """
        Execute the research intelligence crew
        
        Args:
            domains: Optional list of domains to focus on
        
        Returns:
            Dictionary with execution results
        """
        logger.info("🚀 Starting Research Intelligence Crew")
        start_time = datetime.utcnow()
        
        # Create scraping job log
        self.job_id = db_client.create_scraping_job(
            job_type="research_papers",
            source="multi_source",
            config={"domains": domains or [], "lookback_hours": settings.LOOKBACK_HOURS}
        )
        
        try:
            # Create tasks
            tasks = self.create_tasks(domains)
            
            # Create crew
            crew = Crew(
                agents=[self.scraper_agent, self.classifier_agent, self.writer_agent],
                tasks=tasks,
                process=Process.sequential,  # Tasks run one after another
                verbose=True,
                memory=False
            )
            
            # Execute crew
            logger.info("Executing crew tasks...")
            result = crew.kickoff()
            
            # Parse results (crew returns string output)
            logger.info(f"Crew execution completed: {result}")
            
            # Get AI client stats for cost tracking
            ai_stats = ai_client.get_stats()
            
            # Update job status
            duration = (datetime.utcnow() - start_time).total_seconds()
            
            db_client.update_scraping_job(
                job_id=self.job_id,
                status="completed",
                records_found=self.results["papers_found"],
                records_processed=self.results["papers_processed"],
                records_inserted=self.results["papers_inserted"],
                records_failed=self.results["papers_failed"],
                records_skipped=self.results["papers_skipped"],
                api_calls_made=ai_stats["total_calls"],
                api_cost_usd=ai_stats["total_cost_usd"]
            )
            
            logger.info(
                f"✅ Research Intelligence Crew completed in {duration:.2f}s | "
                f"Inserted: {self.results['papers_inserted']} | "
                f"Skipped: {self.results['papers_skipped']} | "
                f"Failed: {self.results['papers_failed']}"
            )
            
            return {
                "success": True,
                "job_id": self.job_id,
                "duration_seconds": duration,
                "results": self.results,
                "ai_cost_usd": ai_stats["total_cost_usd"]
            }
            
        except Exception as e:
            logger.error(f"❌ Research Intelligence Crew failed: {e}", exc_info=True)
            
            # Update job as failed
            if self.job_id:
                db_client.update_scraping_job(
                    job_id=self.job_id,
                    status="failed",
                    error_message=str(e)
                )
            
            return {
                "success": False,
                "job_id": self.job_id,
                "error": str(e),
                "results": self.results
            }