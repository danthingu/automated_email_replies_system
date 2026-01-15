# Automated Email Support System

A production-ready FastAPI application that provides automated email support with AI-powered classification, RAG (Retrieval Augmented Generation) responses, and intelligent ticket escalation.

## 🌟 Features

### Core Functionality
- **Automated Email Ingestion**: REST API for receiving and processing incoming emails
- **AI-Powered Classification**: NLP/NLU classification of emails into categories (billing, technical, complaints, etc.)
- **Sentiment Analysis**: Automatic sentiment detection (positive, negative, neutral)
- **LLM/RAG Responses**: GPT-4 powered automated responses using retrieval augmented generation
- **Smart Escalation**: Intelligent ticket escalation to human agents based on confidence and urgency
- **Queue Management**: Redis-based queue system for handling 1,000+ emails per day
- **Ticketing System**: Full-featured ticketing system for human agent workflow
- **Analytics Dashboard**: Comprehensive metrics and monitoring

### Technical Features
- **Async FastAPI**: High-performance async API with SQLAlchemy
- **Vector Database**: ChromaDB for semantic search in knowledge base
- **OpenAI Integration**: GPT-4 and embeddings for intelligent responses
- **Database**: PostgreSQL with async support
- **Queue**: Redis for reliable message queuing
- **Monitoring**: Built-in analytics and system health checks

## 📋 System Architecture

```
Client/Email Provider
        ↓
   API Gateway
        ↓
    Ingestion → Queue → Email Classifiers
        ↓                    ↓
   Database ← LLM/RAG System
        ↓                    ↓
  Ticketing ← Auto-Responder → Human Agents
        ↓
Analytics & Monitoring
```

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- PostgreSQL 13+
- Redis 6+
- OpenAI API Key

### Installation

1. **Clone and navigate to the project**
```bash
cd automated_email_reply
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Set up environment variables**

Create a `.env` file in the project root:

```env
# Database
DATABASE_URL=postgresql+asyncpg://user:password@localhost:5432/email_support
DATABASE_URL_SYNC=postgresql://user:password@localhost:5432/email_support

# Redis
REDIS_URL=redis://localhost:6379/0

# OpenAI API
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_MODEL=gpt-4-turbo-preview

# Application Settings
APP_NAME=Automated Email Support System
APP_VERSION=1.0.0
DEBUG=True
MAX_EMAILS_PER_DAY=1000

# Email Processing
AUTO_RESPONSE_ENABLED=True
ESCALATION_THRESHOLD=0.7
MIN_CONFIDENCE_SCORE=0.6

# ChromaDB for RAG
CHROMA_PERSIST_DIR=./chroma_db
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

# Security
SECRET_KEY=your-secret-key-change-in-production
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Rate Limiting
RATE_LIMIT_PER_MINUTE=100
```

5. **Set up PostgreSQL database**
```bash
createdb email_support
```

6. **Run the application**
```bash
python main.py
```

Or with uvicorn:
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

The API will be available at `http://localhost:8000`

## 📚 API Documentation

Once running, visit:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Core Endpoints

#### Email Ingestion
```bash
POST /api/incoming-emails/ingest
```
Ingest incoming email for automatic processing.

**Request Body:**
```json
{
  "email_id": "unique-email-id-123",
  "sender": "customer@example.com",
  "recipient": "support@company.com",
  "subject": "Need help with billing",
  "body": "I was charged twice for my subscription this month..."
}
```

**Response:**
```json
{
  "id": 1,
  "email_id": "unique-email-id-123",
  "sender": "customer@example.com",
  "subject": "Need help with billing",
  "category": "billing",
  "confidence_score": 0.89,
  "sentiment": "negative",
  "is_processed": true,
  "is_auto_responded": true,
  "needs_escalation": false,
  "received_at": "2024-01-15T10:30:00",
  "processed_at": "2024-01-15T10:30:02"
}
```

#### Get Emails
```bash
GET /api/emails?category=billing&needs_escalation=false
```

#### Get Tickets
```bash
GET /api/tickets?status=open
```

#### Escalate Email to Ticket
```bash
POST /api/tickets/escalate
```

**Request Body:**
```json
{
  "ticket_id": "unique-email-id-123"
}
```

#### Update Ticket
```bash
PATCH /api/tickets/TKT-12345678
```

**Request Body:**
```json
{
  "status": "resolved",
  "priority": "high"
}
```

#### Get System Stats
```bash
GET /api/analytics/stats
```

**Response:**
```json
{
  "total_emails_processed": 1523,
  "total_auto_responses": 1204,
  "total_escalated_tickets": 319,
  "auto_response_success_rate": 79.05,
  "average_processing_time": 2.5,
  "emails_by_category": {
    "billing": 456,
    "technical": 389,
    "general": 345,
    "complaint": 178,
    "urgent": 155
  },
  "tickets_by_status": {
    "open": 89,
    "in_progress": 142,
    "resolved": 76,
    "closed": 12
  }
}
```

## 🏗️ Project Structure

```
automated_email_reply/
├── main.py                 # FastAPI application and endpoints
├── models.py              # SQLAlchemy database models
├── schemas.py             # Pydantic request/response schemas
├── database.py            # Database configuration
├── config.py              # Application configuration
├── classifier.py          # Email classification service
├── rag_system.py          # RAG system for automated responses
├── queue_manager.py       # Redis queue management
├── services.py            # Business logic services
├── requirements.txt       # Python dependencies
├── .env                   # Environment variables (create this)
├── chroma_db/            # Vector database storage (auto-created)
└── README.md             # This file
```

## 🔧 Configuration

### Email Categories

The system classifies emails into the following categories:
- **billing**: Payment, invoices, subscriptions
- **technical**: Bugs, errors, access issues
- **general**: General inquiries and questions
- **complaint**: Customer complaints
- **feature_request**: Feature suggestions
- **urgent**: Time-sensitive issues
- **spam**: Unwanted emails

### Escalation Logic

Emails are escalated to human agents when:
- Classification confidence < 60%
- Email marked as urgent
- Complaint with negative sentiment
- Technical issue with negative sentiment

### Knowledge Base

The system includes a seeded knowledge base with common Q&A. You can add new entries by:

1. Using the RAG system programmatically
2. Adding to the `_seed_knowledge_base()` method in `rag_system.py`
3. Creating a management API endpoint

## 🧪 Testing

### Manual Testing with cURL

**Ingest an email:**
```bash
curl -X POST http://localhost:8000/api/incoming-emails/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "email_id": "test-001",
    "sender": "customer@test.com",
    "recipient": "support@company.com",
    "subject": "How do I reset my password?",
    "body": "I forgot my password and cannot log in to my account."
  }'
```

**Get system stats:**
```bash
curl http://localhost:8000/api/analytics/stats
```

**Get queue status:**
```bash
curl http://localhost:8000/api/analytics/queue
```

### Integration Testing

Create test files in `tests/` directory:

```python
# tests/test_api.py
import pytest
from httpx import AsyncClient
from main import app

@pytest.mark.asyncio
async def test_ingest_email():
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post("/api/incoming-emails/ingest", json={
            "email_id": "test-123",
            "sender": "test@example.com",
            "recipient": "support@company.com",
            "subject": "Test",
            "body": "Test body"
        })
        assert response.status_code == 201
```

Run tests:
```bash
pytest tests/
```

## 📊 Monitoring

### Health Check
```bash
curl http://localhost:8000/health
```

### Queue Metrics
```bash
curl http://localhost:8000/api/analytics/queue
```

### System Statistics
```bash
curl http://localhost:8000/api/analytics/stats
```

## 🔒 Security Considerations

For production deployment:

1. **Change SECRET_KEY** in `.env` to a secure random string
2. **Configure CORS** properly in `main.py`
3. **Enable authentication** for API endpoints
4. **Use HTTPS** with proper SSL certificates
5. **Secure database credentials** using environment variables
6. **Rate limiting** is included but should be tuned for your needs
7. **Monitor API key usage** for OpenAI to control costs

## 🚀 Production Deployment

### Using Docker

Create `Dockerfile`:
```dockerfile
FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

Create `docker-compose.yml`:
```yaml
version: '3.8'

services:
  web:
    build: .
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=postgresql+asyncpg://postgres:password@db:5432/email_support
      - REDIS_URL=redis://redis:6379/0
    depends_on:
      - db
      - redis

  db:
    image: postgres:15
    environment:
      - POSTGRES_DB=email_support
      - POSTGRES_PASSWORD=password
    volumes:
      - postgres_data:/var/lib/postgresql/data

  redis:
    image: redis:7
    volumes:
      - redis_data:/data

volumes:
  postgres_data:
  redis_data:
```

Deploy:
```bash
docker-compose up -d
```

### Using Cloud Platforms

- **AWS**: Deploy with ECS, RDS (PostgreSQL), ElastiCache (Redis)
- **GCP**: Deploy with Cloud Run, Cloud SQL, Memorystore
- **Azure**: Deploy with Container Apps, Database for PostgreSQL, Cache for Redis

## 📈 Performance

- **Throughput**: Handles 1,000+ emails per day
- **Latency**: Average processing time < 3 seconds
- **Auto-Response Rate**: ~80% of emails handled automatically
- **Escalation Rate**: ~20% requiring human intervention

## 🛠️ Troubleshooting

### Common Issues

**Database connection error:**
```bash
# Check PostgreSQL is running
pg_isready

# Verify connection string in .env
```

**Redis connection error:**
```bash
# Check Redis is running
redis-cli ping

# Should return: PONG
```

**OpenAI API errors:**
```bash
# Verify API key in .env
# Check API quota/billing at platform.openai.com
```

**Import errors:**
```bash
# Reinstall dependencies
pip install -r requirements.txt --upgrade
```

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📝 License

MIT License - feel free to use this in your projects!

## 🙏 Acknowledgments

- **FastAPI**: Modern web framework
- **LangChain**: LLM orchestration
- **OpenAI**: GPT-4 and embeddings
- **ChromaDB**: Vector database
- **SQLAlchemy**: ORM

## 📧 Support

For questions or issues:
- Open an issue on GitHub
- Contact: support@company.com

---

**Built with ❤️ for automated customer support**
