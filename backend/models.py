"""Pydantic models for request/response validation."""
from pydantic import BaseModel, Field, field_validator
from typing import Optional


class ConfigUpdate(BaseModel):
    """Model for creating or updating a configuration value."""
    config_key: str = Field(..., min_length=1, max_length=255, description="Configuration key")
    config_value: str = Field(..., min_length=1, description="Configuration value")
    created_by: str = Field(default="system", min_length=1, max_length=100, description="User who created this config")

    @field_validator('config_key')
    @classmethod
    def validate_config_key(cls, v: str) -> str:
        """Validate config key format."""
        if not v.strip():
            raise ValueError("Config key cannot be empty or whitespace")
        # Basic validation: no control characters
        if any(ord(c) < 32 and c not in '\t\n' for c in v):
            raise ValueError("Config key contains invalid characters")
        return v.strip()

    @field_validator('config_value')
    @classmethod
    def validate_config_value(cls, v: str) -> str:
        """Validate config value."""
        if not v.strip():
            raise ValueError("Config value cannot be empty or whitespace")
        return v.strip()


class ConfigResponse(BaseModel):
    """Model for configuration response."""
    id: int
    service_name: str
    environment: str
    config_key: str
    config_value: str
    version: int
    created_at: str
    created_by: str


class DiffRequest(BaseModel):
    """Model for config diff comparison request."""
    service: str = Field(..., min_length=1, description="Service name")
    environment: str = Field(..., min_length=1, description="Environment name")
    timestamp1: str = Field(..., description="First timestamp (ISO8601 format)")
    timestamp2: Optional[str] = Field(None, description="Second timestamp (ISO8601 format). If not provided, compares with current config")

    @field_validator('service', 'environment')
    @classmethod
    def validate_names(cls, v: str) -> str:
        """Validate service and environment names."""
        if not v.strip():
            raise ValueError("Value cannot be empty")
        # Allow alphanumeric, hyphens, underscores
        if not all(c.isalnum() or c in '-_' for c in v):
            raise ValueError("Contains invalid characters. Use alphanumeric, hyphens, or underscores")
        return v.strip().lower()


class DiffResponse(BaseModel):
    """Model for config diff response."""
    service: str
    environment: str
    timestamp1: str
    timestamp2: Optional[str]
    added: dict[str, str] = Field(default_factory=dict, description="Configs added")
    removed: dict[str, str] = Field(default_factory=dict, description="Configs removed")
    modified: dict[str, dict[str, str]] = Field(default_factory=dict, description="Configs modified (old -> new)")
