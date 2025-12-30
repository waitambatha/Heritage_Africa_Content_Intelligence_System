# Heritage Africa Content Intelligence System
# COMPREHENSIVE CUSTOMER CONTEXT INTEGRATION GUIDE
## Version 1.0 | December 13, 2025
## Connecting All the Pieces: Redis, PostgreSQL, DynamoDB, GHL, and Quizzes

---

# EXECUTIVE SUMMARY

This guide consolidates three interconnected specifications into a single implementation roadmap:

1. **Redis API Layer Specification** (from December 12 chat) - Handles ephemeral state: current conversation sessions, response caching, rate limiting, distributed locking

2. **Document 27: CustomerProfileService** (created December 13) - Assembles unified customer profiles from PostgreSQL + DynamoDB for personalization

3. **Document 28: Data Ingest Layer** (created December 13) - Pipelines that populate customer_profiles from GoHighLevel, Typeform quizzes, and booking systems

**The Core Problem We're Solving:** The system has the schema to STORE customer data (Document 02) and the code to RETRIEVE it (Document 19), but was missing the pipelines to POPULATE it. Without these pipelines, returning customers like Angela are treated as strangers.

**The Solution:** A three-layer customer context system where Redis handles the current conversation, PostgreSQL holds interaction history and profile data, and DynamoDB provides booking history. Data flows INTO PostgreSQL from GHL and Typeform via webhooks.

---

# WHAT EXISTS VS. WHAT'S MISSING

## Layer 1: Ephemeral State (Redis) - SPECIFICATION EXISTS, NEEDS IMPLEMENTATION

**Purpose:** What's happening RIGHT NOW in this conversation

| Component | Status | Specification |
|-----------|--------|---------------|
| Redis ElastiCache | ⚠️ EXISTS but not fully integrated | Document 22 |
| Session Management Endpoints | 📋 SPECIFIED, NOT IMPLEMENTED | Redis API Layer Spec |
| Response Cache Endpoints | 📋 SPECIFIED, NOT IMPLEMENTED | Redis API Layer Spec |
| Rate Limiting Endpoints | 📋 SPECIFIED, NOT IMPLEMENTED | Redis API Layer Spec |
| Distributed Locking Endpoints | 📋 SPECIFIED, NOT IMPLEMENTED | Redis API Layer Spec |
| Health/Monitoring Endpoints | 📋 SPECIFIED, NOT IMPLEMENTED | Redis API Layer Spec |

**Key Characteristics:**
- TTL: 3 hours (conversation expires after inactivity)
- Scope: Single conversation
- Data: Messages, context accumulated during conversation, locks

## Layer 2: Interaction History (PostgreSQL) - SCHEMA EXISTS, RETRIEVAL EXISTS, POPULATION PARTIAL

**Purpose:** Past conversations across all time, customer profile data

| Component | Status | Specification |
|-----------|--------|---------------|
| customer_profiles table | ✅ EXISTS | Document 02 |
| customer_interactions table | ✅ EXISTS | Document 02 |
| CustomerContextRetriever | ✅ EXISTS | Document 19 |
| Profile data population from conversations | ⚠️ PARTIAL | Needs verification |
| Profile data population from GHL | ❌ MISSING | Document 28 |
| Profile data population from Quizzes | ❌ MISSING | Document 28 |

**Key Characteristics:**
- Persistent (no expiration)
- Scope: All interactions with a customer
- Data: Persona, interests, concerns, trip intent, revealed situation

## Layer 3: Business Relationship (DynamoDB) - DATA EXISTS, INTEGRATION MISSING

**Purpose:** Booking history, financial relationship

| Component | Status | Specification |
|-----------|--------|---------------|
| WeTravel booking data | ✅ EXISTS in DynamoDB | Legacy |
| heritage_africa_bookings table | ❌ NEEDS CREATION | Document 27 |
| CustomerProfileService | ❌ NOT IMPLEMENTED | Document 27 |
| Integration with TravelAdvisorAgent | ❌ NOT IMPLEMENTED | Document 27 |

**Key Characteristics:**
- Persistent
- Scope: All bookings by a customer
- Data: Destinations, dates, party size, tier, satisfaction, preferences learned

---

# THE COMPLETE DATA FLOW

Here's how all three layers work together when Angela messages after 2 months:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     ANGELA SENDS A MESSAGE                                   │
│                    "Hi, I'm ready to book that Ghana trip"                  │
└─────────────────────────────────────┬───────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           N8N WORKFLOW BEGINS                                │
│                                                                              │
│   Step 1: Check/Create Session (Redis API Layer)                            │
│   POST /api/v1/sessions/by-conversation/{conversation_id}                   │
│   → No active session (she hasn't messaged in 2 months)                     │
│   → Create new session                                                       │
│                                                                              │
│   Step 2: Get Customer Profile (CustomerProfileService - Document 27)       │
│   POST /api/v1/customer/profile                                             │
│   {email: "angela@email.com"}                                               │
│                                                                              │
│   Returns:                                                                   │
│   {                                                                          │
│     "is_warm_lead": true,           ← From PostgreSQL (has conversations)   │
│     "total_conversations": 4,        ← From PostgreSQL                       │
│     "last_contact_date": "2025-10-15", ← From PostgreSQL                    │
│     "primary_persona": "heritage_seeker", ← From PostgreSQL (from quiz)     │
│     "identified_interests": ["ghana", "family_travel"],                     │
│     "intended_budget_range": "mid_range",                                   │
│     "revealed_situation": {                                                 │
│       "travel_party": "family_with_children",                               │
│       "heritage_connection": "ghana_akan"                                   │
│     },                                                                       │
│     "recent_questions": [            ← From PostgreSQL                       │
│       "Best time to visit Ghana with kids?",                                │
│       "Accommodations suitable for children?"                               │
│     ],                                                                       │
│     "total_bookings": 0,             ← From DynamoDB                        │
│     "is_past_traveler": false        ← From DynamoDB                        │
│   }                                                                          │
│                                                                              │
│   Step 3: Build Customer Context Section                                    │
│   → "CUSTOMER CONTEXT:                                                      │
│      This is a returning prospect who has engaged with Heritage Africa      │
│      before but hasn't yet booked a trip.                                   │
│                                                                              │
│      ENGAGEMENT HISTORY:                                                     │
│      - Total conversations: 4                                               │
│      - Last contact: about 2 months ago                                     │
│      - Topics discussed: Ghana Heritage, Family Travel                      │
│      - Interested in: Ghana                                                 │
│      - Budget range: mid_range                                              │
│      - Traveling with: family with children                                 │
│      - Heritage connection: Ghana/Akan                                      │
│                                                                              │
│      RECENT QUESTIONS FROM PAST CONVERSATIONS:                              │
│      - 'Best time to visit Ghana with kids?'                                │
│      - 'Accommodations suitable for children?'                              │
│                                                                              │
│      RECOMMENDED APPROACH:                                                  │
│      - Acknowledge their return warmly                                      │
│      - Reference previous interest naturally                                │
│      - Ask if their plans or timeline have changed"                         │
│                                                                              │
│   Step 4: Call TravelAdvisorAgent with Full Context                         │
│   System prompt includes customer context section                           │
│                                                                              │
└─────────────────────────────────────┬───────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                     TRAVELADVISORAGENT RESPONSE                             │
│                                                                              │
│   "Welcome back, Angela! It's wonderful to hear from you again.             │
│                                                                              │
│   I remember you were interested in visiting Ghana with your family—        │
│   have you settled on your timing for the trip? Last time we spoke,         │
│   you were asking about the best time to visit with children.               │
│                                                                              │
│   The good news is that Ghana is excellent for family travel year-round,    │
│   though December-February tends to be most comfortable for kids.           │
│   And we have several family-friendly accommodations in Accra and           │
│   Cape Coast that I'd love to tell you about.                               │
│                                                                              │
│   What dates are you considering for your heritage journey?"                │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Without Documents 27 and 28, the response would have been:**

"Hello! Thank you for reaching out to Heritage Africa. I'd be happy to help you with a Ghana trip. Could you tell me a bit about what you're looking for?"

This treats Angela like a complete stranger, forcing her to repeat everything she's already shared.

---

# STEP-BY-STEP IMPLEMENTATION GUIDE

## Phase 1: Redis API Layer Implementation (Priority: CRITICAL)
**Timeline: December 14-16**
**Owner: Silah**

The Redis API Layer from the other chat provides the foundation for session management. This must work before anything else.

### Step 1.1: Verify ElastiCache Connectivity

```bash
# From your EC2 instance, test Redis connection
redis-cli -h your-elasticache-endpoint.cache.amazonaws.com -p 6379 ping
# Should return: PONG
```

### Step 1.2: Implement RedisManager Class

Create the base Redis manager that all other services will use:

```python
# services/redis_manager.py

import redis
import os
import logging
from typing import Optional

logger = logging.getLogger(__name__)

class RedisManager:
    """
    Singleton Redis connection manager.
    
    All Redis operations go through this class to ensure
    connection pooling and consistent error handling.
    """
    
    _instance: Optional['RedisManager'] = None
    _client: Optional[redis.Redis] = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._client is None:
            self._connect()
    
    def _connect(self):
        """Establish Redis connection with pooling."""
        redis_host = os.getenv('REDIS_HOST', 'localhost')
        redis_port = int(os.getenv('REDIS_PORT', 6379))
        redis_password = os.getenv('REDIS_PASSWORD', None)
        
        # Connection pool for efficiency
        pool = redis.ConnectionPool(
            host=redis_host,
            port=redis_port,
            password=redis_password,
            max_connections=20,
            decode_responses=True,  # Return strings, not bytes
            socket_timeout=5,
            socket_connect_timeout=5,
            retry_on_timeout=True
        )
        
        self._client = redis.Redis(connection_pool=pool)
        
        # Test connection
        try:
            self._client.ping()
            logger.info(f"Connected to Redis at {redis_host}:{redis_port}")
        except redis.ConnectionError as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise
    
    @property
    def client(self) -> redis.Redis:
        """Get the Redis client instance."""
        return self._client
    
    def health_check(self) -> bool:
        """Check if Redis is responsive."""
        try:
            return self._client.ping()
        except:
            return False
```

### Step 1.3: Implement Session Manager

This is specified in the Redis API Layer document. Implement it:

```python
# services/session_manager.py

import json
import uuid
from datetime import datetime
from typing import Dict, Any, Optional, List
from services.redis_manager import RedisManager
import logging

logger = logging.getLogger(__name__)

class SessionManager:
    """
    Manages conversation sessions in Redis.
    
    Sessions store:
    - Conversation history (messages in current conversation)
    - Context accumulated during conversation
    - Metadata (channel, customer_id, timestamps)
    
    Sessions expire after 3 hours of inactivity (sliding TTL).
    """
    
    DEFAULT_TTL = 10800  # 3 hours in seconds
    MAX_HISTORY_LENGTH = 50  # Keep last 50 messages
    
    def __init__(self):
        self.redis = RedisManager().client
        self.key_prefix = "session:"
        self.conversation_index_prefix = "conv_to_session:"
    
    def create_session(
        self,
        conversation_id: str,
        channel: str,
        customer_id: Optional[str] = None,
        initial_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Create a new session for a conversation."""
        
        session_id = f"sess_{uuid.uuid4().hex[:12]}"
        now = datetime.utcnow().isoformat() + "Z"
        
        session_data = {
            "session_id": session_id,
            "conversation_id": conversation_id,
            "channel": channel,
            "customer_id": customer_id,
            "created_at": now,
            "last_activity": now,
            "context": initial_context or {},
            "conversation_history": []
        }
        
        # Store session
        session_key = f"{self.key_prefix}{session_id}"
        self.redis.setex(
            session_key,
            self.DEFAULT_TTL,
            json.dumps(session_data)
        )
        
        # Create conversation_id -> session_id index
        conv_key = f"{self.conversation_index_prefix}{conversation_id}"
        self.redis.setex(conv_key, self.DEFAULT_TTL, session_id)
        
        logger.info(f"Created session {session_id} for conversation {conversation_id}")
        
        return {
            "session_id": session_id,
            "conversation_id": conversation_id,
            "created_at": now,
            "expires_at": self._calculate_expiry(self.DEFAULT_TTL),
            "ttl_seconds": self.DEFAULT_TTL
        }
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a session by ID. Extends TTL on access."""
        
        session_key = f"{self.key_prefix}{session_id}"
        data = self.redis.get(session_key)
        
        if not data:
            return None
        
        # Extend TTL (sliding expiration)
        self.redis.expire(session_key, self.DEFAULT_TTL)
        
        session = json.loads(data)
        
        # Also extend the conversation index TTL
        conv_key = f"{self.conversation_index_prefix}{session['conversation_id']}"
        self.redis.expire(conv_key, self.DEFAULT_TTL)
        
        return session
    
    def get_session_by_conversation(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """Find session by conversation ID."""
        
        conv_key = f"{self.conversation_index_prefix}{conversation_id}"
        session_id = self.redis.get(conv_key)
        
        if not session_id:
            return None
        
        return self.get_session(session_id)
    
    def update_context(
        self,
        session_id: str,
        context_updates: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Merge new context into existing session context."""
        
        session = self.get_session(session_id)
        if not session:
            return None
        
        # Merge context
        session['context'].update(context_updates)
        session['last_activity'] = datetime.utcnow().isoformat() + "Z"
        
        # Save back
        session_key = f"{self.key_prefix}{session_id}"
        self.redis.setex(
            session_key,
            self.DEFAULT_TTL,
            json.dumps(session)
        )
        
        return session
    
    def add_message(
        self,
        session_id: str,
        role: str,
        content: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Optional[Dict[str, Any]]:
        """Add a message to the conversation history."""
        
        session = self.get_session(session_id)
        if not session:
            return None
        
        message = {
            "role": role,
            "content": content,
            "timestamp": datetime.utcnow().isoformat() + "Z",
            "metadata": metadata or {}
        }
        
        session['conversation_history'].append(message)
        
        # Trim to max length
        if len(session['conversation_history']) > self.MAX_HISTORY_LENGTH:
            session['conversation_history'] = session['conversation_history'][-self.MAX_HISTORY_LENGTH:]
        
        session['last_activity'] = datetime.utcnow().isoformat() + "Z"
        
        # Update message count in context
        session['context']['message_count'] = len(session['conversation_history'])
        
        # Save back
        session_key = f"{self.key_prefix}{session_id}"
        self.redis.setex(
            session_key,
            self.DEFAULT_TTL,
            json.dumps(session)
        )
        
        return {
            "message_index": len(session['conversation_history']) - 1,
            "timestamp": message['timestamp'],
            "history_length": len(session['conversation_history'])
        }
    
    def delete_session(self, session_id: str) -> bool:
        """Explicitly end a session."""
        
        session = self.get_session(session_id)
        if not session:
            return False
        
        session_key = f"{self.key_prefix}{session_id}"
        conv_key = f"{self.conversation_index_prefix}{session['conversation_id']}"
        
        self.redis.delete(session_key, conv_key)
        
        logger.info(f"Deleted session {session_id}")
        return True
    
    def get_ttl(self, session_id: str) -> int:
        """Get remaining TTL for a session."""
        session_key = f"{self.key_prefix}{session_id}"
        return self.redis.ttl(session_key)
    
    def _calculate_expiry(self, ttl_seconds: int) -> str:
        """Calculate expiry timestamp."""
        from datetime import timedelta
        expiry = datetime.utcnow() + timedelta(seconds=ttl_seconds)
        return expiry.isoformat() + "Z"
```

### Step 1.4: Implement Flask Endpoints

Implement all 14 endpoints from the Redis API Layer Specification. The code is already provided in that document—copy it into your Flask application.

### Step 1.5: Test Redis API Layer

```bash
# Health check
curl http://localhost:5000/health

# Create session
curl -X POST http://localhost:5000/api/v1/sessions \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your_api_key" \
  -d '{"conversation_id": "test_123", "channel": "whatsapp"}'

# Get session
curl http://localhost:5000/api/v1/sessions/sess_abc123 \
  -H "X-API-Key: your_api_key"
```

---

## Phase 2: DynamoDB Booking Table Setup (Priority: HIGH)
**Timeline: December 14-15**
**Owner: Silah**

### Step 2.1: Create the DynamoDB Table

```bash
# Using AWS CLI
aws dynamodb create-table \
    --table-name heritage_africa_bookings \
    --attribute-definitions \
        AttributeName=customer_id,AttributeType=S \
        AttributeName=booking_id,AttributeType=S \
        AttributeName=email,AttributeType=S \
        AttributeName=phone,AttributeType=S \
    --key-schema \
        AttributeName=customer_id,KeyType=HASH \
        AttributeName=booking_id,KeyType=RANGE \
    --global-secondary-indexes \
        "[
            {
                \"IndexName\": \"email-index\",
                \"KeySchema\": [{\"AttributeName\":\"email\",\"KeyType\":\"HASH\"},{\"AttributeName\":\"booking_id\",\"KeyType\":\"RANGE\"}],
                \"Projection\": {\"ProjectionType\":\"ALL\"}
            },
            {
                \"IndexName\": \"phone-index\",
                \"KeySchema\": [{\"AttributeName\":\"phone\",\"KeyType\":\"HASH\"},{\"AttributeName\":\"booking_id\",\"KeyType\":\"RANGE\"}],
                \"Projection\": {\"ProjectionType\":\"ALL\"}
            }
        ]" \
    --billing-mode PAY_PER_REQUEST \
    --region us-east-1
```

### Step 2.2: Migrate WeTravel Data

Run the migration script from Document 27 (adjust field mappings for your actual WeTravel data structure):

```bash
# First, dry run to see what would be migrated
python scripts/migrate_wetravel_data.py \
    --source your_wetravel_table_name \
    --target heritage_africa_bookings

# Then execute
python scripts/migrate_wetravel_data.py \
    --source your_wetravel_table_name \
    --target heritage_africa_bookings \
    --execute
```

### Step 2.3: Verify Migration

```python
import boto3

dynamodb = boto3.resource('dynamodb')
table = dynamodb.Table('heritage_africa_bookings')

# Count items
response = table.scan(Select='COUNT')
print(f"Total bookings migrated: {response['Count']}")

# Sample a few records
response = table.scan(Limit=5)
for item in response['Items']:
    print(f"Booking: {item['booking_id']} - {item['destination_country']} - {item['customer_name']}")
```

---

## Phase 3: CustomerProfileService Implementation (Priority: HIGH)
**Timeline: December 15-16**
**Owner: Eric**

### Step 3.1: Install Dependencies

```bash
pip install boto3 asyncpg aiohttp --break-system-packages
```

### Step 3.2: Implement CustomerProfileService

Copy the complete implementation from Document 27 into `services/customer_profile_service.py`. The key classes are:

- `BookingRecord` - Represents a single booking from DynamoDB
- `UnifiedCustomerProfile` - The complete 360-degree customer view
- `CustomerProfileService` - Assembles profiles from all sources

### Step 3.3: Implement the Flask Endpoint

```python
# routes/customer_profile.py

from flask import Blueprint, request, jsonify
from services.customer_profile_service import CustomerProfileService
from config.api_keys import require_api_key

profile_bp = Blueprint('profile', __name__, url_prefix='/api/v1/customer')

@profile_bp.route('/profile', methods=['POST'])
@require_api_key
async def get_customer_profile():
    """Get unified customer profile for personalization."""
    
    data = request.get_json()
    
    profile = await profile_service.get_unified_profile(
        customer_id=data.get('customer_id'),
        email=data.get('email'),
        phone=data.get('phone')
    )
    
    context_section = build_customer_context_section(profile)
    
    return jsonify({
        "success": True,
        "data": {
            "profile": profile.to_dict(),
            "context_section": context_section,
            "customer_segment": _determine_segment(profile)
        }
    }), 200
```

### Step 3.4: Integrate with TravelAdvisorAgent

Update the N8N workflow to call the customer profile endpoint before calling the AI:

```javascript
// N8N HTTP Request Node: "Get Customer Profile"
{
    "method": "POST",
    "url": "{{$env.API_BASE_URL}}/api/v1/customer/profile",
    "headers": {
        "Content-Type": "application/json",
        "X-API-Key": "{{$env.N8N_API_KEY}}"
    },
    "body": {
        "email": "={{$json.customer_email}}",
        "phone": "={{$json.customer_phone}}"
    }
}
```

Then include `context_section` in the TravelAdvisorAgent system prompt.

### Step 3.5: Test CustomerProfileService

```bash
# Test with a known customer email
curl -X POST http://localhost:5000/api/v1/customer/profile \
  -H "Content-Type: application/json" \
  -H "X-API-Key: your_api_key" \
  -d '{"email": "test@example.com"}'
```

---

## Phase 4: Data Ingest Layer Implementation (Priority: HIGH)
**Timeline: December 16-17**
**Owner: Eric + Robert**

### Step 4.1: Create Configuration Files

Create the field mapping configurations. These can be updated without code changes as your GHL fields and quiz questions evolve.

```yaml
# config/ghl_field_mapping.yaml

version: "1.0"
last_updated: "2025-12-13"

standard_fields:
  firstName: first_name
  lastName: last_name
  email: email
  phone: phone
  dateAdded: first_interaction_at
  tags: ghl_tags

custom_fields:
  # Add your actual GHL custom field IDs here
  # Format: ghl_field_id: {target: column_name, transform: transform_name}
  interested_destination:
    target: intended_destinations
    transform: split_comma_to_array
  travel_timeline:
    target: intended_travel_dates
    transform: none
  budget_range:
    target: intended_budget_range
    transform: none

tag_to_persona:
  - tags: ["heritage", "diaspora", "roots"]
    persona: "heritage_seeker"
  - tags: ["safari", "wildlife", "luxury"]
    persona: "safari_enthusiast"
  - tags: ["family", "kids"]
    persona: "family_traveler"

tag_to_interests:
  heritage: "ancestral_connection"
  safari: "wildlife_viewing"
  luxury: "premium_experiences"
  culture: "cultural_immersion"
```

```yaml
# config/quiz_mapping.yaml

version: "1.0"
last_updated: "2025-12-13"

quizzes:
  heritage_discovery_quiz:
    typeform_id: "YOUR_TYPEFORM_FORM_ID"  # Replace with actual ID
    
    questions:
      - question_ref: "travel_motivation"
        field_target: "primary_persona"
        answer_mapping:
          "Connect with ancestral roots": "heritage_seeker"
          "Experience African wildlife": "safari_enthusiast"
          # Add more mappings as you finalize quiz
      
      # Add more question mappings as quiz is finalized
```

### Step 4.2: Implement GHL Webhook

Copy the implementation from Document 28 into `routes/webhooks/ghl_webhook.py`.

### Step 4.3: Configure GHL to Send Webhooks

In GoHighLevel:
1. Go to Automation → Workflows
2. Create a new workflow
3. Add trigger: "Contact Created" or "Contact Updated"
4. Add action: "Webhook"
5. Set URL: `https://your-api.heritageafrica.com/api/webhooks/ghl`
6. Set method: POST
7. Enable the workflow

### Step 4.4: Implement Quiz Webhook

Copy the implementation from Document 28 into `routes/webhooks/quiz_webhook.py`.

### Step 4.5: Configure Typeform Webhook

In Typeform:
1. Open your quiz form
2. Go to Connect → Webhooks
3. Add webhook URL: `https://your-api.heritageafrica.com/api/webhooks/quiz`
4. Enable the webhook

### Step 4.6: Implement ProfileBuilder Service

Copy from Document 28 into `services/profile_builder.py`.

---

## Phase 5: Integration Testing (Priority: CRITICAL)
**Timeline: December 17-18**
**Owner: Eric + Silah**

### Test Scenario 1: New Customer Flow

```
1. Create a new contact in GHL with email "test_new@example.com"
2. Verify GHL webhook fires
3. Verify customer_profiles row created in PostgreSQL
4. Send a test message through the system
5. Verify TravelAdvisorAgent receives context showing "new customer"
```

### Test Scenario 2: Returning Prospect (Angela Scenario)

```
1. Create a contact in GHL: angela@example.com
2. Add tags: "heritage", "family"
3. Verify profile created with persona and interests
4. Manually add some conversation history to customer_interactions
5. Wait a simulated "2 months" (or just run the test)
6. Send a new message as Angela
7. Verify TravelAdvisorAgent receives full context:
   - is_warm_lead: true
   - total_conversations: correct count
   - primary_persona: heritage_seeker
   - identified_interests: includes family_travel
```

### Test Scenario 3: Past Traveler

```
1. Insert a test booking into heritage_africa_bookings DynamoDB table
2. Ensure email matches a customer_profiles record
3. Call /api/v1/customer/profile with that email
4. Verify response includes:
   - is_past_traveler: true
   - total_bookings: 1
   - destinations_visited: includes the booked destination
```

### Test Scenario 4: Quiz Completion

```
1. Submit a test quiz response via Typeform (or mock the webhook)
2. Verify quiz webhook fires
3. Verify customer_profiles updated with:
   - quiz_completed: true
   - primary_persona: derived from answers
   - identified_interests: derived from answers
   - identified_concerns: derived from answers
```

---

## Phase 6: N8N Workflow Updates (Priority: HIGH)
**Timeline: December 18-19**
**Owner: Silah**

Update the main concierge workflow to include customer profile retrieval:

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     UPDATED N8N WORKFLOW                                     │
│                                                                              │
│   1. Receive Message (Webhook)                                               │
│      ↓                                                                       │
│   2. Acquire Session Lock (Redis API - NEW)                                  │
│      POST /api/v1/locks/acquire                                              │
│      ↓                                                                       │
│   3. Get or Create Session (Redis API)                                       │
│      GET /api/v1/sessions/by-conversation/{id}                               │
│      or POST /api/v1/sessions                                                │
│      ↓                                                                       │
│   4. Get Customer Profile (CustomerProfileService - NEW)                     │
│      POST /api/v1/customer/profile                                           │
│      ↓                                                                       │
│   5. Check Response Cache (Redis API)                                        │
│      POST /api/v1/cache/check                                                │
│      ↓                                                                       │
│   6. [If cache miss] Call EvaluationAgent                                    │
│      ↓                                                                       │
│   7. [If cache miss] Call TravelAdvisorAgent                                 │
│      Include customer_context_section in system prompt                       │
│      ↓                                                                       │
│   8. Add Message to Session History (Redis API)                              │
│      POST /api/v1/sessions/{id}/messages (user message)                      │
│      POST /api/v1/sessions/{id}/messages (assistant response)                │
│      ↓                                                                       │
│   9. Update Session Context (Redis API)                                      │
│      PATCH /api/v1/sessions/{id}/context                                     │
│      ↓                                                                       │
│   10. [If high confidence] Store in Cache (Redis API)                        │
│       POST /api/v1/cache/store                                               │
│       ↓                                                                       │
│   11. Log Interaction to PostgreSQL (Existing)                               │
│       ↓                                                                       │
│   12. Release Session Lock (Redis API - NEW)                                 │
│       POST /api/v1/locks/release                                             │
│       ↓                                                                       │
│   13. Send Response to Channel                                               │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

# VERIFICATION CHECKLIST

## Before January 6 Launch

### Redis API Layer
- [ ] ElastiCache accessible from EC2
- [ ] RedisManager connects successfully
- [ ] Session create/get/update/delete working
- [ ] Cache check/store/invalidate working
- [ ] Rate limiting working
- [ ] Lock acquire/release working
- [ ] Health endpoint returns 200
- [ ] N8N can call all endpoints

### CustomerProfileService (Document 27)
- [ ] DynamoDB heritage_africa_bookings table created
- [ ] WeTravel data migrated
- [ ] CustomerProfileService queries PostgreSQL correctly
- [ ] CustomerProfileService queries DynamoDB correctly
- [ ] Profile caching in Redis working
- [ ] /api/v1/customer/profile endpoint working
- [ ] build_customer_context_section() produces correct output
- [ ] TravelAdvisorAgent receives and uses customer context

### Data Ingest Layer (Document 28)
- [ ] GHL webhook endpoint deployed
- [ ] GHL workflow configured and sending events
- [ ] Profile created/updated on GHL contact events
- [ ] Quiz webhook endpoint deployed (can be disabled until quiz ready)
- [ ] ProfileBuilder service working
- [ ] Cache invalidation on profile update working

### Integration
- [ ] New customer flow tested end-to-end
- [ ] Returning prospect flow tested (Angela scenario)
- [ ] Past traveler flow tested
- [ ] N8N workflow updated and tested

---

# DOCUMENT DEPENDENCIES

```
Document 02 (Database Schema)
    └── customer_profiles table definition
    └── customer_interactions table definition
            │
            ▼
Document 19 (Conversation Memory Retrieval)
    └── CustomerContextRetriever (exists but needs data)
            │
            ├───────────────────────────────────────┐
            │                                       │
            ▼                                       ▼
Redis API Layer Specification          Document 27 (CustomerProfileService)
    └── Session management                  └── Combines PostgreSQL + DynamoDB
    └── Cache operations                    └── Builds unified profile
    └── Rate limiting                       └── Formats context for agents
    └── Distributed locking                         │
            │                                       │
            │                                       ▼
            │                           Document 28 (Data Ingest Layer)
            │                               └── GHL webhook
            │                               └── Quiz webhook
            │                               └── ProfileBuilder
            │                                       │
            └───────────────────────────────────────┘
                                │
                                ▼
                    TravelAdvisorAgent (Document 05)
                        └── Receives full customer context
                        └── Generates personalized responses
```

---

# TIMELINE SUMMARY

| Date | Phase | Owner | Deliverables |
|------|-------|-------|--------------|
| Dec 14 | Phase 1 Start | Silah | Redis connectivity verified |
| Dec 14-15 | Phase 2 | Silah | DynamoDB table created, WeTravel migrated |
| Dec 15-16 | Phase 1 Complete | Silah | All Redis API endpoints working |
| Dec 15-16 | Phase 3 | Eric | CustomerProfileService implemented |
| Dec 16-17 | Phase 4 | Eric + Robert | Data ingest layer implemented |
| Dec 17-18 | Phase 5 | Eric + Silah | Integration testing complete |
| Dec 18-19 | Phase 6 | Silah | N8N workflow updated |
| Dec 20 | Final Testing | All | End-to-end verification |
| Dec 23 | Code Freeze | All | All code complete |
| Jan 6 | Launch | All | System live |

---

# SUMMARY

**What we had:**
- Database schema with rich customer profile fields (Document 02)
- Code to retrieve customer context (Document 19)
- Redis available but not fully integrated (Document 22)

**What was missing:**
- Redis API Layer for session management (now specified)
- CustomerProfileService to combine PostgreSQL + DynamoDB (now Document 27)
- Data ingest pipelines from GHL and Typeform (now Document 28)
- Integration of booking history into customer context

**What we now have:**
- Complete specification for all three layers of customer context
- Configuration-driven field mappings (evolves with your GHL/quiz changes)
- Clear implementation sequence with owner assignments
- Test scenarios to verify everything works

**The result:**
When Angela messages after 2 months, the system will:
1. Create a new Redis session (her old one expired)
2. Pull her profile from PostgreSQL (persona, interests, past conversations)
3. Pull her booking history from DynamoDB (none yet, but ready)
4. Format everything for TravelAdvisorAgent
5. Generate a response that acknowledges her history and picks up where she left off

This is the personalized concierge experience you envisioned.

---

*Document created: December 13, 2025*
*Version: 1.0*
*Author: Claude (Opus 4.5)*
*Purpose: Comprehensive integration guide for customer context system*
