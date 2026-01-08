from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from datetime import datetime, timedelta
import sqlite3
import os
from typing import List, Optional
import random

app = FastAPI(title="Config Manager API")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database setup
DB_PATH = "/app/data/configs.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database and load sample data"""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Create table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS configs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            service_name TEXT NOT NULL,
            environment TEXT NOT NULL,
            config_key TEXT NOT NULL,
            config_value TEXT NOT NULL,
            version INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_by TEXT DEFAULT 'system'
        )
    """)
    
    # Create indexes
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_service_env ON configs(service_name, environment)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_created_at ON configs(created_at)")
    
    # Check if we already have data
    cursor.execute("SELECT COUNT(*) FROM configs")
    if cursor.fetchone()[0] == 0:
        # Seed sample data
        seed_sample_data(cursor)
    
    conn.commit()
    conn.close()

def seed_sample_data(cursor):
    """Generate sample data for demo"""
    base_date = datetime.now() - timedelta(days=180)  # 6 months ago
    
    # Define services and their configs
    services = {
        "user-service": {
            "db.pool_size": [("50", "admin"), ("75", "admin"), ("100", "devops")],
            "db.host": [("localhost", "system"), ("db.internal", "devops")],
            "cache.ttl": [("300", "admin"), ("600", "admin"), ("900", "devops")],
            "api.timeout": [("30", "admin"), ("45", "devops")]
        },
        "payment-service": {
            "api.timeout": [("5000", "admin"), ("7500", "devops"), ("10000", "devops")],
            "retry.attempts": [("3", "admin"), ("5", "devops")],
            "retry.backoff": [("1000", "admin"), ("2000", "devops")],
            "max.transaction": [("10000", "admin"), ("25000", "admin")]
        },
        "data-pipeline": {
            "batch.size": [("100", "admin"), ("500", "dataeng"), ("1000", "dataeng")],
            "processing.interval": [("60", "admin"), ("120", "dataeng"), ("300", "dataeng")],
            "worker.threads": [("4", "admin"), ("8", "dataeng")],
            "queue.size": [("1000", "admin"), ("5000", "dataeng")]
        }
    }
    
    environments = ["development", "staging", "production"]
    
    for service_name, configs in services.items():
        for env in environments:
            for config_key, versions in configs.items():
                version = 1
                for idx, (value, user) in enumerate(versions):
                    # Spread changes over 6 months
                    days_offset = (idx * 60) + random.randint(0, 30)  # Every ~2 months
                    created_at = base_date + timedelta(days=days_offset)
                    
                    cursor.execute("""
                        INSERT INTO configs (service_name, environment, config_key, config_value, version, created_at, created_by)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (service_name, env, config_key, value, version, created_at.isoformat(), user))
                    
                    version += 1

# Pydantic models
class ConfigUpdate(BaseModel):
    config_key: str
    config_value: str
    created_by: str = "system"

class ConfigResponse(BaseModel):
    id: int
    service_name: str
    environment: str
    config_key: str
    config_value: str
    version: int
    created_at: str
    created_by: str

@app.on_event("startup")
async def startup_event():
    init_db()

@app.get("/")
async def root():
    return {"status": "ok", "message": "Config Manager API"}

@app.get("/services")
async def get_services():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT DISTINCT service_name FROM configs ORDER BY service_name")
    services = [row[0] for row in cursor.fetchall()]
    
    conn.close()
    return {"services": services}

@app.get("/configs/{service}/{environment}")
async def get_current_config(service: str, environment: str):
    """Get current config for service/environment"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Get the latest version for each config key
    cursor.execute("""
        SELECT c1.*
        FROM configs c1
        INNER JOIN (
            SELECT config_key, MAX(version) as max_version
            FROM configs
            WHERE service_name = ? AND environment = ?
            GROUP BY config_key
        ) c2 ON c1.config_key = c2.config_key AND c1.version = c2.max_version
        WHERE c1.service_name = ? AND c1.environment = ?
        ORDER BY c1.config_key
    """, (service, environment, service, environment))
    
    configs = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    if not configs:
        raise HTTPException(status_code=404, detail="No configuration found for this service/environment")
    
    return {"configs": configs}

@app.get("/configs/{service}/{environment}/history")
async def get_config_history(service: str, environment: str):
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM configs
        WHERE service_name = ? AND environment = ?
        ORDER BY created_at DESC, config_key
    """, (service, environment))
    
    history = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    if not history:
        raise HTTPException(status_code=404, detail="No history found for this service/environment")
    
    return {"history": history}

@app.get("/configs/{service}/{environment}/at/{timestamp}")
async def get_config_at_time(service: str, environment: str, timestamp: str):
    """Point-in-time query"""
    try:
        # Validate timestamp format
        query_time = datetime.fromisoformat(timestamp.replace('Z', '+00:00'))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid timestamp format. Use ISO8601 format (e.g., 2024-01-15T00:00:00)")
    
    conn = get_db()
    cursor = conn.cursor()
    
    # Get the latest version of each config key that was created before or at the query time
    cursor.execute("""
        SELECT c1.*
        FROM configs c1
        INNER JOIN (
            SELECT config_key, MAX(version) as max_version
            FROM configs
            WHERE service_name = ? 
            AND environment = ?
            AND datetime(created_at) <= datetime(?)
            GROUP BY config_key
        ) c2 ON c1.config_key = c2.config_key AND c1.version = c2.max_version
        WHERE c1.service_name = ? AND c1.environment = ?
        ORDER BY c1.config_key
    """, (service, environment, timestamp, service, environment))
    
    configs = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    if not configs:
        raise HTTPException(
            status_code=404, 
            detail=f"No configuration found for this service/environment at {timestamp}"
        )
    
    return {
        "timestamp": timestamp,
        "configs": configs
    }

@app.get("/configs/search")
async def search_configs(q: str):
    if not q or len(q.strip()) == 0:
        raise HTTPException(status_code=400, detail="Search query cannot be empty")
    
    conn = get_db()
    cursor = conn.cursor()
    
    search_term = f"%{q}%"
    cursor.execute("""
        SELECT * FROM configs
        WHERE service_name LIKE ? 
        OR config_key LIKE ?
        OR config_value LIKE ?
        ORDER BY created_at DESC
        LIMIT 100
    """, (search_term, search_term, search_term))
    
    results = [dict(row) for row in cursor.fetchall()]
    conn.close()
    
    return {
        "query": q,
        "count": len(results),
        "results": results
    }

@app.post("/configs/{service}/{environment}")
async def create_or_update_config(service: str, environment: str, config: ConfigUpdate):
    conn = get_db()
    cursor = conn.cursor()
    
    # Get current version for this config key
    cursor.execute("""
        SELECT MAX(version) as max_version
        FROM configs
        WHERE service_name = ? AND environment = ? AND config_key = ?
    """, (service, environment, config.config_key))
    
    result = cursor.fetchone()
    next_version = (result[0] or 0) + 1
    
    # Insert new version
    cursor.execute("""
        INSERT INTO configs (service_name, environment, config_key, config_value, version, created_by)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (service, environment, config.config_key, config.config_value, next_version, config.created_by))
    
    new_id = cursor.lastrowid
    conn.commit()
    
    # Fetch the newly created record
    cursor.execute("SELECT * FROM configs WHERE id = ?", (new_id,))
    new_config = dict(cursor.fetchone())
    
    conn.close()
    
    return {
        "message": "Configuration updated successfully",
        "config": new_config
    }

@app.get("/environments")
async def get_environments():
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("SELECT DISTINCT environment FROM configs ORDER BY environment")
    environments = [row[0] for row in cursor.fetchall()]
    
    conn.close()
    return {"environments": environments}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
