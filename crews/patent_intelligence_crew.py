"""
Patent Intelligence Crew
Orchestrates scraping, classification, and storage of patents
"""

from typing import Dict, Any, List
from crewai import Crew, Task, Process
from datetime import datetime

from agents.patent_scraper_agent import create_patent_scraper_agent
from agents.domain_classifier_agent import create_domain_classifier_agent
from agents.database_writer_agent import create_database_writer_agent

from database.supabase_client import db_client
from utils.logger import logger
from utils.ai_client import ai_client
from config.settings import settings


class PatentIntelligenceCrew:
    """
    Patent Intelligence Crew
    Scrapes patents, classifies them, and stores in database
    """
    
    def __init__(self):
        """Initialize the crew with agents"""
        logger.info("Initializing Patent Intelligence Crew")
        
        # Create agents
        self.scraper_agent = create_patent_scraper_agent()
        self.classifier_agent = create_domain_classifier_agent()
        self.writer_agent = create_database_writer_agent()
        
        # Track job
        self.job_id = None
        self.results = {
            "patents_found": 0,
            "patents_processed": 0,
            "patents_inserted": 0,
            "patents_failed": 0,
            "patents_skipped": 0,
            "errors": []
        }
    
    def create_tasks(self, domains: List[str] = None, countries: List[str] = None) -> List[Task]:
        """
        Create tasks for the crew
        
        Args:
            domains: List of domains to focus on
            countries: List of country codes (US, IN, EP, etc.)
        
        Returns:
            List of Task objects
        """
        if not domains:
            domains = ["Artificial Intelligence", "Biotechnology", "Quantum Computing", "Robotics"]
        
        if not countries:
            countries = ["US", "IN", "EP"]  # US, India, European
        
        domains_str = ", ".join(domains)
        countries_str = ", ".join(countries)
        
        # Task 1: Scrape Patents
        scraping_task = Task(
            description=f"""
            Search for recently published or granted patents from the last {settings.LOOKBACK_HOURS} hours
            in the following technology domains: {domains_str}.
            
            Focus on these countries: {countries_str}
            
            Use available tools (Google Patents, Lens.org) to find patents.
            
            For each patent found, extract:
            - Patent number
            - Title
            - Inventors
            - Assignee (company/institution)
            - Filing date
            - Publication date
            - Grant date (if granted)
            - Abstract
            - Country code
            - Source URL
            - IPC/CPC classifications (if available)
            
            Prioritize patents from:
            - Major technology companies (Google, Microsoft, IBM, etc.)
            - Defense organizations (DRDO, DARPA, etc.)
            - Leading research institutions
            - Well-funded startups
            
            Limit results to {settings.MAX_RESULTS_PER_SOURCE} patents per source.
            
            Return a structured list of patents with all extracted information.
            """,
            agent=self.scraper_agent,
            expected_output="A list of patents with complete metadata (number, title, inventors, assignee, dates, classifications)"
        )
        
        # Task 2: Classify Patents
        classification_task = Task(
            description=f"""
            For each patent from the previous task, perform detailed classification:
            
            1. Determine the PRIMARY technology domain from: {", ".join(settings.TECHNOLOGY_DOMAINS)}
            2. Identify SECONDARY domains (if applicable, max 2)
            3. Extract 5-10 technical KEYWORDS from the patent abstract and claims
            4. Assess the INNOVATION LEVEL:
               - "incremental": Minor improvement over existing tech
               - "significant": Notable advancement with new features
               - "breakthrough": Fundamental innovation that could disrupt markets
            5. Evaluate COMMERCIAL POTENTIAL:
               - "low": Niche application, limited market
               - "medium": Viable product, moderate market size
               - "high": Strong commercial potential, large market
            6. Calculate IMPACT SCORE (0-100) based on:
               - Novelty of invention
               - Market potential
               - Assignee reputation
               - Technical sophistication
            7. Generate a concise 2-sentence SUMMARY
            8. Identify RELATED TECHNOLOGIES
            
            Consider the assignee's track record and the technical depth of the patent.
            
            Return the patents with all classification data added.
            """,
            agent=self.classifier_agent,
            expected_output="Patents with complete classification (domain, keywords, innovation level, impact score, summary)",
            context=[scraping_task]
        )
        
        # Task 3: Store in Database
        storage_task = Task(
            description="""
            Store all classified patents in the Supabase database:
            
            For each patent:
            1. Check if it already exists (by patent_number)
            2. If duplicate: Skip and log
            3. If new:
               - Get the domain_id for the primary domain
               - Get domain_ids for secondary domains
               - Insert into patents table with all fields
               - Log success
            
            Track statistics:
            - Patents inserted
            - Patents skipped (duplicates)
            - Patents failed (errors)
            
            Use the insert_patent_tool for database operations.
            
            Return a summary report with counts and any errors encountered.
            """,
            agent=self.writer_agent,
            expected_output="Summary report: X patents inserted, Y skipped, Z failed with error details",
            context=[classification_task]
        )
        
        return [scraping_task, classification_task, storage_task]
    
    def run(self, domains: List[str] = None, countries: List[str] = None) -> Dict[str, Any]:
        """
        Execute the patent intelligence crew
        
        Args:
            domains: Optional list of domains to focus on
            countries: Optional list of country codes
        
        Returns:
            Dictionary with execution results
        """
        logger.info("🚀 Starting Patent Intelligence Crew")
        start_time = datetime.utcnow()
        
        # Create scraping job log
        self.job_id = db_client.create_scraping_job(
            job_type="patents",
            source="multi_source",
            config={
                "domains": domains or [],
                "countries": countries or [],
                "lookback_hours": settings.LOOKBACK_HOURS
            }
        )
        
        try:
            # Create tasks
            tasks = self.create_tasks(domains, countries)
            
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
                records_found=self.results["patents_found"],
                records_processed=self.results["patents_processed"],
                records_inserted=self.results["patents_inserted"],
                records_failed=self.results["patents_failed"],
                records_skipped=self.results["patents_skipped"],
                api_calls_made=ai_stats["total_calls"],
                api_cost_usd=ai_stats["total_cost_usd"]
            )
            
            logger.info(
                f"✅ Patent Intelligence Crew completed in {duration:.2f}s | "
                f"Inserted: {self.results['patents_inserted']} | "
                f"Skipped: {self.results['patents_skipped']} | "
                f"Failed: {self.results['patents_failed']}"
            )
            
            return {
                "success": True,
                "job_id": self.job_id,
                "duration_seconds": duration,
                "results": self.results,
                "ai_cost_usd": ai_stats["total_cost_usd"]
            }
            
        except Exception as e:
            logger.error(f"❌ Patent Intelligence Crew failed: {e}", exc_info=True)
            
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