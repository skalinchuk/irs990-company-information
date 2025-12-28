# IRS Form 990 Non-Profit Company Analysis

A full-stack application for analyzing public IRS Form 990 filings from non-profit organizations. This platform provides valuable insights into non-profit financial data, personnel information, and organizational trends.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![React](https://img.shields.io/badge/react-18.2-blue.svg)
![TypeScript](https://img.shields.io/badge/typescript-5.3-blue.svg)

## 🚀 Features

### Frontend
- **Table View Page**: Browse all non-profit companies with:
  - Company name, website, and mission description
  - Financial metrics (revenue, expenses, assets) with year-over-year deltas
  - Employee count with trend indicators
  - Live search (near-zero loading time with debouncing)
  - Sortable columns (ascending/descending)
  - Pagination with loading overlay

- **Company Detail Page**:
  - Comprehensive financial cards with delta information
  - Key personnel listing with compensation
  - Expense breakdown by category (table and bar chart)
  - Financial status indicator (Profitable vs. Scaling)
  - Staffing signal badge (Growing/Stable/Shrinking)

- **Data Admin Dashboard** (API key protected):
  - Dataset job queue management
  - Real-time job progress tracking
  - Debug logs viewer
  - File error tracking
  - Add new dataset URLs for processing

### Backend
- **REST API** with endpoints:
  - `GET /api/companies` - Paginated list with search and sorting
  - `GET /api/companies/:id` - Full company details
  - `GET /api/admin/jobs` - List all dataset jobs
  - `GET /api/admin/jobs/:id` - Job details with logs
  - `POST /api/admin/jobs` - Queue new dataset for processing
  - `GET /api/admin/stats` - Processing statistics

- **Features**:
  - Async database operations with SQLAlchemy
  - Background processing with Celery + Redis
  - XML parsing for IRS Form 990 filings
  - Year-over-year delta calculations
  - Debug logging stored in database
  - Comprehensive error handling

## 📋 Prerequisites

- **Docker & Docker Compose** (recommended)
- **Node.js 20+** (for frontend development)
- **Python 3.11+** (for backend development)
- **PostgreSQL 16+** (or use Docker)
- **Redis** (for Celery task queue)

## 🛠️ Quick Start with Docker

The easiest way to run the entire application:

```bash
# Clone the repository
git clone https://github.com/yourusername/irs990-company-information.git
cd irs990-company-information

# Start all services (builds images automatically)
docker compose -f docker-compose.dev.yml up -d --build

# The application will be available at:
# - Frontend: http://localhost
# - API Docs: http://localhost/api/docs
# - Admin Dashboard: http://localhost/admin
```

Or use the Makefile:

```bash
make dev-docker    # Start development environment
make dev-logs      # View logs
make dev-down      # Stop all services
```

## 🔧 Local Development Setup

### Initial Setup

```bash
# Set up everything (virtual env, dependencies, pre-commit hooks)
make setup
```

### Using Docker Compose (Recommended)

```bash
# Start all services
make dev-docker

# View logs
make dev-logs

# Stop services
make dev-down
```

### Local Development (without Docker)

Requires local PostgreSQL and Redis:

```bash
# Start both backend and frontend
make dev

# Or start them separately:
make dev-backend   # Backend on http://localhost:8000
make dev-frontend  # Frontend on http://localhost:5173
```

### Environment Variables (for local development)

Create `backend/.env`:

```bash
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/irs990
DATABASE_URL_SYNC=postgresql://postgres:postgres@localhost:5432/irs990
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/1
API_KEY=dev-api-key-change-in-production
DEBUG=true
```

## 📊 Importing Data

### Using the Admin Dashboard

1. Navigate to http://localhost/admin
2. Enter your API key (default: `dev-api-key-change-in-production`)
3. Click "Add New Job"
4. Enter an IRS ZIP URL (e.g., `https://apps.irs.gov/pub/epostcard/990/xml/2025/2025_TEOS_XML_01A.zip`)
5. Monitor progress in real-time

### Using the API

```bash
curl -X POST http://localhost/api/admin/jobs \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev-api-key-change-in-production" \
  -d '{
    "irsZipUrl": "https://apps.irs.gov/pub/epostcard/990/xml/2025/2025_TEOS_XML_01A.zip"
  }'
```

**Note**: Download URLs can be found at the [IRS Form 990 Series Downloads](https://www.irs.gov/charities-non-profits/form-990-series-downloads) page.

## 🔐 API Authentication

Protected endpoints require API key authentication:

- **Header**: `X-API-Key`
- **Default value** (development): `dev-api-key-change-in-production`

⚠️ **Important**: Change the API key in production by setting the `API_KEY` environment variable.

## 📁 Project Structure

```
irs990-company-information/
├── backend/                    # FastAPI backend
│   ├── alembic/               # Database migrations
│   │   ├── versions/          # Migration files
│   │   └── env.py             # Alembic environment
│   ├── app/
│   │   ├── api/               # API routes
│   │   │   └── routes/        # Route handlers
│   │   ├── core/              # Core configuration
│   │   │   ├── celery_app.py  # Celery configuration
│   │   │   └── config.py      # Settings
│   │   ├── models/            # SQLAlchemy models
│   │   ├── schemas/           # Pydantic schemas
│   │   ├── services/          # Business logic
│   │   ├── tasks/             # Celery tasks
│   │   └── main.py            # Application entry
│   ├── scripts/               # Utility scripts
│   │   └── entrypoint.sh      # Docker entrypoint
│   ├── alembic.ini            # Alembic configuration
│   ├── requirements.txt
│   └── pyproject.toml
├── frontend/                   # React frontend
│   ├── src/
│   │   ├── api/               # API clients
│   │   ├── components/        # React components
│   │   ├── context/           # React contexts
│   │   ├── hooks/             # Custom hooks
│   │   ├── pages/             # Page components
│   │   ├── types/             # TypeScript types
│   │   └── utils/             # Utility functions
│   ├── package.json
│   └── vite.config.ts
├── infra/                      # Infrastructure configs
│   ├── docker/                # Docker configurations
│   │   ├── backend.Dockerfile
│   │   ├── backend.dev.Dockerfile
│   │   ├── frontend.Dockerfile
│   │   └── frontend.dev.Dockerfile
│   └── nginx/                 # Nginx configurations
│       ├── nginx.conf
│       ├── default.conf
│       └── dev.conf
├── docker-compose.yml          # Production compose
├── docker-compose.dev.yml      # Development compose
├── Makefile                    # Development commands
├── .pre-commit-config.yaml     # Pre-commit hooks
├── README.md
└── SOLUTION.md
```

## 🗃️ Database Migrations

This project uses **Alembic** for database migrations. Migrations run automatically on container startup via the entrypoint script.

### Running Migrations Manually

```bash
# In Docker (recommended)
make migrate              # Upgrade to latest
make migrate-down         # Downgrade one revision
make migrate-history      # Show migration history
make migrate-create name="add_new_field"  # Create new migration

# Locally (requires DATABASE_URL_SYNC env var)
make migrate-local
make migrate-local-create name="add_new_field"
```

### Migration Files

Migration files are located in `backend/alembic/versions/`. Each migration contains:
- `upgrade()` - Changes to apply
- `downgrade()` - Changes to revert

### For Existing Databases

If you're upgrading from a version without migrations, stamp the database:

```bash
docker compose exec backend alembic stamp head
```

## 🧪 Testing

```bash
# Run all tests
make test

# Backend tests only
make test-backend

# Frontend tests only
make test-frontend
```

## 🛡️ Code Quality

```bash
# Run all linters
make lint

# Format all code
make format

# Run type checkers
make type-check
```

### Pre-commit Hooks

Pre-commit hooks run automatically on `git commit`. To set up:

```bash
make setup-precommit
```

To run manually:

```bash
pre-commit run --all-files
```

## 📖 API Documentation

When the backend is running, API documentation is available at:

- **Swagger UI**: http://localhost/api/docs
- **ReDoc**: http://localhost/api/redoc

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL async connection string | `postgresql+asyncpg://postgres:postgres@localhost:5432/irs990` |
| `DATABASE_URL_SYNC` | PostgreSQL sync connection string | `postgresql://postgres:postgres@localhost:5432/irs990` |
| `REDIS_URL` | Redis connection string | `redis://localhost:6379/0` |
| `CELERY_BROKER_URL` | Celery broker URL | `redis://localhost:6379/0` |
| `CELERY_RESULT_BACKEND` | Celery result backend URL | `redis://localhost:6379/1` |
| `API_KEY` | API key for protected endpoints | `dev-api-key-change-in-production` |
| `DEBUG` | Enable debug mode | `false` |
| `ENVIRONMENT` | Runtime environment | `development` |
| `LOG_LEVEL` | Logging level | `INFO` |
| `CORS_ORIGINS` | Allowed CORS origins | `["http://localhost"]` |

## 🚀 Production Deployment

1. **Configure environment variables** in a `.env` file or your deployment platform
2. **Set a secure API key**: Generate a strong random key for `API_KEY`
3. **Use the Docker Compose file**:

```bash
docker compose up -d --build
```

4. **Configure reverse proxy** (if needed) with SSL termination

## 🔧 Troubleshooting

### Docker Build DNS Issues

If you see errors like `DNS: transient error` during `docker compose build`, the Docker BuildKit might have DNS issues. The `docker-compose.dev.yml` already includes `network: host` for builds to work around this.

### Port 80 Already in Use

If port 80 is in use by another service (e.g., Apache):

```bash
sudo systemctl stop apache2  # or nginx, etc.
```

### Database Connection Issues

If the backend can't connect to the database, ensure the database is healthy:

```bash
docker compose -f docker-compose.dev.yml ps
docker compose -f docker-compose.dev.yml logs db
```

## 📝 License

This project is licensed under the MIT License.

## 🙏 Acknowledgments

- Data sourced from [IRS Form 990 Series Downloads](https://www.irs.gov/charities-non-profits/form-990-series-downloads)
- Built with FastAPI, React, Celery, and PostgreSQL
