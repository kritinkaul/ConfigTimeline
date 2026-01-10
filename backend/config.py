"""Configuration settings for the Config Manager API."""
import os
from pathlib import Path

# Database configuration
DB_PATH = os.getenv("DB_PATH", "/app/data/configs.db")
DB_DIR = os.path.dirname(DB_PATH)

# API configuration
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))

# CORS configuration
CORS_ORIGINS = os.getenv(
    "CORS_ORIGINS", 
    "*"
).split(",") if os.getenv("CORS_ORIGINS") != "*" else ["*"]

# Rate limiting configuration
RATE_LIMIT_ENABLED = os.getenv("RATE_LIMIT_ENABLED", "true").lower() == "true"
RATE_LIMIT_PER_MINUTE = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))

# Logging configuration
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FORMAT = os.getenv(
    "LOG_FORMAT",
    "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

# Search configuration
MAX_SEARCH_RESULTS = int(os.getenv("MAX_SEARCH_RESULTS", "100"))

# Ensure database directory exists
Path(DB_DIR).mkdir(parents=True, exist_ok=True)
