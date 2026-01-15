"""
Main FastAPI Application for Automated Email Support System
"""
from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks, status
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Optional
from contextlib import asynccontextmanager

from config import get_settings
from database import get_db, async_engine
from models import Base
from schemas import (
    EmailIngest, EmailResponse, EmailClassification,
    TicketCreate, TicketEscalate, TicketUpdate, TicketResponse,
    SystemStats, AutoResponseResult
)
from services import EmailService, TicketService, AnalyticsService
from queue_manager import get_queue_manager

settings = get_settings()

# Initialize services
email_service = EmailService()
ticket_service = TicketService()
analytics_service = AnalyticsService()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle manager for FastAPI application"""
    # Startup
    print("Starting up Automated Email Support System...")
    
    # Create database tables
    async with async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Database tables created")
    
    # Connect to queue manager
    queue_manager = get_queue_manager()
    await queue_manager.connect()
    print("Connected to queue manager")
    
    yield
    
    # Shutdown
    print("Shutting down...")
    await queue_manager.disconnect()


# Initialize FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Automated Email Support System with LLM/RAG capabilities",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify actual origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Health check endpoint
@app.get("/", tags=["Health"])
async def root():
    """Root endpoint - health check"""
    return {
        "message": "Automated Email Support System API",
        "version": settings.APP_VERSION,
        "status": "healthy"
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Detailed health check"""
    queue_manager = get_queue_manager()
    queue_stats = await queue_manager.get_queue_stats()
    
    return {
        "status": "healthy",
        "queue_stats": queue_stats,
        "auto_response_enabled": settings.AUTO_RESPONSE_ENABLED
    }


# Email Endpoints
@app.post(
    "/api/incoming-emails/ingest",
    response_model=EmailResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Emails"]
)
async def ingest_email(
    email_data: EmailIngest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """
    Ingest incoming email for processing
    
    This endpoint:
    1. Creates email record in database
    2. Adds to processing queue
    3. Triggers background processing (classification & auto-response)
    """
    try:
        # Ingest email
        email = await email_service.ingest_email(email_data, db)
        await db.commit()
        
        # Process email in background
        background_tasks.add_task(
            process_email_background,
            email.id,
            db
        )
        
        return email
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error ingesting email: {str(e)}"
        )


@app.get(
    "/api/emails",
    response_model=List[EmailResponse],
    tags=["Emails"]
)
async def get_emails(
    skip: int = 0,
    limit: int = 100,
    category: Optional[str] = None,
    needs_escalation: Optional[bool] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Get list of emails with optional filters
    
    Query Parameters:
    - skip: Number of records to skip (pagination)
    - limit: Max number of records to return
    - category: Filter by email category
    - needs_escalation: Filter by escalation need
    """
    try:
        emails = await email_service.get_emails(
            db, skip, limit, category, needs_escalation
        )
        return emails
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving emails: {str(e)}"
        )


@app.get(
    "/api/emails/{email_id}",
    response_model=EmailResponse,
    tags=["Emails"]
)
async def get_email(
    email_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Get specific email by ID"""
    from sqlalchemy import select
    from models import Email
    
    try:
        result = await db.execute(select(Email).where(Email.id == email_id))
        email = result.scalar_one_or_none()
        
        if not email:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Email {email_id} not found"
            )
        
        return email
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving email: {str(e)}"
        )


@app.post(
    "/api/emails/{email_id}/process",
    response_model=EmailResponse,
    tags=["Emails"]
)
async def process_email_endpoint(
    email_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Manually trigger email processing
    
    This endpoint processes the email immediately instead of using the queue
    """
    try:
        email = await email_service.process_email(email_id, db)
        await db.commit()
        return email
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing email: {str(e)}"
        )


# Ticket Endpoints
@app.post(
    "/api/tickets",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Tickets"]
)
async def create_ticket(
    ticket_data: TicketCreate,
    db: AsyncSession = Depends(get_db)
):
    """
    Create new support ticket
    
    This endpoint creates a ticket manually.
    Use the escalate endpoint to create from an email.
    """
    try:
        ticket = await ticket_service.create_ticket(ticket_data, db)
        await db.commit()
        return ticket
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error creating ticket: {str(e)}"
        )


@app.get(
    "/api/tickets",
    response_model=List[TicketResponse],
    tags=["Tickets"]
)
async def get_tickets(
    skip: int = 0,
    limit: int = 100,
    status: Optional[str] = None,
    category: Optional[str] = None,
    assigned_agent_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db)
):
    """
    Get list of tickets with optional filters
    
    Query Parameters:
    - skip: Number of records to skip (pagination)
    - limit: Max number of records to return
    - status: Filter by ticket status
    - category: Filter by category
    - assigned_agent_id: Filter by assigned agent
    """
    try:
        tickets = await ticket_service.get_tickets(
            db, skip, limit, status, category, assigned_agent_id
        )
        return tickets
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving tickets: {str(e)}"
        )


@app.get(
    "/api/tickets/{ticket_id}",
    response_model=TicketResponse,
    tags=["Tickets"]
)
async def get_ticket(
    ticket_id: str,
    db: AsyncSession = Depends(get_db)
):
    """Get specific ticket by ID"""
    from sqlalchemy import select
    from models import Ticket
    
    try:
        result = await db.execute(
            select(Ticket).where(Ticket.ticket_id == ticket_id)
        )
        ticket = result.scalar_one_or_none()
        
        if not ticket:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Ticket {ticket_id} not found"
            )
        
        return ticket
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving ticket: {str(e)}"
        )


@app.post(
    "/api/tickets/escalate",
    response_model=TicketResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Tickets"]
)
async def escalate_email_to_ticket(
    escalate_data: TicketEscalate,
    db: AsyncSession = Depends(get_db)
):
    """
    Escalate email to ticket for human agent review
    
    This endpoint creates a ticket from an existing email
    and marks it for escalation to a human agent.
    """
    from sqlalchemy import select
    from models import Email
    
    try:
        # Get email by email_id string
        result = await db.execute(
            select(Email).where(Email.email_id == escalate_data.ticket_id)
        )
        email = result.scalar_one_or_none()
        
        if not email:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Email {escalate_data.ticket_id} not found"
            )
        
        ticket = await ticket_service.escalate_from_email(email.id, db)
        await db.commit()
        return ticket
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error escalating email: {str(e)}"
        )


@app.patch(
    "/api/tickets/{ticket_id}",
    response_model=TicketResponse,
    tags=["Tickets"]
)
async def update_ticket(
    ticket_id: str,
    update_data: TicketUpdate,
    db: AsyncSession = Depends(get_db)
):
    """
    Update ticket status, priority, or assignment
    
    This endpoint allows updating:
    - Ticket status (open, in_progress, resolved, closed)
    - Priority level
    - Assigned agent
    """
    try:
        ticket = await ticket_service.update_ticket(
            ticket_id,
            update_data.status,
            update_data.priority,
            update_data.assigned_agent_id,
            db
        )
        await db.commit()
        return ticket
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e)
        )
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error updating ticket: {str(e)}"
        )


# Analytics Endpoints
@app.get(
    "/api/analytics/stats",
    response_model=SystemStats,
    tags=["Analytics"]
)
async def get_system_stats(
    db: AsyncSession = Depends(get_db)
):
    """
    Get system statistics and metrics
    
    Returns comprehensive stats including:
    - Total emails processed
    - Auto-response success rate
    - Escalation metrics
    - Category breakdown
    - Ticket status distribution
    """
    try:
        stats = await analytics_service.get_system_stats(db)
        return stats
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving stats: {str(e)}"
        )


@app.get(
    "/api/analytics/queue",
    tags=["Analytics"]
)
async def get_queue_stats():
    """
    Get queue statistics
    
    Returns current state of processing queues:
    - Number of emails queued
    - Number being processed
    - Number failed
    """
    try:
        queue_manager = get_queue_manager()
        stats = await queue_manager.get_queue_stats()
        return stats
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error retrieving queue stats: {str(e)}"
        )


# Background Tasks
async def process_email_background(email_id: int, db: AsyncSession):
    """
    Background task to process email
    
    This is called asynchronously after email ingestion
    """
    try:
        await email_service.process_email(email_id, db)
        await db.commit()
        print(f"Successfully processed email {email_id}")
    except Exception as e:
        await db.rollback()
        print(f"Error processing email {email_id}: {e}")


# Error Handlers
@app.exception_handler(404)
async def not_found_handler(request, exc):
    """Handle 404 errors"""
    return {
        "error": "Not Found",
        "detail": "The requested resource was not found",
        "status_code": 404
    }


@app.exception_handler(500)
async def internal_error_handler(request, exc):
    """Handle 500 errors"""
    return {
        "error": "Internal Server Error",
        "detail": "An unexpected error occurred",
        "status_code": 500
    }


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        log_level="info"
    )
