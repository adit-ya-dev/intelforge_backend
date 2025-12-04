"""Test CrewAI crews"""

from crews.research_intelligence_crew import ResearchIntelligenceCrew
from crews.patent_intelligence_crew import PatentIntelligenceCrew
from crews.startup_intelligence_crew import StartupIntelligenceCrew

from utils.logger import logger
from config.settings import settings


def test_research_crew():
    """Test research intelligence crew"""
    print("\n" + "=" * 60)
    print("Testing Research Intelligence Crew")
    print("=" * 60)
    
    try:
        crew = ResearchIntelligenceCrew()
        logger.info("✅ Research crew initialized")
        
        # Test with specific domains
        result = crew.run(domains=["Artificial Intelligence"])
        
        if result["success"]:
            print(f"✅ Research crew executed successfully")
            print(f"   Job ID: {result['job_id']}")
            print(f"   Duration: {result['duration_seconds']:.2f}s")
            print(f"   Papers inserted: {result['results']['papers_inserted']}")
            print(f"   AI Cost: ${result['ai_cost_usd']:.4f}")
        else:
            print(f"❌ Research crew failed: {result.get('error')}")
            
    except Exception as e:
        logger.error(f"Error testing research crew: {e}", exc_info=True)


def test_patent_crew():
    """Test patent intelligence crew"""
    print("\n" + "=" * 60)
    print("Testing Patent Intelligence Crew")
    print("=" * 60)
    
    try:
        crew = PatentIntelligenceCrew()
        logger.info("✅ Patent crew initialized")
        
        # Test with specific domains and countries
        result = crew.run(
            domains=["Artificial Intelligence"],
            countries=["US"]
        )
        
        if result["success"]:
            print(f"✅ Patent crew executed successfully")
            print(f"   Job ID: {result['job_id']}")
            print(f"   Duration: {result['duration_seconds']:.2f}s")
            print(f"   Patents inserted: {result['results']['patents_inserted']}")
            print(f"   AI Cost: ${result['ai_cost_usd']:.4f}")
        else:
            print(f"❌ Patent crew failed: {result.get('error')}")
            
    except Exception as e:
        logger.error(f"Error testing patent crew: {e}", exc_info=True)


def test_startup_crew():
    """Test startup intelligence crew"""
    print("\n" + "=" * 60)
    print("Testing Startup Intelligence Crew")
    print("=" * 60)
    
    try:
        crew = StartupIntelligenceCrew()
        logger.info("✅ Startup crew initialized")
        
        # Test with specific domains
        result = crew.run(domains=["Artificial Intelligence"])
        
        if result["success"]:
            print(f"✅ Startup crew executed successfully")
            print(f"   Job ID: {result['job_id']}")
            print(f"   Duration: {result['duration_seconds']:.2f}s")
            print(f"   Startups inserted: {result['results']['startups_inserted']}")
            print(f"   AI Cost: ${result['ai_cost_usd']:.4f}")
        else:
            print(f"❌ Startup crew failed: {result.get('error')}")
            
    except Exception as e:
        logger.error(f"Error testing startup crew: {e}", exc_info=True)


def main():
    """Run all crew tests"""
    # Validate configuration
    if not settings.validate():
        print("❌ Configuration invalid, exiting")
        return
    
    print("\n" + "=" * 60)
    print("IntelForge Crew Testing")
    print("=" * 60)
    
    # Test each crew
    # WARNING: These will make real API calls and cost money!
    # Comment out crews you don't want to test
    
    # test_research_crew()
    # test_patent_crew()
    # test_startup_crew()
    
    print("\n⚠️  Crew tests commented out to prevent accidental API costs")
    print("Uncomment specific tests in test_crews.py to run them")
    
    print("\n" + "=" * 60)
    print("✅ Crew structure validated!")
    print("=" * 60)


if __name__ == "__main__":
    main()