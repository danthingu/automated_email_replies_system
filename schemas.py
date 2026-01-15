"""
Pydantic schemas for request/response validation
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, EmailStr, Field
from models import EmailCategory, TicketStatus, TicketPriority


# Email Schemas
class EmailIngest(BaseModel):
    """Schema for incoming email ingestion"""
    email_id: str = Field(..., description="Unique email identifier")
    sender: EmailStr = Field(..., description="Sender email address")
    recipient: EmailStr = Field(..., description="Recipient email address")
    subject: str = Field(..., max_length=500, description="Email subject")
    body: str = Field(..., description="Email body content")


class EmailResponse(BaseModel):
    """Schema for email response"""
    id: int
    email_id: str
    sender: str
    recipient: str
    subject: str
    body: str
    category: Optional[str] = None
    confidence_score: Optional[float] = None
    sentiment: Optional[str] = None
    is_processed: bool
    is_auto_responded: bool
    needs_escalation: bool
    received_at: datetime
    processed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class EmailClassification(BaseModel):
    """Schema for email classification result"""
    email_id: str
    category: str
    confidence_score: float
    sentiment: str
    needs_escalation: bool


# Ticket Schemas
class TicketCreate(BaseModel):
    """Schema for creating a ticket"""
    title: str = Field(..., max_length=500)
    description: str
    category: str
    priority: str = Field(default=TicketPriority.MEDIUM)
    email_id: Optional[int] = None


class TicketEscalate(BaseModel):
    """Schema for escalating a ticket"""
    ticket_id: str


class TicketUpdate(BaseModel):
    """Schema for updating a ticket"""
    status: Optional[str] = None
    priority: Optional[str] = None
    assigned_agent_id: Optional[int] = None


class TicketResponse(BaseModel):
    """Schema for ticket response"""
    id: int
    ticket_id: str
    title: str
    description: str
    category: str
    priority: str
    status: str
    assigned_agent_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    resolved_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


# Agent Schemas
class AgentResponse(BaseModel):
    """Schema for agent response"""
    id: int
    agent_id: str
    name: str
    email: str
    is_active: bool
    specializations: Optional[List[str]] = None
    tickets_resolved: int
    average_resolution_time: Optional[float] = None
    
    class Config:
        from_attributes = True


# Auto Response Schemas
class AutoResponseGenerate(BaseModel):
    """Schema for generating auto response"""
    email_id: int
    user_query: str


class AutoResponseResult(BaseModel):
    """Schema for auto response result"""
    email_id: int
    response_text: str
    confidence_score: float
    kb_sources: Optional[List[str]] = None
    is_sent: bool


# Knowledge Base Schemas
class KnowledgeBaseCreate(BaseModel):
    """Schema for creating KB entry"""
    question: str
    answer: str
    category: str
    tags: Optional[List[str]] = None


class KnowledgeBaseResponse(BaseModel):
    """Schema for KB response"""
    id: int
    kb_id: str
    question: str
    answer: str
    category: str
    tags: Optional[List[str]] = None
    usage_count: int
    success_rate: float
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# Analytics Schemas
class AnalyticsMetric(BaseModel):
    """Schema for analytics metric"""
    metric_name: str
    metric_value: float
    metric_metadata: Optional[Dict[str, Any]] = None
    period_start: Optional[datetime] = None
    period_end: Optional[datetime] = None


class SystemStats(BaseModel):
    """Schema for system statistics"""
    total_emails_processed: int
    total_auto_responses: int
    total_escalated_tickets: int
    auto_response_success_rate: float
    average_processing_time: float
    emails_by_category: Dict[str, int]
    tickets_by_status: Dict[str, int]
