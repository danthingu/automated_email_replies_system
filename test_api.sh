#!/bin/bash

# Test script for Automated Email Support System API
# Usage: ./test_api.sh

BASE_URL="http://localhost:8000"

echo "==================================="
echo "Testing Automated Email Support API"
echo "==================================="
echo ""

# Colors for output
GREEN='\033[0;32m'
RED='\033[0;31m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Test 1: Health Check
echo -e "${BLUE}Test 1: Health Check${NC}"
curl -s "${BASE_URL}/health" | jq '.'
echo ""
echo ""

# Test 2: Ingest Email - Billing Issue
echo -e "${BLUE}Test 2: Ingest Email (Billing)${NC}"
RESPONSE=$(curl -s -X POST "${BASE_URL}/api/incoming-emails/ingest" \
  -H "Content-Type: application/json" \
  -d '{
    "email_id": "test-billing-001",
    "sender": "customer@example.com",
    "recipient": "support@company.com",
    "subject": "Double charged for subscription",
    "body": "I was charged twice for my monthly subscription. Please refund the duplicate charge."
  }')
echo "$RESPONSE" | jq '.'
EMAIL_ID_1=$(echo "$RESPONSE" | jq -r '.id')
echo ""
echo ""

# Test 3: Ingest Email - Technical Issue
echo -e "${BLUE}Test 3: Ingest Email (Technical)${NC}"
RESPONSE=$(curl -s -X POST "${BASE_URL}/api/incoming-emails/ingest" \
  -H "Content-Type: application/json" \
  -d '{
    "email_id": "test-tech-001",
    "sender": "user@test.com",
    "recipient": "support@company.com",
    "subject": "Cannot login to my account",
    "body": "I am getting an error message when trying to log in. It says my password is incorrect but I know it is right."
  }')
echo "$RESPONSE" | jq '.'
EMAIL_ID_2=$(echo "$RESPONSE" | jq -r '.id')
echo ""
echo ""

# Test 4: Ingest Email - Urgent Complaint
echo -e "${BLUE}Test 4: Ingest Email (Urgent Complaint)${NC}"
RESPONSE=$(curl -s -X POST "${BASE_URL}/api/incoming-emails/ingest" \
  -H "Content-Type: application/json" \
  -d '{
    "email_id": "test-urgent-001",
    "sender": "angry@customer.com",
    "recipient": "support@company.com",
    "subject": "URGENT: Service completely broken!",
    "body": "This is unacceptable! Your service has been down for 3 hours and I am losing business. I need immediate assistance!"
  }')
echo "$RESPONSE" | jq '.'
EMAIL_ID_3=$(echo "$RESPONSE" | jq -r '.id')
echo ""
echo ""

# Wait for processing
echo -e "${BLUE}Waiting 3 seconds for processing...${NC}"
sleep 3
echo ""

# Test 5: Get All Emails
echo -e "${BLUE}Test 5: Get All Emails${NC}"
curl -s "${BASE_URL}/api/emails?limit=10" | jq '.'
echo ""
echo ""

# Test 6: Get Specific Email
echo -e "${BLUE}Test 6: Get Email Details${NC}"
curl -s "${BASE_URL}/api/emails/${EMAIL_ID_1}" | jq '.'
echo ""
echo ""

# Test 7: Process Email (if not auto-processed)
echo -e "${BLUE}Test 7: Manually Process Email${NC}"
curl -s -X POST "${BASE_URL}/api/emails/${EMAIL_ID_2}/process" | jq '.'
echo ""
echo ""

# Test 8: Get Queue Stats
echo -e "${BLUE}Test 8: Queue Statistics${NC}"
curl -s "${BASE_URL}/api/analytics/queue" | jq '.'
echo ""
echo ""

# Test 9: Create Manual Ticket
echo -e "${BLUE}Test 9: Create Manual Ticket${NC}"
RESPONSE=$(curl -s -X POST "${BASE_URL}/api/tickets" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Manual ticket for testing",
    "description": "This is a manually created ticket for testing purposes",
    "category": "general",
    "priority": "medium"
  }')
echo "$RESPONSE" | jq '.'
TICKET_ID=$(echo "$RESPONSE" | jq -r '.ticket_id')
echo ""
echo ""

# Test 10: Get All Tickets
echo -e "${BLUE}Test 10: Get All Tickets${NC}"
curl -s "${BASE_URL}/api/tickets?limit=10" | jq '.'
echo ""
echo ""

# Test 11: Update Ticket
if [ ! -z "$TICKET_ID" ] && [ "$TICKET_ID" != "null" ]; then
  echo -e "${BLUE}Test 11: Update Ticket Status${NC}"
  curl -s -X PATCH "${BASE_URL}/api/tickets/${TICKET_ID}" \
    -H "Content-Type: application/json" \
    -d '{
      "status": "in_progress",
      "priority": "high"
    }' | jq '.'
  echo ""
  echo ""
fi

# Test 12: Escalate Email to Ticket
echo -e "${BLUE}Test 12: Escalate Email to Ticket${NC}"
curl -s -X POST "${BASE_URL}/api/tickets/escalate" \
  -H "Content-Type: application/json" \
  -d "{
    \"ticket_id\": \"test-urgent-001\"
  }" | jq '.'
echo ""
echo ""

# Test 13: Get System Stats
echo -e "${BLUE}Test 13: System Statistics${NC}"
curl -s "${BASE_URL}/api/analytics/stats" | jq '.'
echo ""
echo ""

# Test 14: Get Filtered Emails (by category)
echo -e "${BLUE}Test 14: Get Emails by Category (billing)${NC}"
curl -s "${BASE_URL}/api/emails?category=billing" | jq '.'
echo ""
echo ""

# Test 15: Get Filtered Tickets (by status)
echo -e "${BLUE}Test 15: Get Tickets by Status (open)${NC}"
curl -s "${BASE_URL}/api/tickets?status=open" | jq '.'
echo ""
echo ""

echo -e "${GREEN}==================================="
echo "All tests completed!"
echo "===================================${NC}"
