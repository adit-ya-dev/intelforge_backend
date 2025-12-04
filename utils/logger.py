"""
Logging Configuration for IntelForge
Provides structured logging to console and file
"""

import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from datetime import datetime
from typing import Optional

from config.settings import settings


class ColoredFormatter(logging.Formatter):
    """Custom formatter with colors for console output"""
    
    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[36m',      # Cyan
        'INFO': '\033[32m',       # Green
        'WARNING': '\033[33m',    # Yellow
        'ERROR': '\033[31m',      # Red
        'CRITICAL': '\033[35m',   # Magenta
        'RESET': '\033[0m'        # Reset
    }
    
    def format(self, record):
        # Add color to level name
        levelname = record.levelname
        if levelname in self.COLORS:
            record.levelname = f"{self.COLORS[levelname]}{levelname}{self.COLORS['RESET']}"
        
        return super().format(record)


class IntelForgeLogger:
    """Logger wrapper for IntelForge application"""
    
    def __init__(self, name: str = "IntelForge"):
        self.logger = logging.getLogger(name)
        self.logger.setLevel(getattr(logging, settings.LOG_LEVEL.upper()))
        
        # Prevent duplicate handlers
        if self.logger.handlers:
            return
        
        # Console Handler
        if settings.LOG_TO_CONSOLE:
            console_handler = logging.StreamHandler(sys.stdout)
            console_handler.setLevel(logging.DEBUG)
            
            # Colored format for console
            console_format = ColoredFormatter(
                fmt='%(levelname)s | %(asctime)s | %(name)s | %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            console_handler.setFormatter(console_format)
            self.logger.addHandler(console_handler)
        
        # File Handler
        if settings.LOG_TO_FILE:
            # Ensure logs directory exists
            log_file = Path(settings.LOG_FILE)
            log_file.parent.mkdir(parents=True, exist_ok=True)
            
            # Rotating file handler (10MB max, keep 5 backups)
            file_handler = RotatingFileHandler(
                filename=str(log_file),
                maxBytes=10 * 1024 * 1024,  # 10 MB
                backupCount=5,
                encoding='utf-8'
            )
            file_handler.setLevel(logging.DEBUG)
            
            # Detailed format for file
            file_format = logging.Formatter(
                fmt='%(levelname)s | %(asctime)s | %(name)s | %(funcName)s:%(lineno)d | %(message)s',
                datefmt='%Y-%m-%d %H:%M:%S'
            )
            file_handler.setFormatter(file_format)
            self.logger.addHandler(file_handler)
    
    def debug(self, message: str, **kwargs):
        """Log debug message"""
        self.logger.debug(message, extra=kwargs)
    
    def info(self, message: str, **kwargs):
        """Log info message"""
        self.logger.info(message, extra=kwargs)
    
    def warning(self, message: str, **kwargs):
        """Log warning message"""
        self.logger.warning(message, extra=kwargs)
    
    def error(self, message: str, exc_info: bool = False, **kwargs):
        """Log error message"""
        self.logger.error(message, exc_info=exc_info, extra=kwargs)
    
    def critical(self, message: str, exc_info: bool = False, **kwargs):
        """Log critical message"""
        self.logger.critical(message, exc_info=exc_info, extra=kwargs)
    
    def job_start(self, job_type: str, source: str, job_id: Optional[str] = None):
        """Log start of scraping job"""
        msg = f"🚀 Starting {job_type} job for {source}"
        if job_id:
            msg += f" (ID: {job_id})"
        self.info(msg)
    
    def job_complete(self, job_type: str, source: str, records_processed: int, duration: float):
        """Log completion of scraping job"""
        self.info(
            f"✅ Completed {job_type} job for {source} | "
            f"Records: {records_processed} | Duration: {duration:.2f}s"
        )
    
    def job_failed(self, job_type: str, source: str, error: str):
        """Log failed scraping job"""
        self.error(
            f"❌ Failed {job_type} job for {source} | Error: {error}"
        )
    
    def api_call(self, provider: str, model: str, cost: Optional[float] = None):
        """Log AI API call"""
        msg = f"🤖 API Call: {provider}/{model}"
        if cost:
            msg += f" | Cost: ${cost:.4f}"
        self.debug(msg)
    
    def duplicate_found(self, entity_type: str, identifier: str):
        """Log duplicate detection"""
        self.debug(f"⚠️  Duplicate {entity_type} found: {identifier}")
    
    def new_entity(self, entity_type: str, title: str, domain: str):
        """Log new entity insertion"""
        self.info(f"✨ New {entity_type} added: {title} [{domain}]")
    
    def rate_limit_hit(self, source: str, retry_after: Optional[int] = None):
        """Log rate limit hit"""
        msg = f"⏳ Rate limit hit for {source}"
        if retry_after:
            msg += f" | Retry after: {retry_after}s"
        self.warning(msg)


# Create global logger instance
logger = IntelForgeLogger()


# Convenience function to get logger for specific module
def get_logger(name: str) -> IntelForgeLogger:
    """Get a logger instance for a specific module"""
    return IntelForgeLogger(name)


__all__ = ["logger", "get_logger", "IntelForgeLogger"]