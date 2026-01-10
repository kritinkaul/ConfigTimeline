"""FastAPI application with route handlers."""
from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from datetime import datetime
import logging
import sqlite3
from typing import List

from config import CORS_ORIGINS, RATE_LIMIT_ENABLED, RATE_LIMIT_PER_MINUTE, LOG_LEVEL, LOG_FORMAT, MAX_SEARCH_RESULTS, API_HOST, API_PORT
from models import ConfigUpdate, ConfigResponse, DiffRequest, DiffResponse
from database import (
    get_db, init_db, get_latest_version, get_config_at_timestamp,
    get_current_config
)

# Configure logging
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL.upper()),
    format=LOG_FORMAT
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Config Manager API",
    description="API for managing and versioning service configurations",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Rate limiting setup
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)


def get_rate_limit():
    """Dependency for rate limiting - can be disabled via config."""
    if not RATE_LIMIT_ENABLED:
        return lambda: None
    return Depends(lambda: None)  # Rate limit is applied via decorator


@app.on_event("startup")
async def startup_event():
    """Initialize database on application startup."""
    logger.info("Starting Config Manager API...")
    try:
        init_db()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise


@app.get("/")
async def root():
    """Health check endpoint."""
    return {"status": "ok", "message": "Config Manager API"}


@app.get("/services")
@limiter.limit(f"{RATE_LIMIT_PER_MINUTE}/minute")
async def get_services(request: Request):
    """
    Get list of all unique service names.
    
    Returns:
        dict: Dictionary containing list of service names
    """
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT DISTINCT service_name 
            FROM configs 
            ORDER BY service_name
        """)
        services = [row[0] for row in cursor.fetchall()]
        
        conn.close()
        logger.info(f"Retrieved {len(services)} services")
        return {"services": services}
    except Exception as e:
        logger.error(f"Error retrieving services: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve services")


@app.get("/environments")
@limiter.limit(f"{RATE_LIMIT_PER_MINUTE}/minute")
async def get_environments(request: Request):
    """
    Get list of all unique environments.
    
    Returns:
        dict: Dictionary containing list of environment names
    """
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT DISTINCT environment 
            FROM configs 
            ORDER BY environment
        """)
        environments = [row[0] for row in cursor.fetchall()]
        
        conn.close()
        logger.info(f"Retrieved {len(environments)} environments")
        return {"environments": environments}
    except Exception as e:
        logger.error(f"Error retrieving environments: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve environments")


@app.get("/configs/{service}/{environment}", response_model=dict)
@limiter.limit(f"{RATE_LIMIT_PER_MINUTE}/minute")
async def get_current_config_endpoint(service: str, environment: str, request: Request):
    """
    Get current configuration for a service/environment combination.
    
    Args:
        service: Service name
        environment: Environment name
        
    Returns:
        dict: Dictionary containing list of current configurations
        
    Raises:
        HTTPException: 404 if no configuration found
    """
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        configs = get_current_config(cursor, service.lower(), environment.lower())
        conn.close()
        
        if not configs:
            logger.warning(f"No config found for {service}/{environment}")
            raise HTTPException(
                status_code=404,
                detail=f"No configuration found for {service}/{environment}"
            )
        
        logger.info(f"Retrieved {len(configs)} configs for {service}/{environment}")
        return {"configs": configs}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving config for {service}/{environment}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve configuration")


@app.get("/configs/{service}/{environment}/history", response_model=dict)
@limiter.limit(f"{RATE_LIMIT_PER_MINUTE}/minute")
async def get_config_history(service: str, environment: str, request: Request):
    """
    Get complete change history for a service/environment.
    
    Args:
        service: Service name
        environment: Environment name
        
    Returns:
        dict: Dictionary containing list of all historical configurations
        
    Raises:
        HTTPException: 404 if no history found
    """
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT * FROM configs
            WHERE service_name = ? AND environment = ?
            ORDER BY created_at DESC, config_key
        """, (service.lower(), environment.lower()))
        
        history = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        if not history:
            logger.warning(f"No history found for {service}/{environment}")
            raise HTTPException(
                status_code=404,
                detail=f"No history found for {service}/{environment}"
            )
        
        logger.info(f"Retrieved {len(history)} history records for {service}/{environment}")
        return {"history": history}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving history for {service}/{environment}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve history")


@app.get("/configs/{service}/{environment}/at/{timestamp}", response_model=dict)
@limiter.limit(f"{RATE_LIMIT_PER_MINUTE}/minute")
async def get_config_at_time(service: str, environment: str, timestamp: str, request: Request):
    """
    Point-in-time query: Get configuration state at a specific timestamp.
    
    Args:
        service: Service name
        environment: Environment name
        timestamp: ISO8601 formatted timestamp (e.g., 2024-01-15T00:00:00)
        
    Returns:
        dict: Dictionary containing timestamp and configurations at that time
        
    Raises:
        HTTPException: 400 for invalid timestamp, 404 if no config found
    """
    try:
        # Validate and parse timestamp
        query_time = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
    except (ValueError, AttributeError) as e:
        logger.warning(f"Invalid timestamp format: {timestamp}")
        raise HTTPException(
            status_code=400,
            detail="Invalid timestamp format. Use ISO8601 format (e.g., 2024-01-15T00:00:00)"
        )
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        configs = get_config_at_timestamp(cursor, service.lower(), environment.lower(), query_time)
        conn.close()
        
        if not configs:
            logger.warning(f"No config found for {service}/{environment} at {timestamp}")
            raise HTTPException(
                status_code=404,
                detail=f"No configuration found for {service}/{environment} at {timestamp}"
            )
        
        logger.info(f"Retrieved {len(configs)} configs for {service}/{environment} at {timestamp}")
        return {
            "timestamp": timestamp,
            "configs": configs
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving config at time {timestamp}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve configuration")


@app.get("/configs/search", response_model=dict)
@limiter.limit(f"{RATE_LIMIT_PER_MINUTE}/minute")
async def search_configs(q: str, request: Request):
    """
    Search configurations by service name, config key, or config value.
    
    Args:
        q: Search query string
        
    Returns:
        dict: Dictionary containing query, count, and search results
        
    Raises:
        HTTPException: 400 if query is empty
    """
    if not q or len(q.strip()) == 0:
        raise HTTPException(status_code=400, detail="Search query cannot be empty")
    
    # Input validation: limit query length
    if len(q) > 255:
        raise HTTPException(status_code=400, detail="Search query too long (max 255 characters)")
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        search_term = f"%{q.strip()}%"
        cursor.execute("""
            SELECT * FROM configs
            WHERE service_name LIKE ? 
            OR config_key LIKE ?
            OR config_value LIKE ?
            ORDER BY created_at DESC
            LIMIT ?
        """, (search_term, search_term, search_term, MAX_SEARCH_RESULTS))
        
        results = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        logger.info(f"Search query '{q}' returned {len(results)} results")
        return {
            "query": q,
            "count": len(results),
            "results": results
        }
    except Exception as e:
        logger.error(f"Error during search for '{q}': {e}")
        raise HTTPException(status_code=500, detail="Search failed")


@app.post("/configs/{service}/{environment}", response_model=dict)
@limiter.limit(f"{RATE_LIMIT_PER_MINUTE}/minute")
async def create_or_update_config(service: str, environment: str, config: ConfigUpdate, request: Request):
    """
    Create or update a configuration value for a service/environment.
    
    Creates a new version of the configuration if the key already exists.
    
    Args:
        service: Service name
        environment: Environment name
        config: Configuration update data (key, value, created_by)
        
    Returns:
        dict: Dictionary containing success message and created configuration
        
    Raises:
        HTTPException: 400 for validation errors, 500 for database errors
    """
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        service_lower = service.lower()
        environment_lower = environment.lower()
        
        # Get current version
        next_version = get_latest_version(
            cursor, service_lower, environment_lower, config.config_key
        ) + 1
        
        # Insert new version
        cursor.execute("""
            INSERT INTO configs (
                service_name, environment, config_key, 
                config_value, version, created_by
            )
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            service_lower, environment_lower, config.config_key,
            config.config_value, next_version, config.created_by
        ))
        
        new_id = cursor.lastrowid
        conn.commit()
        
        # Fetch the newly created record
        cursor.execute("SELECT * FROM configs WHERE id = ?", (new_id,))
        new_config = dict(cursor.fetchone())
        
        conn.close()
        
        logger.info(
            f"Created config v{next_version} for {service}/{environment}/{config.config_key} "
            f"by {config.created_by}"
        )
        
        return {
            "message": "Configuration updated successfully",
            "config": new_config
        }
    except sqlite3.IntegrityError as e:
        logger.error(f"Database integrity error: {e}")
        raise HTTPException(status_code=400, detail="Configuration already exists with this version")
    except Exception as e:
        logger.error(f"Error creating config: {e}")
        raise HTTPException(status_code=500, detail="Failed to create configuration")


@app.post("/configs/{service}/{environment}/diff", response_model=DiffResponse)
@limiter.limit(f"{RATE_LIMIT_PER_MINUTE}/minute")
async def get_config_diff(service: str, environment: str, diff_request: DiffRequest, request: Request):
    """
    Calculate differences between two configuration states.
    
    Compares configuration at timestamp1 with timestamp2 (or current if not provided).
    
    Args:
        service: Service name
        environment: Environment name
        diff_request: Diff request containing timestamps
        
    Returns:
        DiffResponse: Dictionary containing added, removed, and modified configs
        
    Raises:
        HTTPException: 400 for invalid timestamps, 404 if configs not found
    """
    try:
        # Parse timestamps
        timestamp1 = datetime.fromisoformat(diff_request.timestamp1.replace('Z', '+00:00'))
        timestamp2 = None
        if diff_request.timestamp2:
            timestamp2 = datetime.fromisoformat(diff_request.timestamp2.replace('Z', '+00:00'))
    except (ValueError, AttributeError) as e:
        logger.warning(f"Invalid timestamp format in diff request: {e}")
        raise HTTPException(
            status_code=400,
            detail="Invalid timestamp format. Use ISO8601 format (e.g., 2024-01-15T00:00:00)"
        )
    
    try:
        conn = get_db()
        cursor = conn.cursor()
        
        service_lower = service.lower()
        environment_lower = environment.lower()
        
        # Get configs at timestamp1
        configs1 = get_config_at_timestamp(cursor, service_lower, environment_lower, timestamp1)
        if not configs1:
            raise HTTPException(
                status_code=404,
                detail=f"No configuration found for {service}/{environment} at {diff_request.timestamp1}"
            )
        
        # Get configs at timestamp2 (or current)
        if timestamp2:
            configs2 = get_config_at_timestamp(cursor, service_lower, environment_lower, timestamp2)
            if not configs2:
                raise HTTPException(
                    status_code=404,
                    detail=f"No configuration found for {service}/{environment} at {diff_request.timestamp2}"
                )
        else:
            configs2 = get_current_config(cursor, service_lower, environment_lower)
            if not configs2:
                raise HTTPException(
                    status_code=404,
                    detail=f"No current configuration found for {service}/{environment}"
                )
        
        # Convert to dicts for easier comparison
        configs1_dict = {c['config_key']: c['config_value'] for c in configs1}
        configs2_dict = {c['config_key']: c['config_value'] for c in configs2}
        
        # Calculate differences
        added = {k: v for k, v in configs2_dict.items() if k not in configs1_dict}
        removed = {k: v for k, v in configs1_dict.items() if k not in configs2_dict}
        modified = {
            k: {'old': configs1_dict[k], 'new': v}
            for k, v in configs2_dict.items()
            if k in configs1_dict and configs1_dict[k] != v
        }
        
        conn.close()
        
        logger.info(
            f"Calculated diff for {service}/{environment}: "
            f"+{len(added)} -{len(removed)} ~{len(modified)}"
        )
        
        return DiffResponse(
            service=service,
            environment=environment,
            timestamp1=diff_request.timestamp1,
            timestamp2=diff_request.timestamp2,
            added=added,
            removed=removed,
            modified=modified
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error calculating diff: {e}")
        raise HTTPException(status_code=500, detail="Failed to calculate configuration difference")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=API_HOST, port=API_PORT)
