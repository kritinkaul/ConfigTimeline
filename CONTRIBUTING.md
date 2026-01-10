# Contributing to ConfigTimeline

Thank you for your interest in contributing to ConfigTimeline! This document provides guidelines and instructions for contributing.

## Getting Started

1. Fork the repository
2. Clone your fork: `git clone https://github.com/your-username/ConfigTimeline.git`
3. Create a new branch: `git checkout -b feature/your-feature-name`
4. Make your changes
5. Run tests to ensure everything works
6. Commit your changes (see commit message guidelines below)
7. Push to your fork and create a Pull Request

## Development Setup

### Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt

# Set up environment variables
cp .env.example .env
# Edit .env with your settings

# Initialize database
python -c "from database import init_db; init_db()"

# Run tests
pytest tests/ -v

# Run the server
python main.py
```

### Frontend Setup

```bash
cd frontend
npm install

# Set up environment variables
cp .env.example .env
# Edit .env with your settings

# Run development server
npm run dev

# Build for production
npm run build
```

## Code Style Guidelines

### Python (Backend)

- Follow PEP 8 style guidelines
- Use type hints where appropriate
- Write docstrings for all functions and classes
- Keep functions focused and single-purpose
- Use meaningful variable names

### TypeScript/React (Frontend)

- Use TypeScript for type safety
- Follow React best practices
- Use functional components with hooks
- Keep components small and focused
- Use meaningful component and variable names

## Testing

### Backend Tests

- Write unit tests for all new endpoints
- Write tests for database operations
- Test error cases and edge cases
- Run tests before submitting PR: `pytest tests/ -v`

### Frontend Tests

- Test components in isolation
- Test user interactions
- Ensure accessibility standards

## Commit Message Guidelines

We prefer meaningful commit messages that describe what and why:

**Good examples:**
- `feat: Add config diff calculator endpoint`
- `fix: Handle invalid timestamp format in point-in-time queries`
- `refactor: Split main.py into modular components`
- `test: Add unit tests for search endpoint`
- `docs: Update API documentation`

**Bad examples:**
- `fix bug`
- `updates`
- `WIP`

## Pull Request Process

1. Update documentation if needed
2. Ensure all tests pass
3. Update CHANGELOG.md if applicable
4. Request review from maintainers
5. Address any feedback

## Adding New Features

When adding a new feature:

1. Create an issue first to discuss the feature
2. Implement the feature with tests
3. Update documentation
4. Add example usage if applicable
5. Submit PR with clear description

## Bug Reports

When reporting bugs, please include:

- Description of the bug
- Steps to reproduce
- Expected behavior
- Actual behavior
- Environment details (OS, Python/Node versions, etc.)
- Relevant logs or error messages

## Questions?

Feel free to open an issue for any questions or discussions about the project.

Thank you for contributing! 🎉
