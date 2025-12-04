"""
Product Hunt Tool for CrewAI
============================
CrewAI tool for searching and fetching startup data from Product Hunt.

Product Hunt API Documentation: https://api.producthunt.com/v2/docs
Requires API token: https://www.producthunt.com/v2/oauth/applications
Rate Limits: Varies based on API plan
"""

import time
import json
from typing import List, Dict, Optional
from datetime import datetime, timedelta
import requests
from crewai_tools import tool 

from utils.logger import logger
from config.settings import settings


# Rate limiting configuration
PRODUCT_HUNT_RATE_LIMIT_SECONDS = 2  # Conservative rate limit
_last_request_time = 0


def _rate_limit():
    """Ensure rate limiting between Product Hunt API requests."""
    global _last_request_time
    current_time = time.time()
    time_since_last_request = current_time - _last_request_time
    
    if time_since_last_request < PRODUCT_HUNT_RATE_LIMIT_SECONDS:
        sleep_time = PRODUCT_HUNT_RATE_LIMIT_SECONDS - time_since_last_request
        logger.debug(f"Rate limiting: sleeping for {sleep_time:.2f} seconds")
        time.sleep(sleep_time)
    
    _last_request_time = time.time()


def _parse_product_hunt_post(post_data: Dict) -> Optional[Dict]:
    """
    Parse a Product Hunt post into startup data.
    
    Args:
        post_data: Dictionary containing post data from API
        
    Returns:
        Standardized startup dictionary or None if parsing fails
    """
    try:
        # Extract basic information
        post_id = post_data.get("id")
        name = post_data.get("name", "").strip()
        tagline = post_data.get("tagline", "").strip()
        description = post_data.get("description", "").strip()
        
        # Combine tagline and description for full description
        full_description = f"{tagline}. {description}".strip()
        
        # Extract website URL
        website = post_data.get("website")
        
        # Extract launch date
        created_at = post_data.get("createdAt")
        launch_date = None
        if created_at:
            try:
                launch_date = datetime.fromisoformat(created_at.replace("Z", "+00:00")).strftime("%Y-%m-%d")
            except:
                pass
        
        # Extract vote count (indicator of popularity)
        votes_count = post_data.get("votesCount", 0)
        
        # Extract topics/tags
        topics = []
        topics_data = post_data.get("topics", {}).get("edges", [])
        for topic_edge in topics_data:
            topic_node = topic_edge.get("node", {})
            topic_name = topic_node.get("name")
            if topic_name:
                topics.append(topic_name)
        
        # Extract makers (founders)
        makers = []
        makers_data = post_data.get("makers", {}).get("edges", [])
        for maker_edge in makers_data:
            maker_node = maker_edge.get("node", {})
            maker_name = maker_node.get("name")
            if maker_name:
                makers.append(maker_name)
        
        # Extract thumbnail/logo
        thumbnail = post_data.get("thumbnail", {})
        logo_url = thumbnail.get("url") if thumbnail else None
        
        # Build Product Hunt URL
        slug = post_data.get("slug", post_id)
        product_hunt_url = f"https://www.producthunt.com/posts/{slug}"
        
        # Build startup dictionary
        startup = {
            "name": name,
            "description": full_description,
            "website": website,
            "source": "product_hunt",
            "founded_date": launch_date,
            "founders": makers,
            "tags": topics,
            "logo_url": logo_url,
            "social_media": {
                "product_hunt": product_hunt_url,
                "votes": votes_count
            },
            "product_hunt_id": post_id,
            "product_hunt_slug": slug,
        }
        
        return startup
        
    except Exception as e:
        logger.error(f"Error parsing Product Hunt post: {str(e)}")
        return None


def _execute_graphql_query(query: str, variables: Dict = None) -> Optional[Dict]:
    """
    Execute a GraphQL query against Product Hunt API.
    
    Args:
        query: GraphQL query string
        variables: Optional variables for the query
        
    Returns:
        Response data or None if request fails
    """
    try:
        # Check for API token
        if not hasattr(settings, "PRODUCT_HUNT_API_TOKEN") or not settings.PRODUCT_HUNT_API_TOKEN:
            logger.error("PRODUCT_HUNT_API_TOKEN not found in environment variables")
            return None
        
        # Apply rate limiting
        _rate_limit()
        
        # Set up headers
        headers = {
            "Authorization": f"Bearer {settings.PRODUCT_HUNT_API_TOKEN}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
        
        # Build request payload
        payload = {"query": query}
        if variables:
            payload["variables"] = variables
        
        # Make request
        response = requests.post(
            "https://api.producthunt.com/v2/api/graphql",
            json=payload,
            headers=headers,
            timeout=30
        )
        
        response.raise_for_status()
        
        data = response.json()
        
        # Check for GraphQL errors
        if "errors" in data:
            logger.error(f"GraphQL errors: {data['errors']}")
            return None
        
        return data.get("data")
        
    except Exception as e:
        logger.error(f"Error executing GraphQL query: {str(e)}")
        return None


@tool("Search Product Hunt")
def search_product_hunt(query_params: str) -> str:
    """
    Search for startups and products on Product Hunt.
    
    Requires PRODUCT_HUNT_API_TOKEN in environment variables.
    Get your token at: https://www.producthunt.com/v2/oauth/applications
    
    Input should be a JSON string with the following parameters:
    - query (optional): Search query string (if not provided, returns trending products)
    - max_results (optional): Maximum number of results to return (default: 10, max: 50)
    - featured (optional): Only return featured products (default: False)
    - days_back (optional): Only return products launched in last N days (default: 30)
    - topic (optional): Filter by topic (e.g., "AI", "Developer Tools", "SaaS")
    
    Returns: JSON string with list of startups matching the query.
    
    Example input:
    {
        "query": "artificial intelligence",
        "max_results": 20,
        "days_back": 7,
        "featured": true
    }
    
    Popular topics:
    - AI, Machine Learning, Developer Tools, SaaS, Design Tools,
    - Productivity, Analytics, Marketing, Finance, Health & Fitness
    """
    try:
        # Check for API token
        if not hasattr(settings, "PRODUCT_HUNT_API_TOKEN") or not settings.PRODUCT_HUNT_API_TOKEN:
            error_msg = "PRODUCT_HUNT_API_TOKEN not found in environment variables. Get your token at https://www.producthunt.com/v2/oauth/applications"
            logger.error(error_msg)
            return json.dumps({"success": False, "error": error_msg})
        
        # Parse input parameters
        params = json.loads(query_params) if isinstance(query_params, str) else query_params
        
        query = params.get("query", "")
        max_results = min(params.get("max_results", 10), 50)
        featured = params.get("featured", False)
        days_back = params.get("days_back", 30)
        topic = params.get("topic")
        
        # Calculate date filter
        after_date = (datetime.now() - timedelta(days=days_back)).strftime("%Y-%m-%dT%H:%M:%SZ")
        
        # Build GraphQL query
        graphql_query = """
        query($first: Int!, $after: String, $order: PostsOrder, $featured: Boolean, $topic: String) {
          posts(first: $first, after: $after, order: $order, featured: $featured, postedAfter: $after, topic: $topic) {
            edges {
              node {
                id
                name
                tagline
                description
                slug
                website
                votesCount
                createdAt
                thumbnail {
                  url
                }
                topics {
                  edges {
                    node {
                      name
                    }
                  }
                }
                makers {
                  edges {
                    node {
                      name
                      username
                    }
                  }
                }
              }
            }
            pageInfo {
              hasNextPage
              endCursor
            }
          }
        }
        """
        
        # Set up variables
        variables = {
            "first": max_results,
            "after": after_date,
            "order": "VOTES",  # Order by popularity
        }
        
        if featured:
            variables["featured"] = True
        
        if topic:
            variables["topic"] = topic
        
        logger.info(f"Searching Product Hunt (query='{query}', max_results={max_results})")
        
        # Execute query
        data = _execute_graphql_query(graphql_query, variables)
        
        if not data:
            error_msg = "Failed to fetch data from Product Hunt API"
            logger.error(error_msg)
            return json.dumps({"success": False, "error": error_msg})
        
        # Extract posts
        posts_edges = data.get("posts", {}).get("edges", [])
        
        if not posts_edges:
            logger.warning("No products found on Product Hunt")
            return json.dumps({
                "success": True,
                "count": 0,
                "startups": [],
                "message": "No products found matching the criteria"
            })
        
        # Parse posts into startups
        startups = []
        for edge in posts_edges:
            post_node = edge.get("node", {})
            
            # Filter by query if provided
            if query:
                name = post_node.get("name", "").lower()
                tagline = post_node.get("tagline", "").lower()
                description = post_node.get("description", "").lower()
                
                # Check if query matches name, tagline, or description
                if not (query.lower() in name or query.lower() in tagline or query.lower() in description):
                    continue
            
            startup = _parse_product_hunt_post(post_node)
            if startup and startup.get("website"):  # Only include startups with websites
                startups.append(startup)
        
        logger.info(f"Successfully fetched {len(startups)} startups from Product Hunt")
        
        return json.dumps({
            "success": True,
            "count": len(startups),
            "startups": startups,
            "query": query or "trending products",
            "source": "product_hunt"
        }, default=str)
        
    except requests.exceptions.RequestException as e:
        error_msg = f"Network error while fetching from Product Hunt: {str(e)}"
        logger.error(error_msg)
        
        # Check if it's an auth error
        if "401" in str(e) or "403" in str(e):
            error_msg += " - Check your PRODUCT_HUNT_API_TOKEN"
        
        return json.dumps({"success": False, "error": error_msg})
    except json.JSONDecodeError as e:
        error_msg = f"Invalid JSON input: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})
    except Exception as e:
        error_msg = f"Unexpected error in Product Hunt search: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})


@tool("Get Product Hunt Product Details")
def get_product_hunt_details(product_slug: str) -> str:
    """
    Get detailed information about a specific product from Product Hunt.
    
    Input: product_slug (Product Hunt slug, e.g., "chatgpt")
    
    Returns: JSON string with detailed product/startup information.
    
    Example: "chatgpt"
    """
    try:
        # Check for API token
        if not hasattr(settings, "PRODUCT_HUNT_API_TOKEN") or not settings.PRODUCT_HUNT_API_TOKEN:
            error_msg = "PRODUCT_HUNT_API_TOKEN not found in environment variables"
            logger.error(error_msg)
            return json.dumps({"success": False, "error": error_msg})
        
        # Build GraphQL query
        graphql_query = """
        query($slug: String!) {
          post(slug: $slug) {
            id
            name
            tagline
            description
            slug
            website
            votesCount
            createdAt
            thumbnail {
              url
            }
            topics {
              edges {
                node {
                  name
                }
              }
            }
            makers {
              edges {
                node {
                  name
                  username
                  headline
                }
              }
            }
            comments {
              totalCount
            }
          }
        }
        """
        
        variables = {"slug": product_slug}
        
        logger.info(f"Fetching Product Hunt details for: {product_slug}")
        
        # Execute query
        data = _execute_graphql_query(graphql_query, variables)
        
        if not data or not data.get("post"):
            error_msg = f"Product not found: {product_slug}"
            logger.warning(error_msg)
            return json.dumps({"success": False, "error": error_msg})
        
        # Parse post
        post_data = data["post"]
        startup = _parse_product_hunt_post(post_data)
        
        if not startup:
            error_msg = "Failed to parse product data"
            logger.error(error_msg)
            return json.dumps({"success": False, "error": error_msg})
        
        # Add comment count
        comments_count = post_data.get("comments", {}).get("totalCount", 0)
        startup["social_media"]["comments"] = comments_count
        
        logger.info(f"Successfully fetched details for: {product_slug}")
        
        return json.dumps({
            "success": True,
            "startup": startup,
            "source": "product_hunt"
        }, default=str)
        
    except Exception as e:
        error_msg = f"Error fetching Product Hunt details: {str(e)}"
        logger.error(error_msg)
        return json.dumps({"success": False, "error": error_msg})


# Utility function for batch searches
def batch_search_product_hunt(topics: List[str], max_results_per_topic: int = 10) -> List[Dict]:
    """
    Search Product Hunt for multiple topics.
    
    Args:
        topics: List of topic names to search
        max_results_per_topic: Maximum results per topic
        
    Returns:
        List of all unique startups found
    """
    all_startups = []
    
    for topic in topics:
        try:
            query_params = {
                "topic": topic,
                "max_results": max_results_per_topic,
                "days_back": 30
            }
            
            result = search_product_hunt(json.dumps(query_params))
            result_dict = json.loads(result)
            
            if result_dict.get("success"):
                startups = result_dict.get("startups", [])
                all_startups.extend(startups)
                logger.info(f"Batch search: Found {len(startups)} startups for topic '{topic}'")
            else:
                logger.warning(f"Batch search failed for topic '{topic}': {result_dict.get('error')}")
                
        except Exception as e:
            logger.error(f"Error in batch search for topic '{topic}': {str(e)}")
            continue
    
    # Remove duplicates based on website or Product Hunt ID
    unique_startups = []
    seen_identifiers = set()
    
    for startup in all_startups:
        identifier = startup.get("website") or startup.get("product_hunt_id")
        if identifier and identifier not in seen_identifiers:
            seen_identifiers.add(identifier)
            unique_startups.append(startup)
    
    logger.info(f"Batch search completed: {len(unique_startups)} unique startups from {len(topics)} topics")
    return unique_startups