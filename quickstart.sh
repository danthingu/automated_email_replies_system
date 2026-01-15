#!/bin/bash

# Quickstart script for Automated Email Support System
# This script helps set up the application quickly

set -e  # Exit on error

echo "=========================================="
echo "Automated Email Support System"
echo "Quick Start Setup"
echo "=========================================="
echo ""

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to print colored messages
print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

# Check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Step 1: Check prerequisites
echo "Step 1: Checking prerequisites..."
echo ""

# Check Python
if command_exists python3; then
    PYTHON_VERSION=$(python3 --version | cut -d ' ' -f 2)
    print_success "Python found: $PYTHON_VERSION"
else
    print_error "Python 3 not found. Please install Python 3.10+"
    exit 1
fi

# Check PostgreSQL
if command_exists psql; then
    print_success "PostgreSQL found"
else
    print_warning "PostgreSQL not found. You'll need to install it."
    echo "  macOS: brew install postgresql@15"
    echo "  Ubuntu: sudo apt install postgresql-15"
fi

# Check Redis
if command_exists redis-cli; then
    print_success "Redis found"
else
    print_warning "Redis not found. You'll need to install it."
    echo "  macOS: brew install redis"
    echo "  Ubuntu: sudo apt install redis-server"
fi

echo ""

# Step 2: Create virtual environment
echo "Step 2: Setting up virtual environment..."
if [ ! -d "venv" ]; then
    python3 -m venv venv
    print_success "Virtual environment created"
else
    print_success "Virtual environment already exists"
fi

# Activate virtual environment
source venv/bin/activate
print_success "Virtual environment activated"
echo ""

# Step 3: Install dependencies
echo "Step 3: Installing dependencies..."
pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
print_success "Dependencies installed"
echo ""

# Step 4: Environment configuration
echo "Step 4: Configuring environment..."
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    
    # Generate secret key
    SECRET_KEY=$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')
    
    # Prompt for OpenAI API key
    echo ""
    read -p "Enter your OpenAI API key (or press Enter to skip): " OPENAI_KEY
    
    if [ -z "$OPENAI_KEY" ]; then
        OPENAI_KEY="your-openai-api-key-here"
        print_warning "OpenAI API key not provided. You'll need to set it in .env later."
    fi
    
    # Create .env file
    cat > .env << EOF
# Database
DATABASE_URL=postgresql+asyncpg://email_user:email_password@localhost:5432/email_support
DATABASE_URL_SYNC=postgresql://email_user:email_password@localhost:5432/email_support

# Redis
REDIS_URL=redis://localhost:6379/0

# OpenAI API
OPENAI_API_KEY=$OPENAI_KEY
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
SECRET_KEY=$SECRET_KEY
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

# Rate Limiting
RATE_LIMIT_PER_MINUTE=100
EOF
    
    print_success ".env file created"
else
    print_success ".env file already exists"
fi
echo ""

# Step 5: Database setup
echo "Step 5: Setting up database..."
if command_exists psql; then
    echo "Creating PostgreSQL database..."
    
    # Try to create database (ignore errors if already exists)
    createdb email_support 2>/dev/null || print_warning "Database may already exist"
    
    print_success "Database setup complete"
else
    print_warning "PostgreSQL not available. Please set up database manually."
fi
echo ""

# Step 6: Start services
echo "Step 6: Starting services..."

# Check if Redis is running
if command_exists redis-cli; then
    if redis-cli ping >/dev/null 2>&1; then
        print_success "Redis is running"
    else
        print_warning "Redis is not running. Starting Redis..."
        if [[ "$OSTYPE" == "darwin"* ]]; then
            brew services start redis 2>/dev/null || redis-server --daemonize yes
        else
            sudo systemctl start redis-server 2>/dev/null || redis-server --daemonize yes
        fi
        sleep 2
        if redis-cli ping >/dev/null 2>&1; then
            print_success "Redis started"
        else
            print_error "Failed to start Redis"
        fi
    fi
fi
echo ""

# Step 7: Create necessary directories
echo "Step 7: Creating directories..."
mkdir -p chroma_db logs
print_success "Directories created"
echo ""

# Final summary
echo "=========================================="
echo -e "${GREEN}Setup Complete!${NC}"
echo "=========================================="
echo ""
echo "To start the application:"
echo "  1. Activate virtual environment: source venv/bin/activate"
echo "  2. Run the server: python main.py"
echo "  3. Open browser: http://localhost:8000/docs"
echo ""
echo "Quick commands:"
echo "  - Start server: python main.py"
echo "  - Run tests: ./test_api.sh"
echo "  - Run demo: python example_usage.py"
echo ""
echo "Documentation:"
echo "  - README.md - Full documentation"
echo "  - SETUP_GUIDE.md - Detailed setup guide"
echo "  - API Docs: http://localhost:8000/docs"
echo ""

# Ask if user wants to start the server
read -p "Would you like to start the server now? (y/n): " START_SERVER

if [ "$START_SERVER" = "y" ] || [ "$START_SERVER" = "Y" ]; then
    echo ""
    echo "Starting server..."
    echo "Press Ctrl+C to stop"
    echo ""
    python main.py
else
    echo ""
    echo "Setup complete! Start the server when ready with: python main.py"
fi
