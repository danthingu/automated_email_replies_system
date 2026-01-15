# Setup Guide - Automated Email Support System

This guide will walk you through setting up the Automated Email Support System step-by-step.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Installation Methods](#installation-methods)
3. [Configuration](#configuration)
4. [Database Setup](#database-setup)
5. [Running the Application](#running-the-application)
6. [Testing](#testing)
7. [Troubleshooting](#troubleshooting)

## Prerequisites

### Required Software

1. **Python 3.10 or higher**
   ```bash
   python --version  # Should be 3.10+
   ```

2. **PostgreSQL 13 or higher**
   - macOS: `brew install postgresql@15`
   - Ubuntu: `sudo apt install postgresql-15`
   - Windows: Download from [postgresql.org](https://www.postgresql.org/download/)

3. **Redis 6 or higher**
   - macOS: `brew install redis`
   - Ubuntu: `sudo apt install redis-server`
   - Windows: Use Docker or WSL

4. **OpenAI API Key**
   - Sign up at [platform.openai.com](https://platform.openai.com)
   - Create an API key in your account settings

### Optional Software

- **Docker & Docker Compose** (for containerized deployment)
- **jq** (for testing with shell scripts): `brew install jq`

## Installation Methods

### Method 1: Local Installation (Recommended for Development)

1. **Navigate to project directory**
   ```bash
   cd automated_email_reply
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   ```

3. **Activate virtual environment**
   - macOS/Linux:
     ```bash
     source venv/bin/activate
     ```
   - Windows:
     ```bash
     venv\Scripts\activate
     ```

4. **Install dependencies**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

5. **Download spaCy language model (optional, for advanced NLP)**
   ```bash
   python -m spacy download en_core_web_sm
   ```

### Method 2: Docker Installation (Recommended for Production)

1. **Build and start containers**
   ```bash
   docker-compose up -d
   ```

2. **Check container status**
   ```bash
   docker-compose ps
   ```

3. **View logs**
   ```bash
   docker-compose logs -f web
   ```

## Configuration

### 1. Create Environment File

Create a `.env` file in the project root:

```bash
# Copy from template
cp .env.example .env  # If you have the template

# Or create manually
touch .env
```

### 2. Configure Environment Variables

Edit `.env` with your settings:

```env
# Database Configuration
DATABASE_URL=postgresql+asyncpg://your_user:your_password@localhost:5432/email_support
DATABASE_URL_SYNC=postgresql://your_user:your_password@localhost:5432/email_support

# Redis Configuration
REDIS_URL=redis://localhost:6379/0

# OpenAI Configuration
OPENAI_API_KEY=sk-your-api-key-here
OPENAI_MODEL=gpt-4-turbo-preview

# Application Settings
APP_NAME=Automated Email Support System
APP_VERSION=1.0.0
DEBUG=True
MAX_EMAILS_PER_DAY=1000

# Email Processing Settings
AUTO_RESPONSE_ENABLED=True
ESCALATION_THRESHOLD=0.7
MIN_CONFIDENCE_SCORE=0.6

# RAG Settings
CHROMA_PERSIST_DIR=./chroma_db
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

# Security (CHANGE IN PRODUCTION!)
SECRET_KEY=$(python -c 'import secrets; print(secrets.token_urlsafe(32))')
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Rate Limiting
RATE_LIMIT_PER_MINUTE=100
```

### 3. Generate Secure Secret Key

```bash
python -c 'import secrets; print(secrets.token_urlsafe(32))'
```

Copy the output and set it as your `SECRET_KEY` in `.env`.

## Database Setup

### PostgreSQL Setup

1. **Start PostgreSQL service**
   - macOS: `brew services start postgresql@15`
   - Ubuntu: `sudo systemctl start postgresql`
   - Windows: Start from Services

2. **Create database**
   ```bash
   # Connect to PostgreSQL
   psql postgres
   
   # Create database and user
   CREATE DATABASE email_support;
   CREATE USER email_user WITH PASSWORD 'your_password';
   GRANT ALL PRIVILEGES ON DATABASE email_support TO email_user;
   
   # Exit
   \q
   ```

3. **Verify connection**
   ```bash
   psql -h localhost -U email_user -d email_support
   ```

### Redis Setup

1. **Start Redis service**
   - macOS: `brew services start redis`
   - Ubuntu: `sudo systemctl start redis-server`
   - Windows: `redis-server`

2. **Verify Redis is running**
   ```bash
   redis-cli ping
   # Should return: PONG
   ```

### Database Tables

Tables are created automatically when you first run the application. The app uses SQLAlchemy's `create_all()` on startup.

To manually create tables:

```python
python -c "
from database import sync_engine
from models import Base
Base.metadata.create_all(sync_engine)
print('Tables created successfully!')
"
```

## Running the Application

### Development Mode

1. **Activate virtual environment** (if not already activated)
   ```bash
   source venv/bin/activate  # macOS/Linux
   ```

2. **Run with Python**
   ```bash
   python main.py
   ```

   Or with uvicorn directly:
   ```bash
   uvicorn main:app --reload --host 0.0.0.0 --port 8000
   ```

3. **Access the application**
   - API: http://localhost:8000
   - Swagger UI: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc

### Production Mode

1. **Use production ASGI server**
   ```bash
   uvicorn main:app --host 0.0.0.0 --port 8000 --workers 4
   ```

2. **Or use Gunicorn with Uvicorn workers**
   ```bash
   gunicorn main:app -w 4 -k uvicorn.workers.UvicornWorker --bind 0.0.0.0:8000
   ```

### Docker Mode

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

## Testing

### Quick Health Check

```bash
curl http://localhost:8000/health
```

### Run Test Script

```bash
# Make executable (if not already)
chmod +x test_api.sh

# Run tests
./test_api.sh
```

### Run Python Demo

```bash
python example_usage.py
```

### Manual Testing

**Ingest an email:**
```bash
curl -X POST http://localhost:8000/api/incoming-emails/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "email_id": "test-001",
    "sender": "customer@example.com",
    "recipient": "support@company.com",
    "subject": "Need help with billing",
    "body": "I have a question about my invoice."
  }'
```

**Get system stats:**
```bash
curl http://localhost:8000/api/analytics/stats
```

## Troubleshooting

### Common Issues

#### 1. Database Connection Error

**Error:** `could not connect to server`

**Solution:**
```bash
# Check PostgreSQL is running
pg_isready

# Check connection details in .env
# Verify username, password, host, port
```

#### 2. Redis Connection Error

**Error:** `Error 111 connecting to localhost:6379`

**Solution:**
```bash
# Check Redis is running
redis-cli ping

# Start Redis
brew services start redis  # macOS
sudo systemctl start redis-server  # Linux
```

#### 3. OpenAI API Error

**Error:** `AuthenticationError` or `RateLimitError`

**Solution:**
- Verify your API key is correct in `.env`
- Check your OpenAI account has available credits
- Check API quota at platform.openai.com

#### 4. Import Errors

**Error:** `ModuleNotFoundError`

**Solution:**
```bash
# Reinstall dependencies
pip install -r requirements.txt --upgrade

# Or for specific module
pip install package-name
```

#### 5. Port Already in Use

**Error:** `Address already in use`

**Solution:**
```bash
# Find process using port 8000
lsof -i :8000

# Kill the process
kill -9 <PID>

# Or use different port
uvicorn main:app --port 8001
```

#### 6. ChromaDB/Vector Store Issues

**Error:** Issues with ChromaDB initialization

**Solution:**
```bash
# Remove existing ChromaDB
rm -rf chroma_db

# Restart application (will recreate)
python main.py
```

### Debug Mode

Enable verbose logging:

```python
# In config.py or .env
DEBUG=True
```

### Check System Requirements

```bash
# Python version
python --version

# Installed packages
pip list

# PostgreSQL version
psql --version

# Redis version
redis-server --version
```

### Getting Help

1. **Check logs**
   ```bash
   # Application logs
   tail -f logs/app.log
   
   # Docker logs
   docker-compose logs -f web
   ```

2. **Enable debug mode**
   Set `DEBUG=True` in `.env`

3. **Test individual components**
   ```python
   # Test database connection
   python -c "from database import sync_engine; print(sync_engine.connect())"
   
   # Test Redis connection
   python -c "import redis; r=redis.from_url('redis://localhost:6379'); print(r.ping())"
   ```

## Next Steps

After successful setup:

1. **Customize the knowledge base** in `rag_system.py`
2. **Adjust classification rules** in `classifier.py`
3. **Configure email categories** in `models.py`
4. **Set up monitoring** and alerts
5. **Deploy to production** environment

## Additional Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [LangChain Documentation](https://python.langchain.com/)
- [OpenAI API Reference](https://platform.openai.com/docs/)
- [PostgreSQL Documentation](https://www.postgresql.org/docs/)
- [Redis Documentation](https://redis.io/documentation)

---

**Need help?** Create an issue or contact support.
