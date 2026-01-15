"""
Example usage of the Automated Email Support System API

This script demonstrates how to interact with the API programmatically.
"""
import asyncio
import httpx
from typing import Dict, List


class EmailSupportClient:
    """Client for interacting with the Email Support API"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.client = httpx.AsyncClient(timeout=30.0)
    
    async def close(self):
        """Close the HTTP client"""
        await self.client.aclose()
    
    async def health_check(self) -> Dict:
        """Check API health"""
        response = await self.client.get(f"{self.base_url}/health")
        return response.json()
    
    async def ingest_email(
        self,
        email_id: str,
        sender: str,
        recipient: str,
        subject: str,
        body: str
    ) -> Dict:
        """Ingest a new email"""
        data = {
            "email_id": email_id,
            "sender": sender,
            "recipient": recipient,
            "subject": subject,
            "body": body
        }
        response = await self.client.post(
            f"{self.base_url}/api/incoming-emails/ingest",
            json=data
        )
        return response.json()
    
    async def get_emails(
        self,
        category: str = None,
        needs_escalation: bool = None,
        limit: int = 10
    ) -> List[Dict]:
        """Get list of emails"""
        params = {"limit": limit}
        if category:
            params["category"] = category
        if needs_escalation is not None:
            params["needs_escalation"] = needs_escalation
        
        response = await self.client.get(
            f"{self.base_url}/api/emails",
            params=params
        )
        return response.json()
    
    async def get_email(self, email_id: int) -> Dict:
        """Get specific email details"""
        response = await self.client.get(
            f"{self.base_url}/api/emails/{email_id}"
        )
        return response.json()
    
    async def create_ticket(
        self,
        title: str,
        description: str,
        category: str,
        priority: str = "medium"
    ) -> Dict:
        """Create a new ticket"""
        data = {
            "title": title,
            "description": description,
            "category": category,
            "priority": priority
        }
        response = await self.client.post(
            f"{self.base_url}/api/tickets",
            json=data
        )
        return response.json()
    
    async def escalate_email(self, email_id: str) -> Dict:
        """Escalate email to ticket"""
        data = {"ticket_id": email_id}
        response = await self.client.post(
            f"{self.base_url}/api/tickets/escalate",
            json=data
        )
        return response.json()
    
    async def get_tickets(
        self,
        status: str = None,
        category: str = None,
        limit: int = 10
    ) -> List[Dict]:
        """Get list of tickets"""
        params = {"limit": limit}
        if status:
            params["status"] = status
        if category:
            params["category"] = category
        
        response = await self.client.get(
            f"{self.base_url}/api/tickets",
            params=params
        )
        return response.json()
    
    async def update_ticket(
        self,
        ticket_id: str,
        status: str = None,
        priority: str = None
    ) -> Dict:
        """Update ticket"""
        data = {}
        if status:
            data["status"] = status
        if priority:
            data["priority"] = priority
        
        response = await self.client.patch(
            f"{self.base_url}/api/tickets/{ticket_id}",
            json=data
        )
        return response.json()
    
    async def get_system_stats(self) -> Dict:
        """Get system statistics"""
        response = await self.client.get(
            f"{self.base_url}/api/analytics/stats"
        )
        return response.json()
    
    async def get_queue_stats(self) -> Dict:
        """Get queue statistics"""
        response = await self.client.get(
            f"{self.base_url}/api/analytics/queue"
        )
        return response.json()


async def demo():
    """Demonstrate API usage"""
    print("=" * 60)
    print("Automated Email Support System - API Demo")
    print("=" * 60)
    print()
    
    client = EmailSupportClient()
    
    try:
        # 1. Check API health
        print("1. Checking API health...")
        health = await client.health_check()
        print(f"   Status: {health['status']}")
        print()
        
        # 2. Ingest a billing email
        print("2. Ingesting billing email...")
        email1 = await client.ingest_email(
            email_id="demo-billing-001",
            sender="customer@example.com",
            recipient="support@company.com",
            subject="Question about my invoice",
            body="I received my invoice but I don't understand one of the charges. Can you explain the $19.99 fee?"
        )
        print(f"   Email ID: {email1['id']}")
        print(f"   Category: {email1.get('category', 'processing...')}")
        print()
        
        # 3. Ingest a technical email
        print("3. Ingesting technical support email...")
        email2 = await client.ingest_email(
            email_id="demo-tech-001",
            sender="user@test.com",
            recipient="support@company.com",
            subject="Cannot access my account",
            body="I've been trying to log in for the past hour but keep getting an error message. Help!"
        )
        print(f"   Email ID: {email2['id']}")
        print()
        
        # 4. Ingest an urgent complaint
        print("4. Ingesting urgent complaint...")
        email3 = await client.ingest_email(
            email_id="demo-urgent-001",
            sender="angry@customer.com",
            recipient="support@company.com",
            subject="URGENT: Critical system failure!",
            body="Your system has been down for 2 hours! This is costing me business. I need immediate assistance!"
        )
        print(f"   Email ID: {email3['id']}")
        print()
        
        # Wait for processing
        print("5. Waiting for email processing...")
        await asyncio.sleep(3)
        print("   Processing complete!")
        print()
        
        # 6. Get processed email details
        print("6. Fetching processed email details...")
        processed_email = await client.get_email(email1['id'])
        print(f"   Category: {processed_email['category']}")
        print(f"   Confidence: {processed_email['confidence_score']:.2f}")
        print(f"   Sentiment: {processed_email['sentiment']}")
        print(f"   Auto-responded: {processed_email['is_auto_responded']}")
        print(f"   Needs escalation: {processed_email['needs_escalation']}")
        print()
        
        # 7. Get all emails
        print("7. Fetching all emails...")
        all_emails = await client.get_emails(limit=5)
        print(f"   Total emails: {len(all_emails)}")
        print()
        
        # 8. Get emails by category
        print("8. Fetching billing emails...")
        billing_emails = await client.get_emails(category="billing", limit=5)
        print(f"   Billing emails: {len(billing_emails)}")
        print()
        
        # 9. Create a manual ticket
        print("9. Creating manual ticket...")
        ticket = await client.create_ticket(
            title="Need help with API integration",
            description="We are trying to integrate your API but getting authentication errors.",
            category="technical",
            priority="high"
        )
        print(f"   Ticket ID: {ticket['ticket_id']}")
        print(f"   Status: {ticket['status']}")
        print()
        
        # 10. Escalate urgent email to ticket
        print("10. Escalating urgent email to ticket...")
        try:
            escalated_ticket = await client.escalate_email("demo-urgent-001")
            print(f"    Ticket ID: {escalated_ticket['ticket_id']}")
            print(f"    Priority: {escalated_ticket['priority']}")
            print()
        except Exception as e:
            print(f"    Could not escalate: {e}")
            print()
        
        # 11. Get all tickets
        print("11. Fetching all tickets...")
        all_tickets = await client.get_tickets(limit=5)
        print(f"    Total tickets: {len(all_tickets)}")
        print()
        
        # 12. Update ticket status
        if ticket:
            print("12. Updating ticket status...")
            updated_ticket = await client.update_ticket(
                ticket['ticket_id'],
                status="in_progress",
                priority="urgent"
            )
            print(f"    New status: {updated_ticket['status']}")
            print(f"    New priority: {updated_ticket['priority']}")
            print()
        
        # 13. Get system statistics
        print("13. Fetching system statistics...")
        stats = await client.get_system_stats()
        print(f"    Total emails processed: {stats['total_emails_processed']}")
        print(f"    Auto-responses: {stats['total_auto_responses']}")
        print(f"    Success rate: {stats['auto_response_success_rate']}%")
        print(f"    Escalated tickets: {stats['total_escalated_tickets']}")
        print()
        
        # 14. Get queue statistics
        print("14. Fetching queue statistics...")
        queue_stats = await client.get_queue_stats()
        print(f"    Queued: {queue_stats['queued']}")
        print(f"    Processing: {queue_stats['processing']}")
        print(f"    Failed: {queue_stats['failed']}")
        print()
        
        print("=" * 60)
        print("Demo completed successfully!")
        print("=" * 60)
        
    except Exception as e:
        print(f"\nError during demo: {e}")
        import traceback
        traceback.print_exc()
    
    finally:
        await client.close()


if __name__ == "__main__":
    print("\nMake sure the API server is running on http://localhost:8000")
    print("Start it with: python main.py\n")
    
    asyncio.run(demo())
