"""
Supabase Tools for CrewAI
Tools for database operations
"""

from typing import Type, Any
from pydantic import BaseModel, Field
from crewai.tools import BaseTool

from database.supabase_client import db_client
from utils.logger import logger


# Input schemas
class ResearchPaperInput(BaseModel):
    """Input for inserting research paper"""
    paper_data: dict = Field(..., description="Dictionary containing paper data")


class PatentInput(BaseModel):
    """Input for inserting patent"""
    patent_data: dict = Field(..., description="Dictionary containing patent data")


class StartupInput(BaseModel):
    """Input for inserting startup"""
    startup_data: dict = Field(..., description="Dictionary containing startup data")


# Tool implementations
class InsertResearchPaperTool(BaseTool):
    name: str = "insert_research_paper"
    description: str = "Insert a new research paper into the database"
    args_schema: Type[BaseModel] = ResearchPaperInput

    def _run(self, paper_data: dict) -> str:
        """Insert research paper"""
        try:
            paper_id = db_client.insert_research_paper(paper_data)
            if paper_id:
                return f"Successfully inserted paper with ID: {paper_id}"
            else:
                return "Failed to insert paper (might be duplicate)"
        except Exception as e:
            logger.error(f"Error in insert_research_paper tool: {e}")
            return f"Error: {str(e)}"


class InsertPatentTool(BaseTool):
    name: str = "insert_patent"
    description: str = "Insert a new patent into the database"
    args_schema: Type[BaseModel] = PatentInput

    def _run(self, patent_data: dict) -> str:
        """Insert patent"""
        try:
            patent_id = db_client.insert_patent(patent_data)
            if patent_id:
                return f"Successfully inserted patent with ID: {patent_id}"
            else:
                return "Failed to insert patent (might be duplicate)"
        except Exception as e:
            logger.error(f"Error in insert_patent tool: {e}")
            return f"Error: {str(e)}"


class InsertStartupTool(BaseTool):
    name: str = "insert_startup"
    description: str = "Insert a new startup into the database"
    args_schema: Type[BaseModel] = StartupInput

    def _run(self, startup_data: dict) -> str:
        """Insert startup"""
        try:
            startup_id = db_client.insert_startup(startup_data)
            if startup_id:
                return f"Successfully inserted startup with ID: {startup_id}"
            else:
                return "Failed to insert startup (might be duplicate)"
        except Exception as e:
            logger.error(f"Error in insert_startup tool: {e}")
            return f"Error: {str(e)}"


# Create tool instances
insert_research_paper_tool = InsertResearchPaperTool()
insert_patent_tool = InsertPatentTool()
insert_startup_tool = InsertStartupTool()


__all__ = [
    "insert_research_paper_tool",
    "insert_patent_tool",
    "insert_startup_tool",
    "InsertResearchPaperTool",
    "InsertPatentTool",
    "InsertStartupTool",
]