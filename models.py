"""
Database models for the Automated Email Support System
"""
from datetime import datetime
from enum import Enum
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, ForeignKey, Boolean, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship

Base = declarative_base()


class EmailCategory(str, Enum):
    """Email categories"""
    BILLING = "billing"
    TECHNICAL = "technical"
    GENERAL = "general"
    COMPLAINT = "complaint"
    FEATURE_REQUEST = "feature_request"
    URGENT = "urgent"
    SPAM = "spam"


class TicketStatus(str, Enum):
    """Ticket status"""
    OPEN = "open"
    IN_PROGRESS = "in_progress"
    RESOLVED = "resolved"
    CLOSED = "closed"
    ESCALATED = "escalated"


class TicketPriority(str, Enum):
    """Ticket priority"""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class Email(Base):
    """Email entity"""
    __tablename__ = "emails"
    
    id = Column(Integer, primary_key=True, index=True)
    email_id = Column(String(255), unique=True, index=True, nullable=False)
    sender = Column(String(255), nullable=False)
    recipient = Column(String(255), nullable=False)
    subject = Column(String(500), nullable=False)
    body = Column(Text, nullable=False)
    
    # Classification
    category = Column(String(50), nullable=True)
    confidence_score = Column(Float, nullable=True)
    sentiment = Column(String(20), nullable=True)  # positive, negative, neutral
    
    # Processing status
    is_processed = Column(Boolean, default=False)
    is_auto_responded = Column(Boolean, default=False)
    needs_escalation = Column(Boolean, default=False)
    
    # Timestamps
    received_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True)
    
    # Relationships
    ticket = relationship("Ticket", back_populates="email", uselist=False)
    auto_response = relationship("AutoResponse", back_populates="email", uselist=False)


class Ticket(Base):
    """Ticket entity for escalated issues"""
    __tablename__ = "tickets"
    
    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(String(255), unique=True, index=True, nullable=False)
    
    # Ticket details
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(String(50), nullable=False)
    priority = Column(String(20), default=TicketPriority.MEDIUM)
    status = Column(String(20), default=TicketStatus.OPEN)
    
    # Assignment
    assigned_agent_id = Column(Integer, ForeignKey("agents.id"), nullable=True)
    
    # Relationships
    email_id = Column(Integer, ForeignKey("emails.id"), nullable=True)
    email = relationship("Email", back_populates="ticket")
    agent = relationship("Agent", back_populates="tickets")
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)


class Agent(Base):
    """Human agent entity"""
    __tablename__ = "agents"
    
    id = Column(Integer, primary_key=True, index=True)
    agent_id = Column(String(255), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, nullable=False)
    
    # Agent status
    is_active = Column(Boolean, default=True)
    specializations = Column(JSON, nullable=True)  # List of categories they handle
    
    # Performance metrics
    tickets_resolved = Column(Integer, default=0)
    average_resolution_time = Column(Float, nullable=True)  # in hours
    
    # Relationships
    tickets = relationship("Ticket", back_populates="agent")
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    last_active_at = Column(DateTime, default=datetime.utcnow)


class KnowledgeBase(Base):
    """Knowledge base for RAG system"""
    __tablename__ = "knowledge_base"
    
    id = Column(Integer, primary_key=True, index=True)
    kb_id = Column(String(255), unique=True, index=True, nullable=False)
    
    # Content
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    category = Column(String(50), nullable=False)
    
    # Metadata
    tags = Column(JSON, nullable=True)  # List of tags
    embedding_id = Column(String(255), nullable=True)  # Reference to vector DB
    
    # Usage statistics
    usage_count = Column(Integer, default=0)
    success_rate = Column(Float, default=0.0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AutoResponse(Base):
    """Auto-generated responses"""
    __tablename__ = "auto_responses"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Reference to email
    email_id = Column(Integer, ForeignKey("emails.id"), nullable=False)
    email = relationship("Email", back_populates="auto_response")
    
    # Response details
    response_text = Column(Text, nullable=False)
    confidence_score = Column(Float, nullable=False)
    kb_sources = Column(JSON, nullable=True)  # List of KB IDs used
    
    # Status
    is_sent = Column(Boolean, default=False)
    was_helpful = Column(Boolean, nullable=True)  # Feedback from user
    
    # Timestamps
    generated_at = Column(DateTime, default=datetime.utcnow)
    sent_at = Column(DateTime, nullable=True)


class EmailQueue(Base):
    """Queue for email processing"""
    __tablename__ = "email_queue"
    
    id = Column(Integer, primary_key=True, index=True)
    queue_id = Column(String(255), unique=True, index=True, nullable=False)
    
    # Queue details
    email_id = Column(Integer, ForeignKey("emails.id"), nullable=False)
    priority = Column(Integer, default=5)  # 1-10, higher = more priority
    
    # Processing status
    is_processing = Column(Boolean, default=False)
    is_completed = Column(Boolean, default=False)
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    added_at = Column(DateTime, default=datetime.utcnow)
    processing_started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)


class Analytics(Base):
    """Analytics and monitoring data"""
    __tablename__ = "analytics"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Metrics
    metric_name = Column(String(100), nullable=False)
    metric_value = Column(Float, nullable=False)
    metric_metadata = Column(JSON, nullable=True)
    
    # Time period
    recorded_at = Column(DateTime, default=datetime.utcnow)
    period_start = Column(DateTime, nullable=True)
    period_end = Column(DateTime, nullable=True)
