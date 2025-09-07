# 🧬 GeneStack - Gene-Disease Analysis Service

AI-powered web application for analyzing correlations between genes and diseases using public life sciences data and Large Language Models.

## Features

- **Multi-LLM Support**: Choose between OpenAI and Anthropic models with LangChain integration
- **Scientific Data Integration**: Retrieves data from OpenTargets API
- **Secure API Key Handling**: Uses Pydantic SecretStr for safe API key management
- **Real-time Analysis**: Background processing with real-time status updates
- **Analysis History**: Track all previous analyses per user session
- **Modern UI**: Clean, responsive web interface
- **Dockerized**: Full containerization with Docker Compose

## Quick Start

### Using Docker (Recommended)

1. **Clone and setup**:
```bash
git clone <repository-url>
cd genestack
```

2. **Configure environment**:
```bash
cp .env.example .env
# Edit .env with your settings (database credentials, etc.)
```

3. **Start the application**:
```bash
docker-compose up
```

4. **Access the application**:
   - Open http://localhost:8000 in your browser
   - API documentation: http://localhost:8000/docs

### Local Development

1. **Prerequisites**:
   - Python 3.12+
   - PostgreSQL
   - [uv](https://docs.astral.sh/uv/) package manager

2. **Setup**:
```bash
# Install dependencies
uv sync

# Setup database
docker-compose up -d database

# Run migrations
uv run alembic upgrade head

# Start development server
uv run python main.py
```

## Usage

### 1. Create Session
- Enter your username
- Select LLM provider (OpenAI or Anthropic)
- Choose model (GPT-4o, Claude-3.5, etc.)
- Provide your API key

### 2. Analyze Gene-Disease Correlation
- Enter gene name (e.g., "TP53")
- Enter disease name (e.g., "lung cancer")
- Click "Analyze Correlation"

### 3. View Results
- Real-time analysis progress
- Correlation score (0.0 - 1.0)
- Detailed AI analysis
- Scientific data from OpenTargets

## API Endpoints

### Analysis
- `POST /analysis/` - Start new analysis
- `GET /analysis/{analysis_id}` - Get analysis results
- `GET /analysis/session/{session_id}` - Get session history
- `GET /analysis/user/{username}` - Get user history
- `GET /analysis/models` - Get available LLM models

## Architecture

### Components
- **FastAPI Backend**: RESTful API with async support
- **PostgreSQL Database**: Analysis and session storage
- **LangChain Integration**: Multi-LLM support
- **OpenTargets API**: Scientific data retrieval
- **Vanilla JS Frontend**: Simple, responsive UI

### Security Features
- API keys hashed with bcrypt
- Pydantic SecretStr for secure handling
- Session-based API key caching
- Input validation and sanitization

## Configuration

### Environment Variables

```bash
# Application
APP_NAME=GeneStack
APP_HOST=0.0.0.0
APP_PORT=8000
APP_RELOAD=true

# Database
POSTGRES_USER=genestack_user
POSTGRES_PASSWORD=genestack_password
POSTGRES_HOST=localhost
POSTGRES_PORT=5432
POSTGRES_DB=genestack_db
```

### Supported Models

**OpenAI**:
- gpt-4o
- gpt-4o-mini
- gpt-4-turbo
- gpt-3.5-turbo

**Anthropic**:
- claude-3-5-sonnet-20241022
- claude-3-haiku-20240307
- claude-3-opus-20240229

## Development

### Code Quality
```bash
# Run linters
uv run poe lint

# Run tests
uv run pytest

# Format code
uv run ruff format .
```

### Database Migrations
```bash
# Create migration
uv run alembic revision --autogenerate -m "description"

# Apply migrations
uv run alembic upgrade head
```

## Project Structure

```
genestack/
├── app/
│   ├── core/           # Core functionality (DB, security)
│   ├── models/         # SQLAlchemy models
│   ├── routers/        # API endpoints
│   ├── schemas/        # Pydantic schemas
│   └── services/       # Business logic
├── alembic/            # Database migrations
├── static/             # Frontend files
├── tests/              # Test suite
├── docker-compose.yaml # Docker configuration
├── Dockerfile          # App container
└── pyproject.toml      # Dependencies
```

## Contributing

1. Fork the repository
2. Create feature branch
3. Make changes with tests
4. Run linting and tests
5. Submit pull request

## License

MIT License - see LICENSE file for details.
