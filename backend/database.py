"""Database operations and initialization logic."""
import sqlite3
import logging
from datetime import datetime, timedelta
import random
from typing import List, Dict, Optional
from config import DB_PATH, DB_DIR
import os

logger = logging.getLogger(__name__)


def get_db() -> sqlite3.Connection:
    """
    Get a database connection with row factory enabled.
    
    Returns:
        sqlite3.Connection: Database connection with row factory
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """
    Initialize database schema, indexes, and seed sample data if needed.
    
    Creates the configs table with proper indexes and populates it with
    sample data if the table is empty.
    """
    os.makedirs(DB_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    try:
        # Create table with schema
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS configs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                service_name TEXT NOT NULL,
                environment TEXT NOT NULL,
                config_key TEXT NOT NULL,
                config_value TEXT NOT NULL,
                version INTEGER NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                created_by TEXT DEFAULT 'system',
                UNIQUE(service_name, environment, config_key, version)
            )
        """)
        
        # Create indexes for performance
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_service_env 
            ON configs(service_name, environment)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_created_at 
            ON configs(created_at)
        """)
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_config_key 
            ON configs(config_key)
        """)
        
        conn.commit()
        
        # Check if we already have data
        cursor.execute("SELECT COUNT(*) FROM configs")
        count = cursor.fetchone()[0]
        
        if count == 0:
            logger.info("Database is empty, seeding sample data...")
            seed_sample_data(cursor)
            conn.commit()
            logger.info("Sample data seeded successfully")
        else:
            logger.info(f"Database already contains {count} records")
            
    except sqlite3.Error as e:
        logger.error(f"Database initialization error: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()


def seed_sample_data(cursor: sqlite3.Cursor):
    """
    Generate and insert sample configuration data for demonstration.
    
    Creates realistic sample data spanning 6 months with multiple services,
    environments, and configuration changes over time.
    
    Args:
        cursor: Database cursor for executing queries
    """
    base_date = datetime.now() - timedelta(days=180)  # 6 months ago
    
    # Define services and their configuration evolution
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
    
    # Generate versioned configs for each service/environment combination
    for service_name, configs in services.items():
        for env in environments:
            for config_key, versions in configs.items():
                version = 1
                for idx, (value, user) in enumerate(versions):
                    # Spread changes over 6 months with some randomness
                    days_offset = (idx * 60) + random.randint(0, 30)  # Every ~2 months
                    created_at = base_date + timedelta(days=days_offset)
                    
                    cursor.execute("""
                        INSERT INTO configs (
                            service_name, environment, config_key, 
                            config_value, version, created_at, created_by
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        service_name, env, config_key, value, 
                        version, created_at.isoformat(), user
                    ))
                    
                    version += 1


def get_latest_version(cursor: sqlite3.Cursor, service: str, environment: str, config_key: str) -> int:
    """
    Get the latest version number for a specific config key.
    
    Args:
        cursor: Database cursor
        service: Service name
        environment: Environment name
        config_key: Configuration key
        
    Returns:
        int: Latest version number, or 0 if no versions exist
    """
    cursor.execute("""
        SELECT MAX(version) as max_version
        FROM configs
        WHERE service_name = ? AND environment = ? AND config_key = ?
    """, (service, environment, config_key))
    
    result = cursor.fetchone()
    return (result[0] or 0)


def get_config_at_timestamp(
    cursor: sqlite3.Cursor, 
    service: str, 
    environment: str, 
    timestamp: datetime
) -> List[Dict]:
    """
    Get configuration state at a specific point in time.
    
    Returns the latest version of each config key that was created 
    before or at the specified timestamp.
    
    Args:
        cursor: Database cursor
        service: Service name
        environment: Environment name
        timestamp: Point in time to query
        
    Returns:
        List[Dict]: List of configuration records as dictionaries
    """
    timestamp_str = timestamp.isoformat()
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
    """, (service, environment, timestamp_str, service, environment))
    
    return [dict(row) for row in cursor.fetchall()]


def get_current_config(cursor: sqlite3.Cursor, service: str, environment: str) -> List[Dict]:
    """
    Get the current (latest) configuration for a service/environment.
    
    Args:
        cursor: Database cursor
        service: Service name
        environment: Environment name
        
    Returns:
        List[Dict]: List of current configuration records
    """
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
    
    return [dict(row) for row in cursor.fetchall()]
