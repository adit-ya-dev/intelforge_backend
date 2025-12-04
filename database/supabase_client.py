"""
Supabase Database Client for IntelForge
Handles all database operations with error handling and logging
"""
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
import uuid
from supabase import create_client, Client
from postgrest.exceptions import APIError
from config.settings import settings
from utils.logger import logger

class SupabaseClient:
    """
    Supabase database client wrapper
    Provides CRUD operations for all tables with error handling
    """
    
    def __init__(self):
        """Initialize Supabase client"""
        try:
            self.client: Client = create_client(
                settings.SUPABASE_URL,
                settings.SUPABASE_KEY
            )
            logger.info("✅ Supabase client initialized")
        except Exception as e:
            logger.error(f"Failed to initialize Supabase client: {e}", exc_info=True)
            raise
    
    # ============================================
    # TECHNOLOGY DOMAINS
    # ============================================
    
    def get_all_domains(self) -> List[Dict[str, Any]]:
        """Get all technology domains"""
        try:
            response = self.client.table("technology_domains").select("*").execute()
            return response.data
        except Exception as e:
            logger.error(f"Error fetching domains: {e}")
            return []
    
    def get_domain_by_name(self, name: str) -> Optional[Dict[str, Any]]:
        """Get domain by name"""
        try:
            response = (
                self.client.table("technology_domains")
                .select("*")
                .eq("name", name)
                .single()
                .execute()
            )
            return response.data
        except Exception as e:
            logger.error(f"Error fetching domain '{name}': {e}")
            return None
    
    def get_domain_by_slug(self, slug: str) -> Optional[Dict[str, Any]]:
        """Get domain by slug"""
        try:
            response = (
                self.client.table("technology_domains")
                .select("*")
                .eq("slug", slug)
                .single()
                .execute()
            )
            return response.data
        except Exception as e:
            logger.error(f"Error fetching domain slug '{slug}': {e}")
            return None
    
    # ============================================
    # RESEARCH PAPERS
    # ============================================
    
    def check_paper_exists(self, doi: Optional[str] = None, title: Optional[str] = None) -> bool:
        """Check if research paper already exists"""
        try:
            if doi:
                response = (
                    self.client.table("research_papers")
                    .select("id")
                    .eq("doi", doi)
                    .execute()
                )
                if response.data:
                    return True
            
            if title:
                response = (
                    self.client.table("research_papers")
                    .select("id")
                    .eq("title", title)
                    .execute()
                )
                if response.data:
                    return True
            
            return False
        except Exception as e:
            logger.error(f"Error checking paper existence: {e}")
            return False
    
    def insert_research_paper(self, paper_data: Dict[str, Any]) -> Optional[str]:
        """
        Insert new research paper
        
        Args:
            paper_data: Dictionary with paper fields
        
        Returns:
            UUID of inserted paper or None if failed
        """
        try:
            # Check for duplicates
            if self.check_paper_exists(
                doi=paper_data.get("doi"),
                title=paper_data.get("title")
            ):
                logger.duplicate_found("research_paper", paper_data.get("title", "Unknown"))
                return None
            
            # Insert
            response = (
                self.client.table("research_papers")
                .insert(paper_data)
                .execute()
            )
            
            if response.data:
                paper_id = response.data[0]["id"]
                logger.new_entity(
                    "research_paper",
                    paper_data.get("title", "Unknown"),
                    paper_data.get("primary_domain_id", "Unknown")
                )
                return paper_id
            
            return None
            
        except Exception as e:
            logger.error(f"Error inserting research paper: {e}", exc_info=True)
            return None
    
    def get_recent_papers(
        self,
        domain_id: Optional[str] = None,
        limit: int = 50,
        hours_back: int = 24
    ) -> List[Dict[str, Any]]:
        """Get recent research papers"""
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=hours_back)
            
            query = (
                self.client.table("research_papers")
                .select("*")
                .gte("created_at", cutoff_time.isoformat())
                .order("created_at", desc=True)
                .limit(limit)
            )
            
            if domain_id:
                query = query.eq("primary_domain_id", domain_id)
            
            response = query.execute()
            return response.data
        except Exception as e:
            logger.error(f"Error fetching recent papers: {e}")
            return []
    
    def update_research_paper(
        self,
        paper_id: str,
        update_data: Dict[str, Any]
    ) -> bool:
        """Update existing research paper"""
        try:
            update_data["last_updated"] = datetime.utcnow().isoformat()
            
            response = (
                self.client.table("research_papers")
                .update(update_data)
                .eq("id", paper_id)
                .execute()
            )
            
            return len(response.data) > 0
        except Exception as e:
            logger.error(f"Error updating paper {paper_id}: {e}")
            return False
    
    # ============================================
    # PATENTS
    # ============================================
    
    def check_patent_exists(self, patent_number: str) -> bool:
        """Check if patent already exists"""
        try:
            response = (
                self.client.table("patents")
                .select("id")
                .eq("patent_number", patent_number)
                .execute()
            )
            return len(response.data) > 0
        except Exception as e:
            logger.error(f"Error checking patent existence: {e}")
            return False
    
    def insert_patent(self, patent_data: Dict[str, Any]) -> Optional[str]:
        """Insert new patent"""
        try:
            # Check for duplicates
            if self.check_patent_exists(patent_data.get("patent_number", "")):
                logger.duplicate_found("patent", patent_data.get("patent_number", "Unknown"))
                return None
            
            # Insert
            response = (
                self.client.table("patents")
                .insert(patent_data)
                .execute()
            )
            
            if response.data:
                patent_id = response.data[0]["id"]
                logger.new_entity(
                    "patent",
                    patent_data.get("title", "Unknown"),
                    patent_data.get("primary_domain_id", "Unknown")
                )
                return patent_id
            
            return None
            
        except Exception as e:
            logger.error(f"Error inserting patent: {e}", exc_info=True)
            return None
    
    def get_recent_patents(
        self,
        domain_id: Optional[str] = None,
        limit: int = 50,
        hours_back: int = 24
    ) -> List[Dict[str, Any]]:
        """Get recent patents"""
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=hours_back)
            
            query = (
                self.client.table("patents")
                .select("*")
                .gte("created_at", cutoff_time.isoformat())
                .order("created_at", desc=True)
                .limit(limit)
            )
            
            if domain_id:
                query = query.eq("primary_domain_id", domain_id)
            
            response = query.execute()
            return response.data
        except Exception as e:
            logger.error(f"Error fetching recent patents: {e}")
            return []
    
    # ============================================
    # STARTUPS
    # ============================================
    
    def check_startup_exists(self, name: str, website: Optional[str] = None) -> bool:
        """Check if startup already exists"""
        try:
            query = self.client.table("startups").select("id").eq("name", name)
            
            if website:
                query = query.eq("website", website)
            
            response = query.execute()
            return len(response.data) > 0
        except Exception as e:
            logger.error(f"Error checking startup existence: {e}")
            return False
    
    def insert_startup(self, startup_data: Dict[str, Any]) -> Optional[str]:
        """Insert new startup"""
        try:
            # Check for duplicates
            if self.check_startup_exists(
                name=startup_data.get("name", ""),
                website=startup_data.get("website")
            ):
                logger.duplicate_found("startup", startup_data.get("name", "Unknown"))
                return None
            
            # Insert
            response = (
                self.client.table("startups")
                .insert(startup_data)
                .execute()
            )
            
            if response.data:
                startup_id = response.data[0]["id"]
                logger.new_entity(
                    "startup",
                    startup_data.get("name", "Unknown"),
                    startup_data.get("primary_domain_id", "Unknown")
                )
                return startup_id
            
            return None
            
        except Exception as e:
            logger.error(f"Error inserting startup: {e}", exc_info=True)
            return None
    
    def get_recent_startups(
        self,
        domain_id: Optional[str] = None,
        limit: int = 50,
        hours_back: int = 24
    ) -> List[Dict[str, Any]]:
        """Get recent startups"""
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=hours_back)
            
            query = (
                self.client.table("startups")
                .select("*")
                .gte("created_at", cutoff_time.isoformat())
                .order("created_at", desc=True)
                .limit(limit)
            )
            
            if domain_id:
                query = query.eq("primary_domain_id", domain_id)
            
            response = query.execute()
            return response.data
        except Exception as e:
            logger.error(f"Error fetching recent startups: {e}")
            return []
    
    # ============================================
    # SCRAPING JOBS
    # ============================================
    
    def create_scraping_job(
        self,
        job_type: str,
        source: str,
        config: Optional[Dict] = None
    ) -> Optional[str]:
        """Create new scraping job log entry"""
        try:
            job_data = {
                "job_type": job_type,
                "source": source,
                "status": "running",
                "config": config or {},
                "started_at": datetime.utcnow().isoformat()
            }
            
            response = (
                self.client.table("scraping_jobs")
                .insert(job_data)
                .execute()
            )
            
            if response.data:
                return response.data[0]["id"]
            
            return None
        except Exception as e:
            logger.error(f"Error creating scraping job: {e}")
            return None
    
    def update_scraping_job(
        self,
        job_id: str,
        status: str,
        records_found: int = 0,
        records_processed: int = 0,
        records_inserted: int = 0,
        records_updated: int = 0,
        records_skipped: int = 0,
        records_failed: int = 0,
        error_message: Optional[str] = None,
        api_calls_made: int = 0,
        api_cost_usd: float = 0.0
    ) -> bool:
        """Update scraping job with results"""
        try:
            now = datetime.utcnow()
            
            # Get start time to calculate duration
            job = (
                self.client.table("scraping_jobs")
                .select("started_at")
                .eq("id", job_id)
                .single()
                .execute()
            )
            
            started_at = datetime.fromisoformat(job.data["started_at"].replace("Z", "+00:00"))
            duration = int((now - started_at).total_seconds())
            
            update_data = {
                "status": status,
                "records_found": records_found,
                "records_processed": records_processed,
                "records_inserted": records_inserted,
                "records_updated": records_updated,
                "records_skipped": records_skipped,
                "records_failed": records_failed,
                "completed_at": now.isoformat(),
                "duration_seconds": duration,
                "api_calls_made": api_calls_made,
                "api_cost_usd": api_cost_usd
            }
            
            if error_message:
                update_data["error_message"] = error_message
            
            response = (
                self.client.table("scraping_jobs")
                .update(update_data)
                .eq("id", job_id)
                .execute()
            )
            
            return len(response.data) > 0
        except Exception as e:
            logger.error(f"Error updating scraping job {job_id}: {e}")
            return False
    
    def get_recent_jobs(
        self,
        job_type: Optional[str] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """Get recent scraping jobs"""
        try:
            query = (
                self.client.table("scraping_jobs")
                .select("*")
                .order("started_at", desc=True)
                .limit(limit)
            )
            
            if job_type:
                query = query.eq("job_type", job_type)
            
            response = query.execute()
            return response.data
        except Exception as e:
            logger.error(f"Error fetching recent jobs: {e}")
            return []
    
    # ============================================
    # ALERTS
    # ============================================
    
    def create_alert(
        self,
        alert_type: str,
        title: str,
        message: str,
        entity_type: Optional[str] = None,
        entity_id: Optional[str] = None,
        domain_id: Optional[str] = None,
        priority: str = "medium"
    ) -> Optional[str]:
        """Create new alert"""
        try:
            alert_data = {
                "alert_type": alert_type,
                "title": title,
                "message": message,
                "entity_type": entity_type,
                "entity_id": entity_id,
                "domain_id": domain_id,
                "priority": priority
            }
            
            response = (
                self.client.table("alerts")
                .insert(alert_data)
                .execute()
            )
            
            if response.data:
                return response.data[0]["id"]
            
            return None
        except Exception as e:
            logger.error(f"Error creating alert: {e}")
            return None
    
    # ============================================
    # STATISTICS
    # ============================================
    
    def get_domain_stats(self) -> List[Dict[str, Any]]:
        """Get statistics for all domains"""
        try:
            response = self.client.rpc("domain_stats").execute()
            return response.data
        except Exception as e:
            logger.error(f"Error fetching domain stats: {e}")
            return []
    
    def get_daily_statistics(
        self,
        days_back: int = 7
    ) -> List[Dict[str, Any]]:
        """Get daily statistics"""
        try:
            cutoff_date = (datetime.utcnow() - timedelta(days=days_back)).date()
            
            response = (
                self.client.table("daily_statistics")
                .select("*")
                .gte("stat_date", cutoff_date.isoformat())
                .order("stat_date", desc=True)
                .execute()
            )
            return response.data
        except Exception as e:
            logger.error(f"Error fetching daily statistics: {e}")
            return []
    
    # ============================================
    # HEALTH CHECK
    # ============================================
    
    def health_check(self) -> bool:
        """Check if database connection is healthy"""
        try:
            response = self.client.table("technology_domains").select("id").limit(1).execute()
            return True
        except Exception as e:
            logger.error(f"Database health check failed: {e}")
            return False

# Create global Supabase client instance
# Only initialize if credentials are available
db_client = None

try:
    if settings.SUPABASE_URL and settings.SUPABASE_KEY:
        db_client = SupabaseClient()
    else:
        logger.warning("⚠️ Supabase credentials missing (URL or KEY). Database client not initialized.")
except Exception as e:
    logger.error(f"❌ Failed to initialize Supabase client: {e}")

__all__ = ["db_client", "SupabaseClient"]