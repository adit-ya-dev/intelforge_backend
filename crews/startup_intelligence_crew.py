"""
Startup Intelligence Crew
Orchestrates scraping, classification, and storage of startup data
"""

from typing import Dict, Any, List
from crewai import Crew, Task, Process
from datetime import datetime

from agents.startup_scraper_agent import create_startup_scraper_agent
from agents.domain_classifier_agent import create_domain_classifier_agent
from agents.database_writer_agent import create_database_writer_agent

from database.supabase_client import db_client
from utils.logger import logger
from utils.ai_client import ai_client
from config.settings import settings


class StartupIntelligenceCrew:
    """
    Startup Intelligence Crew
    Scrapes startup data, classifies them, and stores in database
    """
    
    def __init__(self):
        """Initialize the crew with agents"""
        logger.info("Initializing Startup Intelligence Crew")
        
        # Create agents
        self.scraper_agent = create_startup_scraper_agent()
        self.classifier_agent = create_domain_classifier_agent()
        self.writer_agent = create_database_writer_agent()
        
        # Track job
        self.job_id = None
        self.results = {
            "startups_found": 0,
            "startups_processed": 0,
            "startups_inserted": 0,
            "startups_failed": 0,
            "startups_skipped": 0,
            "errors": []
        }
    
    def create_tasks(self, domains: List[str] = None) -> List[Task]:
        """
        Create tasks for the crew
        
        Args:
            domains: List of domains to focus on
        
        Returns:
            List of Task objects
        """
        if not domains:
            domains = ["Artificial Intelligence", "Biotechnology", "Robotics", "Space Technology"]
        
        domains_str = ", ".join(domains)
        
        # Task 1: Scrape Startups
        scraping_task = Task(
            description=f"""
            Search for newly launched startups and products from the last {settings.LOOKBACK_HOURS} hours
            in the following technology domains: {domains_str}.
            
            Use available tools (Product Hunt, and any other available sources) to find startups.
            
            For each startup found, extract:
            - Company name
            - Website URL
            - Description
            - Founded date (if available)
            - Headquarters location
            - Founders (if available)
            - Technology focus / product category
            - Funding information (if available)
            - Key products or services
            - Source URL
            
            Prioritize:
            - Recently launched startups (last 30 days)
            - Startups with significant funding announcements
            - Companies building defense/enterprise-relevant tech
            - Y Combinator or other top accelerator companies
            
            Limit results to {settings.MAX_RESULTS_PER_SOURCE} startups per source.
            
            Return a structured list of startups with all extracted information.
            """,
            agent=self.scraper_agent,
            expected_output="A list of startups with complete metadata (name, website, description, founders, funding, technology focus)"
        )
        
        # Task 2: Classify Startups
        classification_task = Task(
            description=f"""
            For each startup from the previous task, perform detailed classification:
            
            1. Determine the PRIMARY technology domain from: {", ".join(settings.TECHNOLOGY_DOMAINS)}
            2. Identify SECONDARY domains (if applicable, max 2)
            3. Extract TECHNOLOGY FOCUS keywords (5-10 terms describing their tech stack)
            4. Assess INNOVATION SCORE (0-100) based on:
               - Uniqueness of approach
               - Technical sophistication
               - Potential disruption to existing markets
            5. Evaluate GROWTH SCORE (0-100) based on:
               - Funding trajectory
               - Team quality (if known)
               - Market size and timing
               - Traction indicators
            6. Determine MARKET POTENTIAL:
               - "low": Niche market, <$100M TAM
               - "medium": Significant market, $100M-$1B TAM
               - "high": Large market, $1B-$10B TAM
               - "very_high": Massive market, >$10B TAM
            7. Generate a concise 2-sentence SUMMARY
            8. Identify COMPETITIVE ADVANTAGES (2-4 key differentiators)
            9. Identify POTENTIAL RISKS (2-3 challenges they might face)
            
            Consider the startup's positioning, technology moat, and market dynamics.
            
            Return the startups with all classification data added.
            """,
            agent=self.classifier_agent,
            expected_output="Startups with complete classification (domain, technology focus, scores, market potential, analysis)",
            context=[scraping_task]
        )
        
        # Task 3: Store in Database
        storage_task = Task(
            description="""
            Store all classified startups in the Supabase database:
            
            For each startup:
            1. Check if it already exists (by name and website)
            2. If duplicate: 
               - Compare funding data
               - Update if funding changed
               - Skip if no changes
            3. If new:
               - Get the domain_id for the primary domain
               - Get domain_ids for secondary domains
               - Insert into startups table with all fields
               - Log success
            
            Track statistics:
            - Startups inserted
            - Startups updated (funding changes)
            - Startups skipped (no changes)
            - Startups failed (errors)
            
            Use the insert_startup_tool for database operations.
            
            Return a summary report with counts and any errors encountered.
            """,
            agent=self.writer_agent,
            expected_output="Summary report: X startups inserted, Y updated, Z skipped, W failed with error details",
            context=[classification_task]
        )
        
        return [scraping_task, classification_task, storage_task]
    
    def run(self, domains: List[str] = None) -> Dict[str, Any]:
        """
        Execute the startup intelligence crew
        
        Args:
            domains: Optional list of domains to focus on
        
        Returns:
            Dictionary with execution results
        """
        logger.info("🚀 Starting Startup Intelligence Crew")
        start_time = datetime.utcnow()
        
        # Create scraping job log
        self.job_id = db_client.create_scraping_job(
            job_type="startups",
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
                process=Process.sequential,
                verbose=True,
                memory=False
            )
            
            # Execute crew
            logger.info("Executing crew tasks...")
            result = crew.kickoff()
            
            logger.info(f"Crew execution completed: {result}")
            
            # Get AI stats
            ai_stats = ai_client.get_stats()
            
            # Update job status
            duration = (datetime.utcnow() - start_time).total_seconds()
            
            db_client.update_scraping_job(
                job_id=self.job_id,
                status="completed",
                records_found=self.results["startups_found"],
                records_processed=self.results["startups_processed"],
                records_inserted=self.results["startups_inserted"],
                records_failed=self.results["startups_failed"],
                records_skipped=self.results["startups_skipped"],
                api_calls_made=ai_stats["total_calls"],
                api_cost_usd=ai_stats["total_cost_usd"]
            )
            
            logger.info(
                f"✅ Startup Intelligence Crew completed in {duration:.2f}s | "
                f"Inserted: {self.results['startups_inserted']} | "
                f"Skipped: {self.results['startups_skipped']} | "
                f"Failed: {self.results['startups_failed']}"
            )
            
            return {
                "success": True,
                "job_id": self.job_id,
                "duration_seconds": duration,
                "results": self.results,
                "ai_cost_usd": ai_stats["total_cost_usd"]
            }
            
        except Exception as e:
            logger.error(f"❌ Startup Intelligence Crew failed: {e}", exc_info=True)
            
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