"""Test the scheduler (without actually running jobs)"""

from schedulers.job_scheduler import IntelForgeScheduler
from utils.logger import logger
import time

def test_scheduler():
    """Test scheduler initialization and control"""
    print("\n" + "=" * 60)
    print("Testing IntelForge Scheduler")
    print("=" * 60)
    
    # Create scheduler
    scheduler = IntelForgeScheduler()
    logger.info("✅ Scheduler created")
    
    # Print stats
    scheduler.print_stats()
    
    # Note: We're NOT starting it to avoid running expensive jobs
    logger.info("⚠️  Scheduler test completed (not started to avoid API costs)")
    logger.info("To actually start the scheduler, use: scheduler.start()")
    
    print("\n✅ Scheduler structure validated!")

if __name__ == "__main__":
    test_scheduler()