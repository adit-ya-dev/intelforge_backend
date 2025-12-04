"""
IntelForge Backend - Main Entry Point
AI-Powered Technology Intelligence Platform

This is the main application that orchestrates automated scraping,
classification, and storage of technology intelligence data.
"""

import sys
import signal
import time
from datetime import datetime

from config.settings import settings
from utils.logger import logger
from database.supabase_client import db_client
from schedulers.job_scheduler import IntelForgeScheduler


class IntelForgeApp:
    """Main IntelForge Application"""
    
    def __init__(self):
        """Initialize the application"""
        self.scheduler = None
        self.is_running = False
        
        logger.info("\n" + "=" * 60)
        logger.info("🚀 IntelForge - Technology Intelligence Platform")
        logger.info("=" * 60)
    
    def validate_configuration(self) -> bool:
        """Validate all required configuration"""
        logger.info("🔍 Validating configuration...")
        
        # Validate settings
        if not settings.validate():
            logger.error("❌ Configuration validation failed")
            return False
        
        # Test database connection
        logger.info("🔌 Testing database connection...")
        if not db_client.health_check():
            logger.error("❌ Database connection failed")
            return False
        
        logger.info("✅ Database connection healthy")
        
        # Check if scheduler is enabled
        if not settings.ENABLE_SCHEDULER:
            logger.warning("⚠️  Scheduler is disabled in configuration")
        
        logger.info("✅ Configuration validated successfully")
        return True
    
    def setup_signal_handlers(self):
        """Setup signal handlers for graceful shutdown"""
        def signal_handler(sig, frame):
            logger.info("\n⚠️  Received interrupt signal")
            self.stop()
            sys.exit(0)
        
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        logger.info("✅ Signal handlers registered")
    
    def display_welcome_banner(self):
        """Display welcome banner with system info"""
        logger.info("\n" + "=" * 60)
        logger.info("📋 System Configuration")
        logger.info("=" * 60)
        
        settings.display()
        
        logger.info("\n" + "=" * 60)
        logger.info("📊 Data Sources Status")
        logger.info("=" * 60)
        
        sources_status = {
            "Research Papers": {
                "arXiv": settings.ENABLE_ARXIV,
                "Semantic Scholar": settings.ENABLE_SEMANTIC_SCHOLAR,
                "PubMed": settings.ENABLE_PUBMED,
            },
            "Patents": {
                "Google Patents": settings.ENABLE_GOOGLE_PATENTS,
                "Lens.org": settings.ENABLE_LENS_PATENTS,
            },
            "Startups": {
                "Product Hunt": settings.ENABLE_STARTUPS,
            }
        }
        
        for category, sources in sources_status.items():
            print(f"\n{category}:")
            for source, enabled in sources.items():
                status = "✅" if enabled else "❌"
                print(f"  {status} {source}")
        
        logger.info("\n" + "=" * 60)
    
    def start(self, run_immediately: bool = False):
        """
        Start the IntelForge application
        
        Args:
            run_immediately: If True, run scraping jobs immediately on start
        """
        logger.info("\n" + "=" * 60)
        logger.info("🚀 Starting IntelForge Application")
        logger.info("=" * 60)
        
        # Validate configuration
        if not self.validate_configuration():
            logger.error("❌ Startup failed due to configuration errors")
            sys.exit(1)
        
        # Display welcome banner
        self.display_welcome_banner()
        
        # Setup signal handlers for graceful shutdown
        self.setup_signal_handlers()
        
        # Check if scheduler is enabled
        if not settings.ENABLE_SCHEDULER:
            logger.warning("⚠️  Scheduler is disabled. Enable it in .env (ENABLE_SCHEDULER=true)")
            logger.info("Application initialized but not running scheduled jobs")
            return
        
        # Initialize and start scheduler
        try:
            self.scheduler = IntelForgeScheduler()
            self.scheduler.start(run_immediately=run_immediately)
            self.is_running = True
            
            logger.info("\n" + "=" * 60)
            logger.info("✅ IntelForge is now running!")
            logger.info("=" * 60)
            logger.info(f"⏰ Scraping interval: {settings.SCRAPING_INTERVAL_MINUTES} minutes")
            logger.info("Press Ctrl+C to stop")
            logger.info("=" * 60 + "\n")
            
        except Exception as e:
            logger.error(f"❌ Failed to start scheduler: {e}", exc_info=True)
            sys.exit(1)
    
    def stop(self):
        """Stop the application gracefully"""
        logger.info("\n" + "=" * 60)
        logger.info("🛑 Stopping IntelForge Application")
        logger.info("=" * 60)
        
        if self.scheduler and self.is_running:
            self.scheduler.stop()
        
        self.is_running = False
        
        logger.info("✅ IntelForge stopped successfully")
        logger.info("=" * 60 + "\n")
    
    def run_once(self):
        """Run all scraping crews once and exit"""
        logger.info("\n" + "=" * 60)
        logger.info("▶️  Running IntelForge Once")
        logger.info("=" * 60)
        
        # Validate configuration
        if not self.validate_configuration():
            logger.error("❌ Run failed due to configuration errors")
            sys.exit(1)
        
        # Create temporary scheduler
        try:
            scheduler = IntelForgeScheduler()
            scheduler.run_all_crews()
            
            # Print final stats
            scheduler.print_stats()
            
            logger.info("✅ One-time run completed")
            
        except Exception as e:
            logger.error(f"❌ Run failed: {e}", exc_info=True)
            sys.exit(1)
    
    def keep_alive(self):
        """Keep the application running"""
        try:
            while self.is_running:
                time.sleep(1)
                
                # Print stats every hour
                if datetime.now().minute == 0 and datetime.now().second < 2:
                    if self.scheduler:
                        self.scheduler.print_stats()
        
        except KeyboardInterrupt:
            self.stop()


def main():
    """Main entry point"""
    # Create application instance
    app = IntelForgeApp()
    
    # Parse command line arguments
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == "start":
            # Start with scheduler (default mode)
            run_immediately = "--now" in sys.argv
            app.start(run_immediately=run_immediately)
            app.keep_alive()
        
        elif command == "run":
            # Run once and exit
            app.run_once()
        
        elif command == "test":
            # Test mode - validate configuration only
            logger.info("🧪 Test Mode - Validating Configuration")
            if app.validate_configuration():
                app.display_welcome_banner()
                logger.info("✅ All tests passed!")
            else:
                logger.error("❌ Tests failed")
                sys.exit(1)
        
        elif command == "help" or command == "--help" or command == "-h":
            print_help()
        
        else:
            logger.error(f"❌ Unknown command: {command}")
            print_help()
            sys.exit(1)
    
    else:
        # No arguments - start with scheduler
        app.start(run_immediately=False)
        app.keep_alive()


def print_help():
    """Print help message"""
    help_text = """
╔══════════════════════════════════════════════════════════════════════════╗
║                                                                          ║
║                    IntelForge - Technology Intelligence                  ║
║                                                                          ║
╚══════════════════════════════════════════════════════════════════════════╝

USAGE:
    python main.py [COMMAND] [OPTIONS]

COMMANDS:
    start               Start the application with scheduler (default)
    start --now         Start and run jobs immediately
    run                 Run all scraping crews once and exit
    test                Validate configuration and test connections
    help                Show this help message

EXAMPLES:
    python main.py                      # Start with scheduler
    python main.py start --now          # Start and run immediately
    python main.py run                  # Run once and exit
    python main.py test                 # Test configuration

CONFIGURATION:
    Edit .env file to configure:
    - API keys (OpenAI, Anthropic, Supabase)
    - Scraping interval (SCRAPING_INTERVAL_MINUTES)
    - Data sources (ENABLE_ARXIV, ENABLE_GOOGLE_PATENTS, etc.)

For more information, visit: https://github.com/adit-ya-dev/intelforge
"""
    print(help_text)


if __name__ == "__main__":
    main()