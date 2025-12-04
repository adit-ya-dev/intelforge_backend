"""
APScheduler Job Scheduler for IntelForge
Runs scraping crews every 5 minutes
"""

from typing import Optional
from datetime import datetime
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR

from config.settings import settings
from utils.logger import logger
from crews.research_intelligence_crew import ResearchIntelligenceCrew
from crews.patent_intelligence_crew import PatentIntelligenceCrew
from crews.startup_intelligence_crew import StartupIntelligenceCrew


class IntelForgeScheduler:
    """
    Scheduler for automated intelligence gathering
    Runs crews at configured intervals
    """
    
    def __init__(self):
        """Initialize the scheduler"""
        self.scheduler = BackgroundScheduler()
        self.is_running = False
        
        # Track job statistics
        self.stats = {
            "total_jobs_run": 0,
            "successful_jobs": 0,
            "failed_jobs": 0,
            "last_run": None,
            "next_run": None
        }
        
        logger.info("📅 IntelForge Scheduler initialized")
    
    def _job_listener(self, event):
        """Listen to job events for tracking"""
        if event.exception:
            self.stats["failed_jobs"] += 1
            logger.error(f"Job failed: {event.job_id} - {event.exception}")
        else:
            self.stats["successful_jobs"] += 1
            logger.info(f"Job completed: {event.job_id}")
        
        self.stats["total_jobs_run"] += 1
        self.stats["last_run"] = datetime.now()
    
    def run_research_crew(self):
        """Run research intelligence crew"""
        logger.info("=" * 60)
        logger.info("🔬 Starting Research Intelligence Crew")
        logger.info("=" * 60)
        
        try:
            crew = ResearchIntelligenceCrew()
            result = crew.run(domains=["Artificial Intelligence", "Quantum Computing"])
            
            if result["success"]:
                logger.info(
                    f"✅ Research crew completed | "
                    f"Papers: {result['results']['papers_inserted']} | "
                    f"Cost: ${result['ai_cost_usd']:.4f}"
                )
            else:
                logger.error(f"❌ Research crew failed: {result.get('error')}")
        
        except Exception as e:
            logger.error(f"❌ Research crew exception: {e}", exc_info=True)
    
    def run_patent_crew(self):
        """Run patent intelligence crew"""
        logger.info("=" * 60)
        logger.info("📜 Starting Patent Intelligence Crew")
        logger.info("=" * 60)
        
        try:
            crew = PatentIntelligenceCrew()
            result = crew.run(
                domains=["Artificial Intelligence", "Robotics"],
                countries=["US", "IN"]
            )
            
            if result["success"]:
                logger.info(
                    f"✅ Patent crew completed | "
                    f"Patents: {result['results']['patents_inserted']} | "
                    f"Cost: ${result['ai_cost_usd']:.4f}"
                )
            else:
                logger.error(f"❌ Patent crew failed: {result.get('error')}")
        
        except Exception as e:
            logger.error(f"❌ Patent crew exception: {e}", exc_info=True)
    
    def run_startup_crew(self):
        """Run startup intelligence crew"""
        logger.info("=" * 60)
        logger.info("🚀 Starting Startup Intelligence Crew")
        logger.info("=" * 60)
        
        try:
            crew = StartupIntelligenceCrew()
            result = crew.run(domains=["Artificial Intelligence", "Biotechnology"])
            
            if result["success"]:
                logger.info(
                    f"✅ Startup crew completed | "
                    f"Startups: {result['results']['startups_inserted']} | "
                    f"Cost: ${result['ai_cost_usd']:.4f}"
                )
            else:
                logger.error(f"❌ Startup crew failed: {result.get('error')}")
        
        except Exception as e:
            logger.error(f"❌ Startup crew exception: {e}", exc_info=True)
    
    def run_all_crews(self):
        """Run all intelligence crews"""
        logger.info("\n" + "=" * 60)
        logger.info("🤖 Running ALL Intelligence Crews")
        logger.info("=" * 60)
        
        start_time = datetime.now()
        
        # Run crews sequentially
        if settings.ENABLE_ARXIV or settings.ENABLE_SEMANTIC_SCHOLAR or settings.ENABLE_PUBMED:
            self.run_research_crew()
        
        if settings.ENABLE_GOOGLE_PATENTS or settings.ENABLE_LENS_PATENTS:
            self.run_patent_crew()
        
        if settings.ENABLE_STARTUPS:
            self.run_startup_crew()
        
        duration = (datetime.now() - start_time).total_seconds()
        
        logger.info("\n" + "=" * 60)
        logger.info(f"✅ All crews completed in {duration:.2f}s")
        logger.info("=" * 60 + "\n")
    
    def start(self, run_immediately: bool = False):
        """
        Start the scheduler
        
        Args:
            run_immediately: If True, run jobs immediately on start
        """
        if self.is_running:
            logger.warning("⚠️  Scheduler is already running")
            return
        
        logger.info("\n" + "=" * 60)
        logger.info("🚀 Starting IntelForge Scheduler")
        logger.info("=" * 60)
        
        # Add job listener
        self.scheduler.add_listener(self._job_listener, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR)
        
        # Add jobs
        interval_minutes = settings.SCRAPING_INTERVAL_MINUTES
        
        self.scheduler.add_job(
            func=self.run_all_crews,
            trigger=IntervalTrigger(minutes=interval_minutes),
            id='intelligence_gathering',
            name='Intelligence Gathering',
            replace_existing=True,
            max_instances=1  # Prevent overlapping runs
        )
        
        logger.info(f"📅 Scheduled job: Run every {interval_minutes} minutes")
        
        # Start scheduler
        self.scheduler.start()
        self.is_running = True
        
        # Get next run time
        job = self.scheduler.get_job('intelligence_gathering')
        if job:
            self.stats["next_run"] = job.next_run_time
            logger.info(f"⏰ Next run: {job.next_run_time}")
        
        logger.info("✅ Scheduler started successfully")
        logger.info("=" * 60 + "\n")
        
        # Run immediately if requested
        if run_immediately:
            logger.info("▶️  Running jobs immediately...")
            self.run_all_crews()
    
    def stop(self):
        """Stop the scheduler"""
        if not self.is_running:
            logger.warning("⚠️  Scheduler is not running")
            return
        
        logger.info("🛑 Stopping scheduler...")
        self.scheduler.shutdown(wait=True)
        self.is_running = False
        logger.info("✅ Scheduler stopped")
    
    def get_stats(self) -> dict:
        """Get scheduler statistics"""
        job = self.scheduler.get_job('intelligence_gathering')
        
        if job:
            self.stats["next_run"] = job.next_run_time
        
        return {
            **self.stats,
            "is_running": self.is_running,
            "interval_minutes": settings.SCRAPING_INTERVAL_MINUTES
        }
    
    def print_stats(self):
        """Print scheduler statistics"""
        stats = self.get_stats()
        
        print("\n" + "=" * 60)
        print("📊 Scheduler Statistics")
        print("=" * 60)
        print(f"Status: {'🟢 Running' if stats['is_running'] else '🔴 Stopped'}")
        print(f"Interval: {stats['interval_minutes']} minutes")
        print(f"Total Jobs Run: {stats['total_jobs_run']}")
        print(f"Successful: {stats['successful_jobs']}")
        print(f"Failed: {stats['failed_jobs']}")
        
        if stats['last_run']:
            print(f"Last Run: {stats['last_run'].strftime('%Y-%m-%d %H:%M:%S')}")
        
        if stats['next_run']:
            print(f"Next Run: {stats['next_run'].strftime('%Y-%m-%d %H:%M:%S')}")
        
        print("=" * 60 + "\n")