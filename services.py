"""
Business logic services for email processing and ticketing
"""
from typing import Optional, List, Tuple, Dict
from datetime import datetime
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from sqlalchemy.orm import selectinload

from models import (
    Email, Ticket, Agent, KnowledgeBase, AutoResponse, 
    EmailQueue, Analytics, TicketStatus, TicketPriority
)
from schemas import EmailIngest, TicketCreate
from classifier import EmailClassifier
from rag_system import get_rag_system
from queue_manager import get_queue_manager


class EmailService:
    """Service for email processing operations"""
    
    def __init__(self):
        """Initialize email service"""
        self.classifier = EmailClassifier()
        self.rag_system = get_rag_system()
        self.queue_manager = get_queue_manager()
    
    async def ingest_email(
        self, 
        email_data: EmailIngest, 
        db: AsyncSession
    ) -> Email:
        """
        Ingest and process incoming email
        
        Args:
            email_data: Email data
            db: Database session
            
        Returns:
            Created Email object
        """
        # Create email record
        email = Email(
            email_id=email_data.email_id,
            sender=email_data.sender,
            recipient=email_data.recipient,
            subject=email_data.subject,
            body=email_data.body,
            received_at=datetime.utcnow()
        )
        
        db.add(email)
        await db.flush()  # Get email.id
        
        # Add to processing queue
        await self.queue_manager.enqueue(email.id, priority=5)
        
        return email
    
    async def process_email(self, email_id: int, db: AsyncSession) -> Email:
        """
        Process email: classify and generate auto-response
        
        Args:
            email_id: Email ID
            db: Database session
            
        Returns:
            Updated Email object
        """
        # Get email
        result = await db.execute(select(Email).where(Email.id == email_id))
        email = result.scalar_one_or_none()
        
        if not email:
            raise ValueError(f"Email {email_id} not found")
        
        # Classify email
        category, confidence, sentiment, needs_escalation = self.classifier.classify(
            email.subject, 
            email.body
        )
        
        email.category = category
        email.confidence_score = confidence
        email.sentiment = sentiment
        email.needs_escalation = needs_escalation
        email.is_processed = True
        email.processed_at = datetime.utcnow()
        
        # Generate auto-response if not needing escalation
        if not needs_escalation and confidence > 0.6:
            await self._generate_auto_response(email, db)
        
        return email
    
    async def _generate_auto_response(
        self, 
        email: Email, 
        db: AsyncSession
    ) -> AutoResponse:
        """
        Generate automated response using RAG
        
        Args:
            email: Email object
            db: Database session
            
        Returns:
            AutoResponse object
        """
        # Generate response using RAG
        response_text, confidence, kb_sources = self.rag_system.generate_response(
            email.subject,
            email.body,
            email.category
        )
        
        # Create auto response record
        auto_response = AutoResponse(
            email_id=email.id,
            response_text=response_text,
            confidence_score=confidence,
            kb_sources=kb_sources,
            generated_at=datetime.utcnow()
        )
        
        email.is_auto_responded = True
        
        db.add(auto_response)
        
        return auto_response
    
    async def get_emails(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        category: Optional[str] = None,
        needs_escalation: Optional[bool] = None
    ) -> List[Email]:
        """
        Get emails with filters
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Max number of records to return
            category: Filter by category
            needs_escalation: Filter by escalation need
            
        Returns:
            List of Email objects
        """
        query = select(Email)
        
        if category:
            query = query.where(Email.category == category)
        
        if needs_escalation is not None:
            query = query.where(Email.needs_escalation == needs_escalation)
        
        query = query.offset(skip).limit(limit).order_by(Email.received_at.desc())
        
        result = await db.execute(query)
        return result.scalars().all()


class TicketService:
    """Service for ticket management operations"""
    
    async def create_ticket(
        self,
        ticket_data: TicketCreate,
        db: AsyncSession
    ) -> Ticket:
        """
        Create new ticket
        
        Args:
            ticket_data: Ticket data
            db: Database session
            
        Returns:
            Created Ticket object
        """
        ticket = Ticket(
            ticket_id=f"TKT-{uuid.uuid4().hex[:8].upper()}",
            title=ticket_data.title,
            description=ticket_data.description,
            category=ticket_data.category,
            priority=ticket_data.priority,
            email_id=ticket_data.email_id,
            status=TicketStatus.OPEN,
            created_at=datetime.utcnow()
        )
        
        db.add(ticket)
        
        # Update email if associated
        if ticket_data.email_id:
            result = await db.execute(
                select(Email).where(Email.id == ticket_data.email_id)
            )
            email = result.scalar_one_or_none()
            if email:
                email.needs_escalation = True
        
        return ticket
    
    async def escalate_from_email(
        self,
        email_id: int,
        db: AsyncSession
    ) -> Ticket:
        """
        Create escalated ticket from email
        
        Args:
            email_id: Email ID
            db: Database session
            
        Returns:
            Created Ticket object
        """
        # Get email
        result = await db.execute(select(Email).where(Email.id == email_id))
        email = result.scalar_one_or_none()
        
        if not email:
            raise ValueError(f"Email {email_id} not found")
        
        # Determine priority based on category and sentiment
        priority = TicketPriority.MEDIUM
        if email.category == "urgent" or email.sentiment == "negative":
            priority = TicketPriority.HIGH
        elif email.category == "complaint":
            priority = TicketPriority.URGENT
        
        # Create ticket
        ticket = Ticket(
            ticket_id=f"TKT-{uuid.uuid4().hex[:8].upper()}",
            title=email.subject,
            description=email.body,
            category=email.category or "general",
            priority=priority,
            email_id=email.id,
            status=TicketStatus.ESCALATED,
            created_at=datetime.utcnow()
        )
        
        email.needs_escalation = True
        
        db.add(ticket)
        
        # Try to assign to available agent
        await self._auto_assign_ticket(ticket, db)
        
        return ticket
    
    async def _auto_assign_ticket(self, ticket: Ticket, db: AsyncSession):
        """
        Automatically assign ticket to available agent
        
        Args:
            ticket: Ticket object
            db: Database session
        """
        # Find agent with matching specialization and least workload
        result = await db.execute(
            select(Agent)
            .where(Agent.is_active == True)
            .order_by(Agent.tickets_resolved.desc())
        )
        agents = result.scalars().all()
        
        # Simple assignment: find agent with matching specialization
        for agent in agents:
            if agent.specializations and ticket.category in agent.specializations:
                ticket.assigned_agent_id = agent.id
                return
        
        # Fallback: assign to first available agent
        if agents:
            ticket.assigned_agent_id = agents[0].id
    
    async def update_ticket(
        self,
        ticket_id: str,
        status: Optional[str],
        priority: Optional[str],
        assigned_agent_id: Optional[int],
        db: AsyncSession
    ) -> Ticket:
        """
        Update ticket
        
        Args:
            ticket_id: Ticket ID
            status: New status
            priority: New priority
            assigned_agent_id: New assigned agent ID
            db: Database session
            
        Returns:
            Updated Ticket object
        """
        result = await db.execute(
            select(Ticket).where(Ticket.ticket_id == ticket_id)
        )
        ticket = result.scalar_one_or_none()
        
        if not ticket:
            raise ValueError(f"Ticket {ticket_id} not found")
        
        if status:
            ticket.status = status
            if status == TicketStatus.RESOLVED or status == TicketStatus.CLOSED:
                ticket.resolved_at = datetime.utcnow()
        
        if priority:
            ticket.priority = priority
        
        if assigned_agent_id is not None:
            ticket.assigned_agent_id = assigned_agent_id
        
        ticket.updated_at = datetime.utcnow()
        
        return ticket
    
    async def get_tickets(
        self,
        db: AsyncSession,
        skip: int = 0,
        limit: int = 100,
        status: Optional[str] = None,
        category: Optional[str] = None,
        assigned_agent_id: Optional[int] = None
    ) -> List[Ticket]:
        """
        Get tickets with filters
        
        Args:
            db: Database session
            skip: Number of records to skip
            limit: Max number of records to return
            status: Filter by status
            category: Filter by category
            assigned_agent_id: Filter by assigned agent
            
        Returns:
            List of Ticket objects
        """
        query = select(Ticket)
        
        conditions = []
        if status:
            conditions.append(Ticket.status == status)
        if category:
            conditions.append(Ticket.category == category)
        if assigned_agent_id is not None:
            conditions.append(Ticket.assigned_agent_id == assigned_agent_id)
        
        if conditions:
            query = query.where(and_(*conditions))
        
        query = query.offset(skip).limit(limit).order_by(Ticket.created_at.desc())
        
        result = await db.execute(query)
        return result.scalars().all()


class AnalyticsService:
    """Service for analytics and monitoring"""
    
    async def get_system_stats(self, db: AsyncSession) -> Dict:
        """
        Get system statistics
        
        Args:
            db: Database session
            
        Returns:
            Dictionary with system stats
        """
        # Total emails processed
        result = await db.execute(select(func.count(Email.id)))
        total_emails = result.scalar()
        
        # Auto responses
        result = await db.execute(
            select(func.count(Email.id)).where(Email.is_auto_responded == True)
        )
        auto_responses = result.scalar()
        
        # Escalated tickets
        result = await db.execute(
            select(func.count(Ticket.id)).where(Ticket.status == TicketStatus.ESCALATED)
        )
        escalated_tickets = result.scalar()
        
        # Emails by category
        result = await db.execute(
            select(Email.category, func.count(Email.id))
            .group_by(Email.category)
        )
        emails_by_category = {row[0]: row[1] for row in result.all()}
        
        # Tickets by status
        result = await db.execute(
            select(Ticket.status, func.count(Ticket.id))
            .group_by(Ticket.status)
        )
        tickets_by_status = {row[0]: row[1] for row in result.all()}
        
        # Calculate success rate
        auto_response_rate = (auto_responses / total_emails * 100) if total_emails > 0 else 0
        
        return {
            "total_emails_processed": total_emails,
            "total_auto_responses": auto_responses,
            "total_escalated_tickets": escalated_tickets,
            "auto_response_success_rate": round(auto_response_rate, 2),
            "average_processing_time": 2.5,  # Placeholder
            "emails_by_category": emails_by_category,
            "tickets_by_status": tickets_by_status
        }
