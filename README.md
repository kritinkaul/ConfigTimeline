# Config Manager

A configuration management system that tracks service configurations across environments with version history and point-in-time queries.

## Features

- Version control for all config changes
- Point-in-time queries (see what configs looked like at any past date)
- Multi-environment support (dev/staging/prod)
- Search functionality
- Change history tracking
- Dark mode UI

## Tech Stack

- Backend: FastAPI (Python)
- Frontend: React + TypeScript + Tailwind
- Database: SQLite
- Docker & Docker Compose

## Quick Start

**Prerequisites:** Docker and Docker Compose

```bash
# Start everything
docker-compose up --build

# Open http://localhost:3000
# API docs at http://localhost:8000/docs
```

Stop:
```bash
docker-compose down
```

## Usage

The UI has three services with sample data: `user-service`, `payment-service`, and `data-pipeline`.

- **Current Config:** View latest configuration values
- **History:** See all changes over time
- **Point-in-Time:** Query config state at any past date (sample data spans 6 months)
- **Search:** Find configs by service, key, or value

## Sample Data

Includes 6 months of sample data with version changes:
- `user-service`: db.pool_size (50→75→100), cache.ttl, db.host, api.timeout
- `payment-service`: api.timeout (5000→7500→10000), retry settings
- `data-pipeline`: batch.size (100→500→1000), processing settings

## API

Check http://localhost:8000/docs for interactive API documentation (FastAPI auto-generates this).

Main endpoints:
- `GET /configs/{service}/{environment}` - Current config
- `GET /configs/{service}/{environment}/history` - Version history
- `GET /configs/{service}/{environment}/at/{timestamp}` - Point-in-time query
- `GET /configs/search?q={query}` - Search
- `POST /configs/{service}/{environment}` - Update config

## Structure

```
backend/
  - main.py (FastAPI app)
  - requirements.txt
  - Dockerfile
frontend/
  - src/App.tsx (React app)
  - package.json
  - Dockerfile
docker-compose.yml
```

## How It Works

The database stores every config change as a new version with timestamp. Point-in-time queries use SQL to find the latest version of each config key before the specified date.

```sql
-- Each change creates a new version
INSERT INTO configs (service_name, environment, config_key, config_value, version, created_at)
VALUES ('user-service', 'production', 'db.pool_size', '100', 3, NOW());
```

## Future Ideas

- Add PostgreSQL support for production use
- Config validation and schemas
- Diff view between versions
- Authentication and role-based access
- Export/import configurations
- Webhooks for config changes

## Notes

Built as an MVP to demonstrate version control for service configurations. Currently uses SQLite for simplicity but the schema works with any SQL database.
