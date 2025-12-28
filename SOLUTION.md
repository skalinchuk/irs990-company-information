# Solution Documentation

This document explains the technical decisions, trade-offs, assumptions, and potential improvements for the IRS Form 990 Non-Profit Company Analysis application.

## Table of Contents
1. [Architecture Overview](#architecture-overview)
2. [Technology Choices](#technology-choices)
3. [Implementation Details](#implementation-details)
4. [Security Considerations](#security-considerations)
5. [Trade-offs & Assumptions](#trade-offs--assumptions)
6. [Future Improvements](#future-improvements)

---

## Architecture Overview

The application follows a **monorepo structure** with clear separation between frontend, backend, and infrastructure:

```
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│                 │     │                 │     │                 │
│     Nginx       │────▶│   FastAPI       │────▶│   PostgreSQL    │
│   (Reverse      │     │   (Backend)     │     │   (Database)    │
│    Proxy)       │     │                 │     │                 │
└─────────────────┘     └─────────────────┘     └─────────────────┘
       │                        │                       ▲
       │                        │                       │
       ▼                        ▼                       │
┌─────────────────┐     ┌─────────────────┐     ┌─────────────────┐
│  React SPA      │     │  Celery Worker  │────▶│     Redis       │
│  (Frontend)     │     │  (Background)   │     │   (Broker)      │
└─────────────────┘     └─────────────────┘     └─────────────────┘
```

### Key Architectural Decisions

1. **Monorepo Structure**: Single repository for frontend, backend, and infrastructure
2. **Background Processing**: Celery + Redis for async dataset processing
3. **Internal Networking**: Only Nginx exposed to host; all other services communicate internally
4. **Infrastructure as Code**: Docker Compose for consistent environments

### Why Monorepo?

1. **Shared Tooling**: Single CI/CD pipeline, shared linting configs
2. **Atomic Changes**: Frontend and backend changes can be versioned together
3. **Simplified Development**: One repository to clone, easier to understand relationships
4. **Consistent Dependencies**: Easier to ensure API contract consistency

---

## Technology Choices

### Backend: Python + FastAPI

**Why FastAPI over Express/Django/Flask?**

| Framework | Pros | Cons | Decision |
|-----------|------|------|----------|
| **FastAPI** | Async native, auto OpenAPI docs, Pydantic validation, excellent performance | Younger ecosystem | ✅ Chosen |
| Express.js | Huge ecosystem, familiar | No built-in validation, no type safety | ❌ |
| Django | Batteries included, mature | Sync by default, heavier | ❌ |
| Flask | Simple, flexible | No async, manual validation | ❌ |

**Key benefits for this project:**
- **Async I/O**: Essential for downloading large ZIP files and processing multiple XMLs
- **Pydantic**: Automatic request/response validation and serialization
- **OpenAPI**: Auto-generated documentation for API testing
- **Type Hints**: Better code quality and IDE support

### Database: PostgreSQL

**Why PostgreSQL over SQLite/MongoDB/In-memory?**

| Database | Pros | Cons | Decision |
|----------|------|------|----------|
| **PostgreSQL** | ACID, JSON support, full-text search, production-ready | Requires setup | ✅ Chosen |
| SQLite | Zero config, file-based | Single writer, limited concurrency | ❌ |
| MongoDB | Flexible schema | Overkill for structured data | ❌ |
| In-memory | Fastest, simplest | Data loss on restart | ❌ |

**Key benefits:**
- **Robustness**: ACID compliance ensures data integrity during imports
- **Scalability**: Can handle millions of records with proper indexing
- **JSON Support**: Used for storing logs and file errors (JSONB columns)
- **Full-text Search**: Can be added for better company name search (future)

### Task Queue: Celery + Redis

**Why Celery for background processing?**

| Solution | Pros | Cons | Decision |
|----------|------|------|----------|
| **Celery** | Mature, reliable, good monitoring | More complex setup | ✅ Chosen |
| ARQ | Async native, lightweight | Smaller community | ❌ |
| RQ | Simple | Less features | ❌ |
| Sync Processing | Simple | Blocks requests | ❌ (initial impl) |

**Key benefits:**
- **Non-blocking**: Dataset imports run in background
- **Progress Tracking**: Real-time updates stored in database
- **Debug Logging**: Processing logs persisted for troubleshooting
- **Error Recovery**: Failed files tracked individually without stopping job
- **Scalability**: Can add more workers as needed

### ORM: SQLAlchemy 2.0

- **Async support**: Native async/await with `asyncpg`
- **Sync support**: Used by Celery workers with `psycopg2`
- **Type hints**: Full typing support with `mapped_column`
- **Mature**: Well-documented, large community

### Database Migrations: Alembic

**Why Alembic?**

| Approach | Pros | Cons | Decision |
|----------|------|------|----------|
| **Alembic** | Version control, reversible, autogenerate | Setup complexity | ✅ Chosen |
| `create_all()` | Simple, automatic | No schema updates, data loss risk | ❌ |
| Raw SQL scripts | Full control | No version tracking, error-prone | ❌ |

**Key benefits:**
- **Version-controlled schema**: Migrations tracked in git
- **Automatic on startup**: Entrypoint runs `alembic upgrade head`
- **Safe deployments**: Rollback capability with `downgrade()`
- **Autogenerate**: Can detect model changes and generate migrations

### Frontend: React + TypeScript + Vite

**Why this stack?**

| Technology | Reasoning |
|------------|-----------|
| **React** | Component-based, huge ecosystem, familiar to most developers |
| **TypeScript** | Type safety, better refactoring, API contract enforcement |
| **Vite** | Fastest dev server, native ESM, excellent HMR |
| **TanStack Query** | Caching, automatic refetching, loading states |
| **Recharts** | Simple API, good customization for charts |
| **Tailwind CSS** | Utility-first, fast development, consistent design |

### Styling: Tailwind CSS

**Why not Material UI, Chakra, or custom CSS?**

- **Speed**: Utility classes mean no context switching to CSS files
- **Consistency**: Design tokens built-in
- **Bundle Size**: Only ships what's used (PurgeCSS)
- **Flexibility**: Easy to customize without fighting framework opinions

### Development Tooling

**Makefile**

A comprehensive Makefile provides convenient commands for all development tasks:

| Category | Commands |
|----------|----------|
| **Setup** | `make setup` - Creates venv, installs all dependencies, sets up pre-commit |
| **Docker** | `make dev-docker`, `make dev-logs`, `make dev-down` |
| **Code Quality** | `make lint`, `make format`, `make type-check` |
| **Testing** | `make test`, `make test-backend`, `make test-frontend` |
| **Migrations** | `make migrate`, `make migrate-create name=...` |

**Pre-commit Hooks**

Pre-commit hooks ensure code quality on every commit:

- **Backend**: Black (formatter), Ruff (linter), MyPy (type checker)
- **Frontend**: ESLint, Prettier, TypeScript type checking
- **General**: Trailing whitespace, end-of-file fixes, YAML/JSON/TOML validation

All tools run from a shared Python virtual environment (`backend/.venv`), avoiding conflicts between system packages and ensuring reproducible development environments.

**Virtual Environment**

The project uses a single virtual environment in `backend/.venv` for:

- Python development dependencies (black, ruff, mypy, pytest)
- Pre-commit framework and hooks
- Local backend development

This approach simplifies setup while maintaining isolation from system Python.

---

## Implementation Details

### 1. XML Parsing Strategy

The IRS Form 990 XML schema is complex with multiple versions. Our parser:

1. **Auto-detects namespace**: Different years have different XML namespaces
2. **Multiple XPath fallbacks**: Each field has multiple possible paths for compatibility
3. **Graceful degradation**: Missing fields don't break parsing
4. **Error isolation**: One bad file doesn't stop the entire import

```python
# Example: Multiple paths for revenue
paths = [
    ".//irs:IRS990/irs:CYTotalRevenueAmt",
    ".//irs:IRS990/irs:TotalRevenueAmt",
    ".//irs:CYTotalRevenueAmt",
]
```

### 2. Delta Calculations

Year-over-year changes are calculated using data from the **same filing**:

- Form 990 includes both current year (CY) and prior year (PY) figures
- This eliminates the need to store historical records separately
- Deltas include both absolute change and percentage change

```python
@classmethod
def calculate(cls, current: Decimal, previous: Decimal | None) -> "DeltaInfo":
    if previous is None or previous == 0:
        return cls(current_value=current, ...)

    absolute = current - previous
    percentage = float((absolute / previous) * 100)
    return cls(current_value=current, absolute_change=absolute, ...)
```

### 3. Live Search Implementation

To achieve "near-zero loading time":

1. **Frontend debouncing**: 300ms delay before API call
2. **Backend indexing**: Database index on company name
3. **Pagination**: Only fetch 20 records at a time
4. **React Query caching**: Cached results for repeated searches
5. **Loading overlay**: Shows loading state without hiding existing data

```typescript
// Debounced search with useEffect
useEffect(() => {
  const timer = setTimeout(() => {
    if (localValue !== value) {
      onChange(localValue);
    }
  }, debounceMs);
  return () => clearTimeout(timer);
}, [localValue, debounceMs]);
```

### 4. Background Processing with Celery

Large ZIP files can contain 40,000+ XML files. Our approach:

1. **Async job queuing**: API returns immediately with job ID
2. **Progress tracking**: Updates stored in database every 100 files
3. **Debug logging**: Key events logged with timestamps
4. **Error accumulation**: Failed files tracked individually
5. **Real-time UI updates**: Frontend polls for progress

```python
# Celery task with progress tracking
@celery_app.task(bind=True)
def process_dataset_task(self, job_id: int):
    # Update progress every batch
    add_job_log(db, job_id, "DEBUG", f"Progress: {i}/{total} files")
    update_job_progress(db, job_id, files_processed=i)

    # Track individual file errors
    if parse_error:
        add_file_error(db, job_id, filename, str(error))
```

### 5. Database Migrations

Alembic handles all schema changes:

1. **Automatic on startup**: Docker entrypoint runs `alembic upgrade head`
2. **Version tracking**: `alembic_version` table tracks current state
3. **Safe for existing data**: Uses `IF NOT EXISTS` patterns for initial migration
4. **Autogenerate support**: Can detect model changes automatically

```bash
# Create a new migration after changing models
alembic revision --autogenerate -m "add_new_column"

# Apply migrations
alembic upgrade head

# Rollback one version
alembic downgrade -1
```

### 6. Admin Dashboard

Protected admin interface for managing dataset imports:

1. **API Key Authentication**: Simple but effective for internal tools
2. **Job Queue View**: Shows all jobs with status and progress
3. **Clickable Rows**: Navigate to job details with single click
4. **Debug Logs**: View processing logs with color-coded levels
5. **File Errors**: Track which files failed and why

---

## Security Considerations

### API Key Authentication

**Current Implementation:**
- Simple API key in `X-API-Key` header
- Key stored in environment variable
- Validated on each protected request
- Used for both backend API and frontend admin access

**Why this approach?**
- Simple to implement and understand
- Sufficient for internal/admin endpoints
- Easy to rotate (change env var, restart)

**Limitations:**
- No granular permissions
- No token expiration
- Single key for all access

**Future Improvements:**

```python
# Potential JWT implementation
@router.post("/dataset")
async def ingest_dataset(
    token: str = Depends(oauth2_scheme),
    db: AsyncSession = Depends(get_db)
):
    payload = jwt.decode(token, settings.secret_key)
    if "dataset:write" not in payload.get("scopes", []):
        raise HTTPException(403, "Insufficient permissions")
```

### Other Security Measures

1. **CORS**: Configurable allowed origins
2. **Input Validation**: Pydantic validates all requests
3. **SQL Injection**: SQLAlchemy uses parameterized queries
4. **Rate Limiting**: Nginx rate limits on API endpoints
5. **Security Headers**: X-Frame-Options, X-XSS-Protection, etc.
6. **Internal Networking**: Only Nginx exposed; database/Redis internal only

---

## Trade-offs & Assumptions

### Assumptions

1. **Single Year Focus**: The application assumes we're primarily interested in the most recent filing year. Historical trend analysis would require schema changes.

2. **Form 990 Only**: Currently only parses Form 990, not 990-EZ or 990-PF variants. These have different schemas.

3. **English Only**: Company names and missions are assumed to be in English. No i18n support.

4. **USD Currency**: All financial values are in US Dollars.

5. **Prior Year Employee Count**: Form 990 doesn't include prior year employee counts directly. However, if we have previously processed the prior year's filing for a company, we use that employee count as the prior year value when processing the current year's filing.

### Trade-offs

| Decision | Trade-off |
|----------|-----------|
| **PostgreSQL instead of SQLite** | More setup, but better for production and concurrent access |
| **Celery for background jobs** | More complex (needs Redis), but non-blocking and scalable |
| **JSONB for logs/errors** | Flexible schema, but less queryable than normalized tables |
| **Full XML parsing** | Slower than selective parsing, but captures all available data |
| **No caching layer** | Simpler architecture, but could add Redis for frequently accessed data |
| **Single database** | No read replicas, but sufficient for the expected load |

---

## Future Improvements

### Short-term (Next Sprint)

1. **WebSocket Progress Updates**
   - Replace polling with real-time WebSocket updates
   - More responsive UI during long imports

2. **Full-text Search**
   - PostgreSQL `tsvector` for better name/mission search
   - Search highlighting in results

3. **Data Validation**
   - More robust EIN validation
   - Duplicate detection and merging

### Medium-term

1. **Historical Data**
   - Store multiple years of filings
   - Trend charts over 5+ years

2. **Advanced Analytics**
   - Sector/category classification
   - Peer comparison tools
   - Anomaly detection

3. **Export Features**
   - CSV/Excel download
   - PDF reports
   - API for bulk data access

4. **Job Management**
   - Cancel running jobs
   - Retry failed jobs
   - Schedule recurring imports

### Long-term

1. **Machine Learning**
   - Predict financial health
   - Identify similar organizations
   - Auto-categorize by mission

2. **Real-time Updates**
   - Subscribe to IRS feed updates
   - Automatic re-import scheduling

3. **Multi-tenant**
   - User accounts
   - Saved searches/watchlists
   - Custom alerts

---

## Performance Considerations

### Current Benchmarks (Estimated)

| Operation | Time | Notes |
|-----------|------|-------|
| Single XML parse | ~5ms | Depends on file size |
| Database insert | ~2ms | With indexes |
| Full ZIP import (41k files) | ~15-20 min | Background processing |
| Company list query | <50ms | With pagination |
| Company detail query | <100ms | With related data |

### Optimization Opportunities

1. **Connection Pooling**: Already configured with SQLAlchemy
2. **Parallel Processing**: Could use multiple Celery workers
3. **Database Indexing**: Added indexes on frequently queried columns
4. **Query Optimization**: Use `selectinload` to avoid N+1 queries
5. **Batch Inserts**: Could use bulk insert for better performance

---

## Conclusion

This implementation provides a solid foundation for analyzing IRS Form 990 data while maintaining:

- **Maintainability**: Clear separation of concerns, typed code
- **Scalability**: Async operations, background processing, proper database design
- **Observability**: Debug logs, file error tracking, job progress
- **Extensibility**: Easy to add new features or data sources
- **Developer Experience**: Auto-generated docs, hot reload, type safety

The architecture supports growth while keeping complexity manageable for the current requirements.
