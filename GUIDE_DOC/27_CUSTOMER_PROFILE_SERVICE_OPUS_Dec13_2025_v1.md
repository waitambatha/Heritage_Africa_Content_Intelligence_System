# Heritage Africa Content Intelligence System
# 27: CUSTOMER PROFILE SERVICE SPECIFICATION
## Version 1.0 | December 13, 2025
## Integrates DynamoDB Booking Data with Concierge Personalization

---

# DOCUMENT PURPOSE

This document specifies the CustomerProfileService, which assembles a complete customer profile by combining data from multiple sources:

1. **PostgreSQL** (customer_profiles table) - Interaction history, persona, interests, concerns
2. **DynamoDB** (heritage_africa_bookings table) - Booking history from WeTravel and future direct bookings
3. **Redis** (via Redis API Layer) - Current session context

The assembled profile is passed to TravelAdvisorAgent so responses reflect the full customer relationship, not just the current conversation.

**Priority:** HIGH - Implement before launch
**Time to implement:** 1-2 days
**Dependencies:** Redis API Layer operational, DynamoDB booking table exists

---

# WHY THIS MATTERS

Without this service, the concierge treats everyone like strangers. Consider two customers who both ask "I'm thinking about visiting Tanzania":

**Customer A (new lead):** No history. Response should be discovery-focused.

**Customer B (past client):** Booked Ghana heritage trip 8 months ago. Traveled with spouse. Chose luxury tier. Left 5-star review.

The response to Customer B should be fundamentally different:

"Welcome back! Since you and [spouse name] enjoyed the cultural immersion aspects of your Ghana trip, you might love the Maasai community experiences we offer in Tanzania. Given your preference for luxury accommodations, I'd recommend the Four Seasons Safari Lodge in the Serengeti."

This response is only possible if TravelAdvisorAgent has access to booking data from DynamoDB.

---

# ARCHITECTURE

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     Customer Message Arrives                                 │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│              Step 1: Session Lookup (Redis API Layer)                        │
│                                                                              │
│   GET /api/v1/sessions/by-conversation/{conversation_id}                     │
│   Returns: Current conversation history (last 3 hours)                       │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│              Step 2: Customer Profile Enrichment (THIS DOCUMENT)             │
│                                                                              │
│   CustomerProfileService.get_unified_profile(customer_id, email, phone)      │
│                                                                              │
│   A. Query PostgreSQL for:                                                   │
│      - Interaction history (past conversations)                              │
│      - Primary persona, revealed situation                                   │
│      - Identified interests and concerns                                     │
│      - Trip intent stage                                                     │
│                                                                              │
│   B. Query DynamoDB for:                                                     │
│      - Past bookings (destination, dates, party size, tier)                  │
│      - Upcoming bookings                                                     │
│      - Satisfaction ratings                                                  │
│      - Special requests and preferences                                      │
│                                                                              │
│   C. Check Redis cache (optional optimization):                              │
│      - If profile cached within 15 minutes, return cached version            │
│      - Otherwise, build fresh and cache                                      │
│                                                                              │
│   Returns: UnifiedCustomerProfile object                                     │
└─────────────────────────────────┬───────────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│              Step 3: Response Generation                                     │
│                                                                              │
│   TravelAdvisorAgent receives:                                               │
│   - Current message                                                          │
│   - Conversation history (from Redis)                                        │
│   - Customer profile (from CustomerProfileService)                           │
│                                                                              │
│   Response is personalized based on full customer context                    │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

# DYNAMODB BOOKING TABLE SCHEMA

This table mirrors your WeTravel booking data and will hold your own booking data once you transition away from WeTravel.

## Table: heritage_africa_bookings

```python
BOOKINGS_TABLE = {
    "TableName": "heritage_africa_bookings",
    "KeySchema": [
        {"AttributeName": "customer_id", "KeyType": "HASH"},   # Partition key
        {"AttributeName": "booking_id", "KeyType": "RANGE"}    # Sort key
    ],
    "AttributeDefinitions": [
        {"AttributeName": "customer_id", "AttributeType": "S"},
        {"AttributeName": "booking_id", "AttributeType": "S"},
        {"AttributeName": "email", "AttributeType": "S"},
        {"AttributeName": "phone", "AttributeType": "S"}
    ],
    "GlobalSecondaryIndexes": [
        {
            "IndexName": "email-index",
            "KeySchema": [
                {"AttributeName": "email", "KeyType": "HASH"},
                {"AttributeName": "booking_id", "KeyType": "RANGE"}
            ],
            "Projection": {"ProjectionType": "ALL"}
        },
        {
            "IndexName": "phone-index",
            "KeySchema": [
                {"AttributeName": "phone", "KeyType": "HASH"},
                {"AttributeName": "booking_id", "KeyType": "RANGE"}
            ],
            "Projection": {"ProjectionType": "ALL"}
        }
    ],
    "BillingMode": "PAY_PER_REQUEST"
}
```

## Booking Item Structure

```python
BOOKING_ITEM = {
    # Keys
    "customer_id": "string",           # UUID or external ID
    "booking_id": "string",            # Unique booking identifier
    
    # Customer identification (for GSI lookups)
    "email": "string",
    "phone": "string",
    "customer_name": "string",
    
    # Trip details
    "destination_country": "string",   # "Ghana", "Kenya", "Tanzania", etc.
    "destination_region": "string",    # "Accra", "Maasai Mara", etc.
    "trip_type": "string",             # "heritage", "safari", "combined"
    "trip_name": "string",             # "Ghana Heritage Journey", etc.
    
    # Dates
    "departure_date": "string",        # ISO format: "2025-03-15"
    "return_date": "string",           # ISO format: "2025-03-25"
    "booking_date": "string",          # When they booked
    
    # Party details
    "party_size": "number",
    "party_composition": "string",     # "solo", "couple", "family", "group"
    "party_details": {                 # Optional detailed breakdown
        "adults": "number",
        "children": "number",
        "children_ages": ["number"],
        "names": ["string"]
    },
    
    # Accommodation and tier
    "accommodation_tier": "string",    # "standard", "premium", "luxury"
    "accommodation_names": ["string"], # Specific lodges/hotels booked
    
    # Financial
    "total_value": "number",           # Total booking value in USD
    "currency": "string",              # Original currency if different
    "payment_status": "string",        # "pending", "partial", "paid", "refunded"
    "deposit_paid": "number",
    "balance_due": "number",
    "balance_due_date": "string",
    
    # Source and attribution
    "booking_source": "string",        # "wetravel", "direct", "referral", "agent"
    "referrer_code": "string",         # If referred
    "campaign_source": "string",       # UTM or campaign tracking
    "wetravel_booking_id": "string",   # Original WeTravel ID if migrated
    
    # Status
    "booking_status": "string",        # "confirmed", "pending", "cancelled", "completed"
    "trip_status": "string",           # "upcoming", "in_progress", "completed", "cancelled"
    
    # Post-trip feedback
    "satisfaction_rating": "number",   # 1-5 if they provided feedback
    "review_text": "string",           # Their review if provided
    "would_recommend": "boolean",
    "feedback_date": "string",
    
    # Special requests and notes
    "special_requests": ["string"],    # Dietary, mobility, interests
    "internal_notes": "string",        # Staff notes
    "customer_preferences_learned": {  # Preferences discovered during trip
        "preferred_activities": ["string"],
        "dietary_requirements": ["string"],
        "pace_preference": "string",
        "interests_expressed": ["string"]
    },
    
    # Timestamps
    "created_at": "string",
    "updated_at": "string"
}
```

---

# DATA STRUCTURES

## BookingRecord

```python
# services/customer_profile_service.py

from dataclasses import dataclass, asdict
from typing import Dict, Any, Optional, List
from datetime import datetime
import json

@dataclass
class BookingRecord:
    """A single booking from DynamoDB."""
    booking_id: str
    destination_country: str
    destination_region: Optional[str]
    trip_type: str                    # "heritage", "safari", "combined"
    trip_name: str
    departure_date: datetime
    return_date: datetime
    party_size: int
    party_composition: str            # "solo", "couple", "family", "group"
    accommodation_tier: str           # "standard", "premium", "luxury"
    total_value: float
    payment_status: str
    booking_status: str
    trip_status: str                  # "upcoming", "in_progress", "completed"
    booking_source: str
    satisfaction_rating: Optional[int]  # 1-5 if provided
    special_requests: List[str]
    preferences_learned: Dict[str, Any]
    
    @classmethod
    def from_dynamodb(cls, item: Dict[str, Any]) -> 'BookingRecord':
        """Create BookingRecord from DynamoDB item."""
        return cls(
            booking_id=item['booking_id'],
            destination_country=item.get('destination_country', ''),
            destination_region=item.get('destination_region'),
            trip_type=item.get('trip_type', 'unknown'),
            trip_name=item.get('trip_name', ''),
            departure_date=datetime.fromisoformat(item['departure_date']),
            return_date=datetime.fromisoformat(item['return_date']),
            party_size=int(item.get('party_size', 1)),
            party_composition=item.get('party_composition', 'unknown'),
            accommodation_tier=item.get('accommodation_tier', 'standard'),
            total_value=float(item.get('total_value', 0)),
            payment_status=item.get('payment_status', 'unknown'),
            booking_status=item.get('booking_status', 'unknown'),
            trip_status=item.get('trip_status', 'unknown'),
            booking_source=item.get('booking_source', 'unknown'),
            satisfaction_rating=item.get('satisfaction_rating'),
            special_requests=item.get('special_requests', []),
            preferences_learned=item.get('customer_preferences_learned', {})
        )
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        result = asdict(self)
        result['departure_date'] = self.departure_date.isoformat()
        result['return_date'] = self.return_date.isoformat()
        return result
```

## UnifiedCustomerProfile

```python
@dataclass
class UnifiedCustomerProfile:
    """
    Complete 360-degree view of a customer across all data sources.
    
    This is the object passed to TravelAdvisorAgent for personalization.
    """
    
    # === IDENTITY ===
    customer_id: str
    email: Optional[str]
    phone: Optional[str]
    name: Optional[str]
    
    # === CUSTOMER SEGMENT ===
    # These flags help the agent understand who they're talking to
    is_new_customer: bool              # No conversations, no bookings
    is_warm_lead: bool                 # Conversations but no bookings
    is_past_traveler: bool             # Has completed trips
    is_repeat_traveler: bool           # 2+ completed trips (VIP)
    has_upcoming_trip: bool            # Has future booking
    
    # === FROM POSTGRESQL (customer_profiles table) ===
    # Accumulated from past conversations
    primary_persona: Optional[str]
    secondary_personas: List[str]
    revealed_situation: Dict[str, Any]  # travel_party, heritage_connection, etc.
    identified_interests: List[str]
    identified_concerns: List[str]
    trip_intent_stage: Optional[str]    # exploring, considering, planning, ready_to_book
    intended_destinations: List[str]
    intended_travel_dates: Optional[str]
    intended_party_size: Optional[int]
    intended_budget_range: Optional[str]
    
    # === FROM POSTGRESQL (customer_interactions table) ===
    total_conversations: int
    last_contact_date: Optional[datetime]
    topics_discussed: List[str]
    recent_questions: List[str]         # Actual questions from past conversations
    
    # === FROM DYNAMODB (bookings) ===
    total_bookings: int
    total_lifetime_value: float
    destinations_visited: List[str]
    preferred_trip_type: Optional[str]  # Most common
    preferred_accommodation_tier: Optional[str]  # Most common
    average_party_size: float
    typical_trip_duration_days: float
    upcoming_bookings: List[BookingRecord]
    recent_completed_bookings: List[BookingRecord]  # Last 5
    
    # === DERIVED PREFERENCES ===
    # Patterns extracted from booking history
    preferences: Dict[str, Any]
    
    # === GHL/QUIZ DATA (when populated by Document 28) ===
    ghl_contact_id: Optional[str]
    quiz_completed: bool
    quiz_results: Optional[Dict[str, Any]]
    
    # === METADATA ===
    profile_assembled_at: datetime
    data_sources_used: List[str]       # ["postgresql", "dynamodb", "redis_cache"]
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        result = asdict(self)
        if self.last_contact_date:
            result['last_contact_date'] = self.last_contact_date.isoformat()
        result['profile_assembled_at'] = self.profile_assembled_at.isoformat()
        result['upcoming_bookings'] = [b.to_dict() for b in self.upcoming_bookings]
        result['recent_completed_bookings'] = [b.to_dict() for b in self.recent_completed_bookings]
        return result
    
    def to_json(self) -> str:
        """Serialize to JSON string."""
        return json.dumps(self.to_dict(), default=str)
    
    @classmethod
    def from_json(cls, json_str: str) -> 'UnifiedCustomerProfile':
        """Deserialize from JSON string."""
        data = json.loads(json_str)
        # Convert date strings back to datetime objects
        if data.get('last_contact_date'):
            data['last_contact_date'] = datetime.fromisoformat(data['last_contact_date'])
        data['profile_assembled_at'] = datetime.fromisoformat(data['profile_assembled_at'])
        # Convert booking dicts back to BookingRecord objects
        data['upcoming_bookings'] = [
            BookingRecord(**{**b, 
                'departure_date': datetime.fromisoformat(b['departure_date']),
                'return_date': datetime.fromisoformat(b['return_date'])
            }) 
            for b in data.get('upcoming_bookings', [])
        ]
        data['recent_completed_bookings'] = [
            BookingRecord(**{**b,
                'departure_date': datetime.fromisoformat(b['departure_date']),
                'return_date': datetime.fromisoformat(b['return_date'])
            })
            for b in data.get('recent_completed_bookings', [])
        ]
        return cls(**data)
```

---

# CUSTOMER PROFILE SERVICE IMPLEMENTATION

```python
# services/customer_profile_service.py (continued)

import boto3
import logging
import os
import time
import requests
from typing import Optional
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class CustomerProfileService:
    """
    Assembles unified customer profiles from multiple data sources.
    
    This is the central service for customer context enrichment.
    Called before TravelAdvisorAgent generates responses.
    """
    
    def __init__(self, db_pool, redis_api_url: str = None):
        """
        Initialize the service.
        
        Args:
            db_pool: PostgreSQL connection pool (asyncpg)
            redis_api_url: URL of Redis API Layer for caching
        """
        self.db = db_pool
        self.redis_api_url = redis_api_url or os.getenv('REDIS_API_URL')
        self.redis_api_key = os.getenv('INTERNAL_API_KEY')
        
        # Initialize DynamoDB
        self.dynamodb = boto3.resource('dynamodb')
        self.bookings_table = self.dynamodb.Table(
            os.getenv('DYNAMODB_BOOKINGS_TABLE', 'heritage_africa_bookings')
        )
        
        # Cache TTL in seconds (15 minutes)
        self.cache_ttl = 900
    
    async def get_unified_profile(
        self,
        customer_id: Optional[str] = None,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        skip_cache: bool = False
    ) -> UnifiedCustomerProfile:
        """
        Build complete customer profile from all data sources.
        
        Can look up by customer_id, email, or phone number.
        Returns a profile even for unknown customers (with is_new_customer=True).
        
        Args:
            customer_id: Internal customer UUID (preferred)
            email: Customer email (fallback identifier)
            phone: Customer phone (fallback identifier)
            skip_cache: If True, bypass Redis cache
        
        Returns:
            UnifiedCustomerProfile with all available data
        """
        start_time = time.time()
        data_sources = []
        
        # Check Redis cache first (unless skipped)
        cache_key = self._build_cache_key(customer_id, email, phone)
        if not skip_cache and self.redis_api_url:
            cached = await self._check_cache(cache_key)
            if cached:
                logger.info(f"Profile cache hit for {cache_key}")
                return UnifiedCustomerProfile.from_json(cached)
        
        # Resolve customer identity
        resolved = await self._resolve_customer_identity(customer_id, email, phone)
        
        if not resolved:
            # Brand new customer - return empty profile
            return self._empty_profile(email=email, phone=phone)
        
        resolved_id = resolved['customer_id']
        data_sources.append('postgresql')
        
        # Fetch from PostgreSQL
        profile_data = await self._get_postgresql_profile(resolved_id)
        interaction_data = await self._get_interaction_history(resolved_id)
        
        # Fetch from DynamoDB
        booking_data = await self._get_booking_history(
            customer_id=resolved_id,
            email=email or resolved.get('email'),
            phone=phone or resolved.get('phone')
        )
        if booking_data:
            data_sources.append('dynamodb')
        
        # Assemble the unified profile
        profile = self._assemble_profile(
            customer_id=resolved_id,
            email=email or resolved.get('email'),
            phone=phone or resolved.get('phone'),
            name=resolved.get('name'),
            profile_data=profile_data,
            interaction_data=interaction_data,
            booking_data=booking_data,
            data_sources=data_sources
        )
        
        # Cache the assembled profile
        if self.redis_api_url:
            await self._cache_profile(cache_key, profile)
            data_sources.append('redis_cache')
        
        elapsed = time.time() - start_time
        logger.info(
            f"Profile assembled for {resolved_id} in {elapsed:.2f}s",
            extra={
                "customer_id": resolved_id,
                "data_sources": data_sources,
                "is_past_traveler": profile.is_past_traveler,
                "total_bookings": profile.total_bookings
            }
        )
        
        return profile
    
    # =========================================================================
    # POSTGRESQL QUERIES
    # =========================================================================
    
    async def _resolve_customer_identity(
        self,
        customer_id: Optional[str],
        email: Optional[str],
        phone: Optional[str]
    ) -> Optional[Dict[str, Any]]:
        """Find customer by various identifiers."""
        
        async with self.db.acquire() as conn:
            # Try customer_id first (most specific)
            if customer_id:
                result = await conn.fetchrow("""
                    SELECT customer_id, email, phone, 
                           CONCAT(first_name, ' ', last_name) as name,
                           ghl_contact_id
                    FROM heritage_africa.customer_profiles
                    WHERE customer_id = $1
                """, customer_id)
                if result:
                    return dict(result)
            
            # Try email
            if email:
                result = await conn.fetchrow("""
                    SELECT customer_id, email, phone,
                           CONCAT(first_name, ' ', last_name) as name,
                           ghl_contact_id
                    FROM heritage_africa.customer_profiles
                    WHERE LOWER(email) = LOWER($1)
                """, email)
                if result:
                    return dict(result)
            
            # Try phone (normalize first)
            if phone:
                normalized_phone = self._normalize_phone(phone)
                result = await conn.fetchrow("""
                    SELECT customer_id, email, phone,
                           CONCAT(first_name, ' ', last_name) as name,
                           ghl_contact_id
                    FROM heritage_africa.customer_profiles
                    WHERE REPLACE(REPLACE(REPLACE(phone, '-', ''), ' ', ''), '+', '') 
                          LIKE '%' || $1
                """, normalized_phone[-10:])  # Match last 10 digits
                if result:
                    return dict(result)
        
        return None
    
    async def _get_postgresql_profile(self, customer_id: str) -> Dict[str, Any]:
        """Fetch profile data from customer_profiles table."""
        
        async with self.db.acquire() as conn:
            result = await conn.fetchrow("""
                SELECT 
                    primary_persona,
                    secondary_personas,
                    revealed_situation,
                    identified_interests,
                    identified_concerns,
                    trip_intent_stage,
                    intended_destinations,
                    intended_travel_dates,
                    intended_party_size,
                    intended_budget_range,
                    ghl_contact_id,
                    first_interaction_at,
                    last_interaction_at,
                    interaction_count
                FROM heritage_africa.customer_profiles
                WHERE customer_id = $1
            """, customer_id)
            
            if not result:
                return {}
            
            return dict(result)
    
    async def _get_interaction_history(self, customer_id: str) -> Dict[str, Any]:
        """Fetch interaction history from customer_interactions table."""
        
        async with self.db.acquire() as conn:
            # Get summary statistics
            summary = await conn.fetchrow("""
                SELECT 
                    COUNT(DISTINCT conversation_id) as total_conversations,
                    MAX(message_received_at) as last_contact,
                    array_agg(DISTINCT primary_interpretation) 
                        FILTER (WHERE primary_interpretation IS NOT NULL) as topics
                FROM heritage_africa.customer_interactions
                WHERE customer_id = $1
            """, customer_id)
            
            # Get recent questions (messages ending with ?)
            recent_questions = await conn.fetch("""
                SELECT message_text
                FROM heritage_africa.customer_interactions
                WHERE customer_id = $1
                  AND message_text LIKE '%?%'
                ORDER BY message_received_at DESC
                LIMIT 5
            """, customer_id)
            
            return {
                'total_conversations': summary['total_conversations'] or 0,
                'last_contact_date': summary['last_contact'],
                'topics_discussed': [t for t in (summary['topics'] or []) if t],
                'recent_questions': [q['message_text'] for q in recent_questions]
            }
    
    # =========================================================================
    # DYNAMODB QUERIES
    # =========================================================================
    
    async def _get_booking_history(
        self,
        customer_id: str,
        email: Optional[str] = None,
        phone: Optional[str] = None
    ) -> List[BookingRecord]:
        """
        Fetch booking records from DynamoDB.
        
        Tries customer_id first, then falls back to email/phone GSI lookups.
        """
        
        bookings = []
        
        try:
            # Try by customer_id first
            response = self.bookings_table.query(
                KeyConditionExpression='customer_id = :cid',
                ExpressionAttributeValues={':cid': customer_id},
                ScanIndexForward=False,  # Most recent first
                Limit=20
            )
            
            if response.get('Items'):
                bookings = [BookingRecord.from_dynamodb(item) for item in response['Items']]
            
            # If no results, try email GSI
            elif email:
                response = self.bookings_table.query(
                    IndexName='email-index',
                    KeyConditionExpression='email = :email',
                    ExpressionAttributeValues={':email': email.lower()},
                    ScanIndexForward=False,
                    Limit=20
                )
                if response.get('Items'):
                    bookings = [BookingRecord.from_dynamodb(item) for item in response['Items']]
            
            # If still no results, try phone GSI
            elif phone:
                normalized = self._normalize_phone(phone)
                response = self.bookings_table.query(
                    IndexName='phone-index',
                    KeyConditionExpression='phone = :phone',
                    ExpressionAttributeValues={':phone': normalized},
                    ScanIndexForward=False,
                    Limit=20
                )
                if response.get('Items'):
                    bookings = [BookingRecord.from_dynamodb(item) for item in response['Items']]
            
            return bookings
            
        except Exception as e:
            logger.error(f"DynamoDB query failed: {e}")
            return []  # Graceful degradation - continue without booking data
    
    # =========================================================================
    # PROFILE ASSEMBLY
    # =========================================================================
    
    def _assemble_profile(
        self,
        customer_id: str,
        email: Optional[str],
        phone: Optional[str],
        name: Optional[str],
        profile_data: Dict[str, Any],
        interaction_data: Dict[str, Any],
        booking_data: List[BookingRecord],
        data_sources: List[str]
    ) -> UnifiedCustomerProfile:
        """Assemble all data into a unified profile."""
        
        now = datetime.now()
        
        # Separate upcoming vs completed bookings
        upcoming = [b for b in booking_data if b.departure_date > now]
        completed = [b for b in booking_data if b.trip_status == 'completed']
        
        # Calculate aggregates from completed bookings
        if completed:
            destinations = list(set(b.destination_country for b in completed))
            trip_types = [b.trip_type for b in completed]
            tiers = [b.accommodation_tier for b in completed]
            
            preferred_type = max(set(trip_types), key=trip_types.count) if trip_types else None
            preferred_tier = max(set(tiers), key=tiers.count) if tiers else None
            
            avg_party = sum(b.party_size for b in completed) / len(completed)
            avg_duration = sum(
                (b.return_date - b.departure_date).days for b in completed
            ) / len(completed)
            
            total_value = sum(b.total_value for b in completed)
        else:
            destinations = []
            preferred_type = None
            preferred_tier = None
            avg_party = 0
            avg_duration = 0
            total_value = 0
        
        # Derive preferences from patterns
        preferences = self._derive_preferences(completed)
        
        # Determine customer segment
        has_conversations = interaction_data.get('total_conversations', 0) > 0
        has_completed_trips = len(completed) > 0
        
        is_new = not has_conversations and not has_completed_trips
        is_warm_lead = has_conversations and not has_completed_trips
        is_past_traveler = has_completed_trips
        is_repeat = len(completed) >= 2
        has_upcoming = len(upcoming) > 0
        
        return UnifiedCustomerProfile(
            # Identity
            customer_id=customer_id,
            email=email,
            phone=phone,
            name=name,
            
            # Customer segment
            is_new_customer=is_new,
            is_warm_lead=is_warm_lead,
            is_past_traveler=is_past_traveler,
            is_repeat_traveler=is_repeat,
            has_upcoming_trip=has_upcoming,
            
            # PostgreSQL profile data
            primary_persona=profile_data.get('primary_persona'),
            secondary_personas=profile_data.get('secondary_personas') or [],
            revealed_situation=profile_data.get('revealed_situation') or {},
            identified_interests=profile_data.get('identified_interests') or [],
            identified_concerns=profile_data.get('identified_concerns') or [],
            trip_intent_stage=profile_data.get('trip_intent_stage'),
            intended_destinations=profile_data.get('intended_destinations') or [],
            intended_travel_dates=profile_data.get('intended_travel_dates'),
            intended_party_size=profile_data.get('intended_party_size'),
            intended_budget_range=profile_data.get('intended_budget_range'),
            
            # Interaction history
            total_conversations=interaction_data.get('total_conversations', 0),
            last_contact_date=interaction_data.get('last_contact_date'),
            topics_discussed=interaction_data.get('topics_discussed', []),
            recent_questions=interaction_data.get('recent_questions', []),
            
            # Booking data
            total_bookings=len(booking_data),
            total_lifetime_value=total_value,
            destinations_visited=destinations,
            preferred_trip_type=preferred_type,
            preferred_accommodation_tier=preferred_tier,
            average_party_size=avg_party,
            typical_trip_duration_days=avg_duration,
            upcoming_bookings=upcoming,
            recent_completed_bookings=completed[:5],
            
            # Derived preferences
            preferences=preferences,
            
            # GHL/Quiz data (populated by Document 28)
            ghl_contact_id=profile_data.get('ghl_contact_id'),
            quiz_completed=False,  # Will be set by Document 28 ingest
            quiz_results=None,
            
            # Metadata
            profile_assembled_at=now,
            data_sources_used=data_sources
        )
    
    def _derive_preferences(self, completed_bookings: List[BookingRecord]) -> Dict[str, Any]:
        """Extract preference patterns from booking history."""
        
        if not completed_bookings:
            return {}
        
        preferences = {}
        
        # Travel season preference
        months = [b.departure_date.month for b in completed_bookings]
        if all(m in [6, 7, 8] for m in months):
            preferences['preferred_season'] = 'northern_summer'
        elif all(m in [12, 1, 2] for m in months):
            preferences['preferred_season'] = 'northern_winter'
        
        # Party composition consistency
        compositions = [b.party_composition for b in completed_bookings]
        if len(set(compositions)) == 1:
            preferences['consistent_travel_style'] = compositions[0]
        
        # Special interests from requests
        all_requests = []
        for b in completed_bookings:
            all_requests.extend(b.special_requests)
        if all_requests:
            preferences['expressed_interests'] = list(set(all_requests))
        
        # Learned preferences from trip feedback
        all_learned = {}
        for b in completed_bookings:
            if b.preferences_learned:
                for key, value in b.preferences_learned.items():
                    if isinstance(value, list):
                        all_learned.setdefault(key, []).extend(value)
                    else:
                        all_learned[key] = value
        if all_learned:
            preferences['learned_from_trips'] = all_learned
        
        # Satisfaction trend
        ratings = [b.satisfaction_rating for b in completed_bookings if b.satisfaction_rating]
        if ratings:
            preferences['average_satisfaction'] = sum(ratings) / len(ratings)
            preferences['is_highly_satisfied'] = all(r >= 4 for r in ratings)
        
        return preferences
    
    # =========================================================================
    # CACHING (via Redis API Layer)
    # =========================================================================
    
    def _build_cache_key(
        self,
        customer_id: Optional[str],
        email: Optional[str],
        phone: Optional[str]
    ) -> str:
        """Build cache key from available identifiers."""
        if customer_id:
            return f"customer_profile:{customer_id}"
        elif email:
            return f"customer_profile:email:{email.lower()}"
        elif phone:
            return f"customer_profile:phone:{self._normalize_phone(phone)}"
        else:
            return None
    
    async def _check_cache(self, cache_key: str) -> Optional[str]:
        """Check Redis cache via API Layer."""
        if not cache_key or not self.redis_api_url:
            return None
        
        try:
            response = requests.post(
                f"{self.redis_api_url}/api/v1/cache/check",
                headers={
                    "X-API-Key": self.redis_api_key,
                    "Content-Type": "application/json"
                },
                json={
                    "question_text": cache_key,  # Using question_text field for profile cache
                    "context": {"type": "customer_profile"}
                },
                timeout=5
            )
            
            if response.status_code == 200:
                data = response.json()
                if data.get('data', {}).get('cache_hit'):
                    return data['data']['cached_response'].get('profile_json')
            
            return None
            
        except Exception as e:
            logger.warning(f"Cache check failed: {e}")
            return None
    
    async def _cache_profile(self, cache_key: str, profile: UnifiedCustomerProfile):
        """Cache profile via Redis API Layer."""
        if not cache_key or not self.redis_api_url:
            return
        
        try:
            requests.post(
                f"{self.redis_api_url}/api/v1/cache/store",
                headers={
                    "X-API-Key": self.redis_api_key,
                    "Content-Type": "application/json"
                },
                json={
                    "question_text": cache_key,
                    "response": {
                        "profile_json": profile.to_json(),
                        "cached_at": datetime.now().isoformat()
                    },
                    "ttl_seconds": self.cache_ttl,
                    "context": {"type": "customer_profile"}
                },
                timeout=5
            )
        except Exception as e:
            logger.warning(f"Cache store failed: {e}")
    
    async def invalidate_profile_cache(
        self,
        customer_id: Optional[str] = None,
        email: Optional[str] = None,
        phone: Optional[str] = None
    ):
        """
        Invalidate cached profile when new data arrives.
        
        Call this from Document 28 webhook handlers when:
        - GHL contact is updated
        - Quiz is completed
        - Booking is created/modified
        """
        cache_key = self._build_cache_key(customer_id, email, phone)
        if not cache_key or not self.redis_api_url:
            return
        
        try:
            # Need to hash the key the same way the cache does
            # For now, delete directly via a custom endpoint
            requests.delete(
                f"{self.redis_api_url}/api/v1/cache/{cache_key}",
                headers={"X-API-Key": self.redis_api_key},
                timeout=5
            )
        except Exception as e:
            logger.warning(f"Cache invalidation failed: {e}")
    
    # =========================================================================
    # UTILITIES
    # =========================================================================
    
    def _normalize_phone(self, phone: str) -> str:
        """Normalize phone number for lookup."""
        return ''.join(filter(str.isdigit, phone))
    
    def _empty_profile(
        self,
        email: Optional[str] = None,
        phone: Optional[str] = None
    ) -> UnifiedCustomerProfile:
        """Return an empty profile for unknown customers."""
        
        return UnifiedCustomerProfile(
            customer_id='',
            email=email,
            phone=phone,
            name=None,
            is_new_customer=True,
            is_warm_lead=False,
            is_past_traveler=False,
            is_repeat_traveler=False,
            has_upcoming_trip=False,
            primary_persona=None,
            secondary_personas=[],
            revealed_situation={},
            identified_interests=[],
            identified_concerns=[],
            trip_intent_stage=None,
            intended_destinations=[],
            intended_travel_dates=None,
            intended_party_size=None,
            intended_budget_range=None,
            total_conversations=0,
            last_contact_date=None,
            topics_discussed=[],
            recent_questions=[],
            total_bookings=0,
            total_lifetime_value=0,
            destinations_visited=[],
            preferred_trip_type=None,
            preferred_accommodation_tier=None,
            average_party_size=0,
            typical_trip_duration_days=0,
            upcoming_bookings=[],
            recent_completed_bookings=[],
            preferences={},
            ghl_contact_id=None,
            quiz_completed=False,
            quiz_results=None,
            profile_assembled_at=datetime.now(),
            data_sources_used=[]
        )
```

---

# INTEGRATION WITH TRAVEL ADVISOR AGENT

The TravelAdvisorAgent needs to use the unified profile to personalize responses.

## Building the Customer Context Section

```python
# Add to agents/travel_advisor_agent.py

def build_customer_context_section(profile: UnifiedCustomerProfile) -> str:
    """
    Build the customer context section for the TravelAdvisorAgent system prompt.
    
    Handles five customer segments:
    1. New customers (no conversations, no bookings)
    2. Warm leads (conversations but no bookings)
    3. Past travelers (completed trips)
    4. Repeat travelers (VIP, 2+ trips)
    5. Customers with upcoming trips
    """
    
    # =========================================================================
    # SEGMENT 1: Brand new customer
    # =========================================================================
    if profile.is_new_customer:
        return """
CUSTOMER CONTEXT:
This is a new customer with no prior history with Heritage Africa.

RECOMMENDED APPROACH:
- Focus on discovery: understand their interests, travel style, and what 
  draws them to African travel
- Be welcoming and informative without making assumptions
- Ask open-ended questions to understand their needs
- Don't assume budget, timeline, or preferences
"""
    
    # =========================================================================
    # SEGMENT 2: Warm lead (conversations but no bookings)
    # =========================================================================
    if profile.is_warm_lead:
        sections = [
            "CUSTOMER CONTEXT:",
            "This is a returning prospect who has engaged with Heritage Africa before",
            "but hasn't yet booked a trip.",
            ""
        ]
        
        # Engagement history
        sections.append("ENGAGEMENT HISTORY:")
        sections.append(f"- Total conversations: {profile.total_conversations}")
        
        if profile.last_contact_date:
            days_since = (datetime.now() - profile.last_contact_date).days
            
            if days_since == 0:
                time_desc = "earlier today"
            elif days_since == 1:
                time_desc = "yesterday"
            elif days_since < 7:
                time_desc = f"{days_since} days ago"
            elif days_since < 30:
                weeks = days_since // 7
                time_desc = f"about {weeks} week{'s' if weeks > 1 else ''} ago"
            elif days_since < 90:
                months = days_since // 30
                time_desc = f"about {months} month{'s' if months > 1 else ''} ago"
            else:
                time_desc = profile.last_contact_date.strftime("%B %Y")
            
            sections.append(f"- Last contact: {time_desc}")
        
        if profile.topics_discussed:
            topics = [t.replace('_', ' ').title() for t in profile.topics_discussed[:5]]
            sections.append(f"- Topics discussed: {', '.join(topics)}")
        
        if profile.intended_destinations:
            sections.append(f"- Interested in: {', '.join(profile.intended_destinations)}")
        
        if profile.intended_budget_range:
            sections.append(f"- Budget range: {profile.intended_budget_range}")
        
        if profile.revealed_situation:
            situation = profile.revealed_situation
            if situation.get('travel_party'):
                sections.append(f"- Traveling with: {situation['travel_party']}")
            if situation.get('heritage_connection'):
                sections.append(f"- Heritage connection: {situation['heritage_connection']}")
        
        # Recent questions for context
        if profile.recent_questions:
            sections.append("")
            sections.append("RECENT QUESTIONS FROM PAST CONVERSATIONS:")
            for q in profile.recent_questions[:3]:
                sections.append(f"- \"{q[:100]}{'...' if len(q) > 100 else ''}\"")
        
        sections.append("")
        sections.append("RECOMMENDED APPROACH:")
        sections.append("- Acknowledge their return warmly: \"Welcome back! Great to hear from you again.\"")
        sections.append("- Reference previous interest naturally if relevant")
        sections.append("- Ask if their plans or timeline have changed")
        sections.append("- Be ready to pick up where you left off OR start fresh if they prefer")
        
        return "\n".join(sections)
    
    # =========================================================================
    # SEGMENT 3 & 4: Past travelers and repeat travelers
    # =========================================================================
    if profile.is_past_traveler:
        sections = ["CUSTOMER CONTEXT:"]
        
        if profile.is_repeat_traveler:
            sections.append(f"This is a valued REPEAT TRAVELER with {profile.total_bookings} past bookings.")
            sections.append(f"Total relationship value: ${profile.total_lifetime_value:,.0f}")
            sections.append("Treat this customer as a VIP - acknowledge their loyalty.")
        else:
            sections.append("This customer has traveled with Heritage Africa once before.")
        
        sections.append("")
        
        # Past trip details
        if profile.destinations_visited:
            sections.append(f"Countries visited with us: {', '.join(profile.destinations_visited)}")
        
        if profile.preferred_trip_type:
            sections.append(f"Preferred trip type: {profile.preferred_trip_type}")
        
        if profile.preferred_accommodation_tier:
            sections.append(f"Accommodation preference: {profile.preferred_accommodation_tier}")
        
        if profile.average_party_size > 1:
            sections.append(f"Typically travels with party of {profile.average_party_size:.0f}")
        
        # Most recent completed trip
        if profile.recent_completed_bookings:
            last_trip = profile.recent_completed_bookings[0]
            sections.append("")
            sections.append(f"MOST RECENT TRIP: {last_trip.destination_country}")
            sections.append(f"- Date: {last_trip.departure_date.strftime('%B %Y')}")
            sections.append(f"- Type: {last_trip.trip_type}")
            if last_trip.satisfaction_rating:
                sections.append(f"- Satisfaction: {last_trip.satisfaction_rating}/5")
            if last_trip.special_requests:
                sections.append(f"- Special interests: {', '.join(last_trip.special_requests[:3])}")
        
        # Learned preferences
        if profile.preferences.get('learned_from_trips'):
            learned = profile.preferences['learned_from_trips']
            if learned.get('preferred_activities'):
                sections.append(f"- Enjoyed: {', '.join(learned['preferred_activities'][:3])}")
        
        # Upcoming trip
        if profile.has_upcoming_trip and profile.upcoming_bookings:
            next_trip = profile.upcoming_bookings[0]
            sections.append("")
            sections.append(f"UPCOMING TRIP: {next_trip.destination_country}")
            sections.append(f"- Departure: {next_trip.departure_date.strftime('%B %d, %Y')}")
            sections.append(f"- Party size: {next_trip.party_size}")
            sections.append("They may be asking about this upcoming trip.")
        
        sections.append("")
        sections.append("RECOMMENDED APPROACH:")
        if profile.is_repeat_traveler:
            sections.append("- Warmly acknowledge their loyalty")
            sections.append("- Reference their travel history naturally")
            sections.append("- Proactively suggest destinations based on their patterns")
        else:
            sections.append("- Reference their previous trip positively")
            sections.append("- Build on what they enjoyed before")
        
        return "\n".join(sections)
    
    # =========================================================================
    # SEGMENT 5: Customer with upcoming trip only (no past trips)
    # =========================================================================
    if profile.has_upcoming_trip and profile.upcoming_bookings:
        next_trip = profile.upcoming_bookings[0]
        
        sections = [
            "CUSTOMER CONTEXT:",
            "This customer has an upcoming trip booked but hasn't traveled with us yet.",
            "",
            f"UPCOMING TRIP: {next_trip.destination_country}",
            f"- Trip: {next_trip.trip_name}",
            f"- Departure: {next_trip.departure_date.strftime('%B %d, %Y')}",
            f"- Return: {next_trip.return_date.strftime('%B %d, %Y')}",
            f"- Party size: {next_trip.party_size}",
            f"- Accommodation: {next_trip.accommodation_tier}",
            ""
        ]
        
        if next_trip.special_requests:
            sections.append(f"Special requests noted: {', '.join(next_trip.special_requests)}")
        
        sections.append("")
        sections.append("RECOMMENDED APPROACH:")
        sections.append("- They're likely asking about their upcoming trip")
        sections.append("- Be ready to provide pre-trip information")
        sections.append("- Offer excitement and reassurance about their journey")
        
        return "\n".join(sections)
    
    # Fallback for any edge cases
    return "CUSTOMER CONTEXT:\nLimited history available. Treat as a warm introduction."
```

---

# FLASK API ENDPOINT

Expose the CustomerProfileService via the API for N8N to call.

```python
# routes/customer_profile.py

from flask import Blueprint, request, jsonify, g
from services.customer_profile_service import CustomerProfileService
from config.api_keys import require_api_key
from middleware.correlation import get_correlation_id
import time
import logging

logger = logging.getLogger(__name__)
profile_bp = Blueprint('profile', __name__, url_prefix='/api/v1/customer')

# Initialize service (inject dependencies in app factory)
profile_service = None

def init_profile_service(db_pool, redis_api_url):
    global profile_service
    profile_service = CustomerProfileService(db_pool, redis_api_url)

@profile_bp.route('/profile', methods=['POST'])
@require_api_key
async def get_customer_profile():
    """
    Get unified customer profile for personalization.
    
    Called by N8N before generating responses.
    Returns complete customer context from all data sources.
    """
    start_time = time.time()
    correlation_id = get_correlation_id()
    
    try:
        data = request.get_json()
        
        # At least one identifier required
        customer_id = data.get('customer_id')
        email = data.get('email')
        phone = data.get('phone')
        
        if not any([customer_id, email, phone]):
            return jsonify({
                "success": False,
                "correlation_id": correlation_id,
                "error_code": "MISSING_IDENTIFIER",
                "message": "At least one of customer_id, email, or phone is required",
                "retryable": False
            }), 400
        
        # Get unified profile
        profile = await profile_service.get_unified_profile(
            customer_id=customer_id,
            email=email,
            phone=phone,
            skip_cache=data.get('skip_cache', False)
        )
        
        # Build the context section for agents
        context_section = build_customer_context_section(profile)
        
        processing_time = int((time.time() - start_time) * 1000)
        
        logger.info(
            "Profile retrieved",
            extra={
                "correlation_id": correlation_id,
                "customer_id": profile.customer_id,
                "is_new": profile.is_new_customer,
                "is_warm_lead": profile.is_warm_lead,
                "is_past_traveler": profile.is_past_traveler,
                "processing_time_ms": processing_time
            }
        )
        
        return jsonify({
            "success": True,
            "correlation_id": correlation_id,
            "data": {
                "profile": profile.to_dict(),
                "context_section": context_section,
                "customer_segment": _determine_segment(profile)
            },
            "metadata": {
                "processing_time_ms": processing_time,
                "data_sources": profile.data_sources_used
            }
        }), 200
        
    except Exception as e:
        logger.error(f"Profile retrieval failed: {e}", exc_info=True)
        return jsonify({
            "success": False,
            "correlation_id": correlation_id,
            "error_code": "PROFILE_ERROR",
            "message": "Failed to retrieve customer profile",
            "retryable": True,
            "retry_delay_seconds": 5
        }), 503

def _determine_segment(profile) -> str:
    """Determine customer segment for analytics."""
    if profile.is_new_customer:
        return "new_customer"
    elif profile.is_repeat_traveler:
        return "repeat_traveler"
    elif profile.is_past_traveler:
        return "past_traveler"
    elif profile.is_warm_lead:
        return "warm_lead"
    elif profile.has_upcoming_trip:
        return "upcoming_traveler"
    else:
        return "unknown"
```

---

# N8N INTEGRATION

Update N8N workflows to call the CustomerProfileService.

```javascript
// N8N HTTP Request Node: "Get Customer Profile"
{
    "method": "POST",
    "url": "{{$env.API_BASE_URL}}/api/v1/customer/profile",
    "headers": {
        "Content-Type": "application/json",
        "X-API-Key": "{{$env.N8N_API_KEY}}",
        "X-Correlation-ID": "{{$json.correlation_id}}"
    },
    "body": {
        "customer_id": "={{$json.customer_id}}",
        "email": "={{$json.customer_email}}",
        "phone": "={{$json.customer_phone}}"
    }
}

// The response includes:
// - profile: Full UnifiedCustomerProfile object
// - context_section: Pre-formatted text for agent system prompt
// - customer_segment: For analytics and routing
```

---

# VERIFICATION CHECKLIST

```
DYNAMODB SETUP
[ ] heritage_africa_bookings table created
[ ] email-index GSI created
[ ] phone-index GSI created
[ ] Existing WeTravel data migrated

CODE IMPLEMENTATION
[ ] BookingRecord dataclass implemented
[ ] UnifiedCustomerProfile dataclass implemented
[ ] CustomerProfileService implemented
[ ] build_customer_context_section() implemented
[ ] Flask endpoint /api/v1/customer/profile implemented

INTEGRATION
[ ] N8N workflow updated to call profile endpoint
[ ] TravelAdvisorAgent receives profile context
[ ] Redis API Layer accessible for caching

TESTING
[ ] Test with new customer (no data)
[ ] Test with warm lead (conversations, no bookings)
[ ] Test with past traveler (completed booking)
[ ] Test with repeat traveler (2+ bookings)
[ ] Test with customer with upcoming trip
[ ] Test cache hit/miss behavior
[ ] Test DynamoDB fallback to email/phone GSI

MONITORING
[ ] Logging for profile assembly time
[ ] Metrics for customer segments served
[ ] Alerts for DynamoDB query failures
```

---

# DEPENDENCIES

This document depends on:
- **Document 02 (Database Schema):** customer_profiles and customer_interactions tables
- **Document 19 (Conversation Memory Retrieval):** CustomerContextRetriever patterns
- **Document 22 (Redis Setup):** Redis connection patterns
- **Redis API Layer Specification:** Cache endpoints

This document is required by:
- **Document 28 (Data Ingest Layer):** Cache invalidation when new data arrives
- **Document 05 (TravelAdvisorAgent):** Customer context in system prompts

---

# TIMELINE

| Task | Owner | Duration | Due |
|------|-------|----------|-----|
| Create DynamoDB table and indexes | Silah | 2 hours | Dec 14 |
| Migrate WeTravel booking data | Silah | 4 hours | Dec 14 |
| Implement CustomerProfileService | Eric | 4 hours | Dec 15 |
| Implement Flask endpoint | Eric | 2 hours | Dec 15 |
| Update N8N workflow | Silah | 2 hours | Dec 16 |
| Update TravelAdvisorAgent | Eric | 2 hours | Dec 16 |
| Integration testing | Eric + Silah | 4 hours | Dec 17 |

**Total estimated effort:** 2-3 days

---

*Document created: December 13, 2025*
*Version: 1.0*
*Author: Claude (Opus 4.5)*
*Purpose: Bridge DynamoDB booking data with concierge personalization*
