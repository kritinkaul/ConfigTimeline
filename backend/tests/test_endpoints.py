"""Unit tests for API endpoints."""
import pytest
import os
import tempfile
import shutil
from datetime import datetime, timedelta
from fastapi.testclient import TestClient

# Set test database path before importing app
test_db_dir = tempfile.mkdtemp()
test_db_path = os.path.join(test_db_dir, "test_configs.db")
os.environ["DB_PATH"] = test_db_path
os.environ["RATE_LIMIT_ENABLED"] = "false"  # Disable rate limiting in tests

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import app
from database import init_db, get_db


@pytest.fixture(scope="module")
def client():
    """Create test client with clean database."""
    # Initialize test database
    init_db()
    
    # Create test client
    with TestClient(app) as test_client:
        yield test_client
    
    # Cleanup
    shutil.rmtree(test_db_dir, ignore_errors=True)


@pytest.fixture
def cleanup_db():
    """Clean up database after each test if needed."""
    yield
    # Database cleanup handled by fixture scope


class TestHealthCheck:
    """Tests for health check endpoint."""
    
    def test_root_endpoint(self, client):
        """Test root endpoint returns correct status."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert "message" in data


class TestServices:
    """Tests for services endpoint."""
    
    def test_get_services(self, client):
        """Test retrieving list of services."""
        response = client.get("/services")
        assert response.status_code == 200
        data = response.json()
        assert "services" in data
        assert isinstance(data["services"], list)
        assert "user-service" in data["services"]
        assert "payment-service" in data["services"]


class TestEnvironments:
    """Tests for environments endpoint."""
    
    def test_get_environments(self, client):
        """Test retrieving list of environments."""
        response = client.get("/environments")
        assert response.status_code == 200
        data = response.json()
        assert "environments" in data
        assert isinstance(data["environments"], list)
        assert len(data["environments"]) > 0


class TestConfigEndpoints:
    """Tests for configuration endpoints."""
    
    def test_get_current_config_success(self, client):
        """Test retrieving current config for valid service/environment."""
        response = client.get("/configs/user-service/production")
        assert response.status_code == 200
        data = response.json()
        assert "configs" in data
        assert isinstance(data["configs"], list)
        assert len(data["configs"]) > 0
        
        # Verify config structure
        config = data["configs"][0]
        assert "service_name" in config
        assert "environment" in config
        assert "config_key" in config
        assert "config_value" in config
        assert "version" in config
    
    def test_get_current_config_not_found(self, client):
        """Test retrieving config for non-existent service."""
        response = client.get("/configs/nonexistent-service/production")
        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()
    
    def test_get_config_history(self, client):
        """Test retrieving configuration history."""
        response = client.get("/configs/user-service/production/history")
        assert response.status_code == 200
        data = response.json()
        assert "history" in data
        assert isinstance(data["history"], list)
        assert len(data["history"]) > 0
    
    def test_get_config_history_not_found(self, client):
        """Test retrieving history for non-existent service."""
        response = client.get("/configs/nonexistent-service/production/history")
        assert response.status_code == 404


class TestPointInTimeQuery:
    """Tests for point-in-time query endpoint."""
    
    def test_get_config_at_time_success(self, client):
        """Test retrieving config at specific timestamp."""
        # Use a timestamp from the past (sample data spans 6 months)
        past_date = (datetime.now() - timedelta(days=90)).isoformat()
        response = client.get(f"/configs/user-service/production/at/{past_date}")
        
        assert response.status_code == 200
        data = response.json()
        assert "timestamp" in data
        assert "configs" in data
        assert isinstance(data["configs"], list)
    
    def test_get_config_at_time_invalid_format(self, client):
        """Test point-in-time query with invalid timestamp format."""
        response = client.get("/configs/user-service/production/at/invalid-timestamp")
        assert response.status_code == 400
        assert "invalid" in response.json()["detail"].lower()
    
    def test_get_config_at_time_not_found(self, client):
        """Test point-in-time query for non-existent config."""
        future_date = (datetime.now() + timedelta(days=365)).isoformat()
        response = client.get(f"/configs/nonexistent-service/production/at/{future_date}")
        assert response.status_code == 404


class TestSearch:
    """Tests for search endpoint."""
    
    def test_search_success(self, client):
        """Test searching configurations."""
        response = client.get("/configs/search?q=pool_size")
        assert response.status_code == 200
        data = response.json()
        assert "query" in data
        assert "count" in data
        assert "results" in data
        assert isinstance(data["results"], list)
        assert data["query"] == "pool_size"
    
    def test_search_empty_query(self, client):
        """Test search with empty query."""
        response = client.get("/configs/search?q=")
        assert response.status_code == 400
        assert "empty" in response.json()["detail"].lower()
    
    def test_search_no_query_param(self, client):
        """Test search without query parameter."""
        response = client.get("/configs/search")
        # FastAPI will handle missing required query param
        assert response.status_code in [400, 422]
    
    def test_search_by_service_name(self, client):
        """Test searching by service name."""
        response = client.get("/configs/search?q=user-service")
        assert response.status_code == 200
        data = response.json()
        assert data["count"] > 0
        # All results should contain user-service
        for result in data["results"]:
            assert "user-service" in result.get("service_name", "")


class TestCreateConfig:
    """Tests for creating/updating configuration."""
    
    def test_create_config_success(self, client):
        """Test creating a new configuration."""
        config_data = {
            "config_key": "test.new_key",
            "config_value": "test_value_123",
            "created_by": "test_user"
        }
        response = client.post(
            "/configs/user-service/production",
            json=config_data
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "message" in data
        assert "config" in data
        assert data["config"]["config_key"] == config_data["config_key"]
        assert data["config"]["config_value"] == config_data["config_value"]
        assert data["config"]["created_by"] == config_data["created_by"]
    
    def test_create_config_invalid_data(self, client):
        """Test creating config with invalid data."""
        invalid_data = {
            "config_key": "",  # Empty key should fail validation
            "config_value": "value",
            "created_by": "user"
        }
        response = client.post(
            "/configs/user-service/production",
            json=invalid_data
        )
        assert response.status_code == 422  # Validation error
    
    def test_create_config_updates_version(self, client):
        """Test that creating config with existing key increments version."""
        config_data = {
            "config_key": "test.versioned_key",
            "config_value": "version_1",
            "created_by": "test_user"
        }
        
        # Create first version
        response1 = client.post(
            "/configs/user-service/staging",
            json=config_data
        )
        assert response1.status_code == 200
        version1 = response1.json()["config"]["version"]
        
        # Create second version
        config_data["config_value"] = "version_2"
        response2 = client.post(
            "/configs/user-service/staging",
            json=config_data
        )
        assert response2.status_code == 200
        version2 = response2.json()["config"]["version"]
        
        assert version2 == version1 + 1


class TestConfigDiff:
    """Tests for config diff endpoint."""
    
    def test_config_diff_success(self, client):
        """Test calculating diff between two timestamps."""
        # Get a timestamp from the past
        timestamp1 = (datetime.now() - timedelta(days=120)).isoformat()
        timestamp2 = (datetime.now() - timedelta(days=60)).isoformat()
        
        diff_request = {
            "service": "user-service",
            "environment": "production",
            "timestamp1": timestamp1,
            "timestamp2": timestamp2
        }
        
        response = client.post(
            "/configs/user-service/production/diff",
            json=diff_request
        )
        
        assert response.status_code == 200
        data = response.json()
        assert "added" in data
        assert "removed" in data
        assert "modified" in data
        assert isinstance(data["added"], dict)
        assert isinstance(data["removed"], dict)
        assert isinstance(data["modified"], dict)
    
    def test_config_diff_current(self, client):
        """Test diff against current config (no timestamp2)."""
        timestamp1 = (datetime.now() - timedelta(days=90)).isoformat()
        
        diff_request = {
            "service": "user-service",
            "environment": "production",
            "timestamp1": timestamp1,
            "timestamp2": None
        }
        
        response = client.post(
            "/configs/user-service/production/diff",
            json=diff_request
        )
        
        assert response.status_code == 200
        data = response.json()
        assert data["timestamp2"] is None
    
    def test_config_diff_invalid_timestamp(self, client):
        """Test diff with invalid timestamp format."""
        diff_request = {
            "service": "user-service",
            "environment": "production",
            "timestamp1": "invalid-timestamp",
            "timestamp2": None
        }
        
        response = client.post(
            "/configs/user-service/production/diff",
            json=diff_request
        )
        
        assert response.status_code == 400
        assert "invalid" in response.json()["detail"].lower()
    
    def test_config_diff_not_found(self, client):
        """Test diff for non-existent service."""
        timestamp1 = (datetime.now() - timedelta(days=90)).isoformat()
        
        diff_request = {
            "service": "nonexistent-service",
            "environment": "production",
            "timestamp1": timestamp1,
            "timestamp2": None
        }
        
        response = client.post(
            "/configs/nonexistent-service/production/diff",
            json=diff_request
        )
        
        assert response.status_code == 404
