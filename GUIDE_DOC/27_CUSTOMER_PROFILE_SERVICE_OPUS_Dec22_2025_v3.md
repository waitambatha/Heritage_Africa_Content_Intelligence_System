# Heritage Africa Content Intelligence System
# 27: CUSTOMER PROFILE SERVICE SPECIFICATION
## Version 4.0 | December 22, 2025
## **UPDATED: Aligned BNPL Feature Flag with config/settings.py Pattern**

---

# DOCUMENT PURPOSE

This document specifies the CustomerProfileService, which assembles a complete customer profile by combining data from multiple sources:

1. **PostgreSQL** (customer_profiles table) - Interaction history, persona, interests, concerns, **credits**
2. **DynamoDB** (heritage_africa_bookings table) - Booking history from WeTravel and future direct bookings
3. **Redis** (via Redis API Layer) - Current session context
4. **PostgreSQL** (referrals, holds, waitlist tables) - **Gift of Africa program data**

The assembled profile is passed to TravelAdvisorAgent so responses reflect the full customer relationship, not just the current conversation.

**Version 4.0 Changes (December 22, 2025):**
- Aligned feature flag implementation with config/settings.py FeatureFlags dataclass pattern
- Changed from `is_feature_enabled("BNPL_ENABLED")` to `config.features.enable_bnpl`
- Consistent with AMBROSE_COMPLETE_IMPLEMENTATION_GUIDE and Document 05

**Version 3.0 Additions (December 21, 2025):**
- BNPL feature flag integration in pricing calculations
- When `enable_bnpl = False`, `calculate_pricing()` returns `bnpl_eligible: false` regardless of customer country
- Prevents customer confusion when WeTravel (no BNPL) is the active booking engine

**Version 2.0 Additions (December 21, 2025):**
- Credit summary methods (get_customer_credits, award_credit, apply_credits)
- Hold management methods (create_hold, get_active_holds, challenge_hold)
- Pricing calculation with tier caps and BNPL eligibility
- Referral code generation and validation

---

# FEATURE FLAGS

The CustomerProfileService respects system-wide feature flags to ensure API responses match available capabilities.

## BNPL Feature Flag

**Problem:** The `calculate_pricing()` method returns BNPL options for US/Canada customers. If we're using WeTravel (which has no BNPL), the agent might tell customers about payment plans that don't exist on the booking page.

**Solution:** Check `config.features.enable_bnpl` in `calculate_pricing()`. When False, always return `bnpl_eligible: false` and `bnpl_options: null`.

```python
# config/settings.py (excerpt from FeatureFlags dataclass)

@dataclass
class FeatureFlags:
    """Feature flags for gradual rollout."""
    
    # Gift of Africa program
    enable_gift_of_africa: bool = True      # Referral program active
    enable_holds: bool = True                # 7-day hold system active
    enable_bnpl: bool = False                # KEEP FALSE until custom booking engine
    booking_engine: str = "wetravel"         # Options: "wetravel", "custom"


# Usage in code:
from config.settings import config

if config.features.enable_bnpl:
    # Calculate BNPL options for eligible customers
    pass
```

## Impact on calculate_pricing()

When `config.features.enable_bnpl = False`:
- `bnpl_eligible` is always `False`
- `bnpl_options` is always `None`
- Response still includes per-day framing (budgeting math, not BNPL)

When `config.features.enable_bnpl = True`:
- Standard eligibility logic applies (US/Canada, >$3,000, not GCC)
- Full BNPL options returned for eligible customers

---

# WHY THIS MATTERS

Without this service, the concierge treats everyone like strangers. Consider two customers who both ask "I'm thinking about visiting Tanzania":

**Customer A (new lead):** No history. Response should be discovery-focused.

**Customer B (past client):** Booked Ghana heritage trip 8 months ago. Traveled with spouse. Chose luxury tier. Left 5-star review. **Has $1,050 in referral credits.**

The response to Customer B should be fundamentally different:

"Welcome back! Since you and [spouse name] enjoyed the cultural immersion aspects of your Ghana trip, you might love the Maasai community experiences we offer in Tanzania. Given your preference for luxury accommodations, I'd recommend the Four Seasons Safari Lodge in the Serengeti. **And with your $1,050 in credits, you'd save significantly on a Gold tier experience.**"

This response is only possible if TravelAdvisorAgent has access to booking data AND credit information.

---

# ARCHITECTURE

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                     Customer Message Arrives                                 │
└─────────────────────────────────────┬───────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│              Step 1: Session Lookup (Redis API Layer)                        │
│                                                                              │
│   GET /api/v1/sessions/by-conversation/{conversation_id}                     │
│   Returns: Current conversation history (last 3 hours)                       │
└─────────────────────────────────────┬───────────────────────────────────────┘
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
│      - CREDIT BALANCE AND REFERRAL INFO (NEW)                                │
│                                                                              │
│   B. Query DynamoDB for:                                                     │
│      - Past bookings (destination, dates, party size, tier)                  │
│      - Upcoming bookings                                                     │
│      - Satisfaction ratings                                                  │
│      - Special requests and preferences                                      │
│                                                                              │
│   C. Query PostgreSQL (holds/waitlist):                                      │
│      - Active holds on departures (NEW)                                      │
│      - Waitlist positions (NEW)                                              │
│                                                                              │
│   D. Check Redis cache (optional optimization):                              │
│      - If profile cached within 15 minutes, return cached version            │
│      - Otherwise, build fresh and cache                                      │
│                                                                              │
│   Returns: UnifiedCustomerProfile object                                     │
└─────────────────────────────────────┬───────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│              Step 3: Response Generation                                     │
│                                                                              │
│   TravelAdvisorAgent receives:                                               │
│   - Current message                                                          │
│   - Conversation history (from Redis)                                        │
│   - Customer profile (from CustomerProfileService)                           │
│   - CREDIT SUMMARY (from CustomerProfileService) (NEW)                       │
│                                                                              │
│   Response is personalized based on full customer context                    │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

# DATA CLASSES

## CreditSummary

```python
from dataclasses import dataclass, asdict
from decimal import Decimal
from typing import Optional, List
from datetime import datetime


@dataclass
class CreditSummary:
    """Summary of customer's credit balance and referral status."""
    
    customer_id: str
    
    # Credit balances
    total_credits: Decimal           # All credits ever earned
    pending_credits: Decimal         # Credits pending (referee hasn't completed trip)
    credits_used: Decimal            # Credits already redeemed
    available_credits: Decimal       # total_credits - credits_used (excludes pending)
    
    # Referral info
    referral_code: str               # Customer's unique referral code
    referral_url: str                # Full shareable URL
    referral_count: int              # Number of successful referrals
    pending_referrals: int           # Referrals where referee joined but hasn't booked
    
    def to_dict(self) -> dict:
        return {
            "customer_id": self.customer_id,
            "total_credits": float(self.total_credits),
            "pending_credits": float(self.pending_credits),
            "credits_used": float(self.credits_used),
            "available_credits": float(self.available_credits),
            "referral_code": self.referral_code,
            "referral_url": self.referral_url,
            "referral_count": self.referral_count,
            "pending_referrals": self.pending_referrals
        }
```

## HoldSummary

```python
@dataclass
class HoldSummary:
    """Summary of a customer's hold on a departure."""
    
    hold_id: str
    customer_id: str
    departure_id: str
    
    # Hold details
    traveler_count: int
    hold_type: str                   # "free" or "challenged"
    hold_status: str                 # "active", "challenged", "converted", "expired"
    
    # Timing
    created_at: datetime
    expires_at: datetime
    hours_until_expiry: int
    
    # Challenge info (if challenged)
    is_challenged: bool
    challenger_customer_id: Optional[str]
    challenge_expires_at: Optional[datetime]
    hours_to_respond: Optional[int]
    
    # Trip info (denormalized for convenience)
    destination: str
    departure_date: str
    tier_name: str
    tier_id: str
    base_price: Decimal
    
    def to_dict(self) -> dict:
        return {
            "hold_id": self.hold_id,
            "customer_id": self.customer_id,
            "departure_id": self.departure_id,
            "traveler_count": self.traveler_count,
            "hold_type": self.hold_type,
            "hold_status": self.hold_status,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "hours_until_expiry": self.hours_until_expiry,
            "is_challenged": self.is_challenged,
            "challenger_customer_id": self.challenger_customer_id,
            "challenge_expires_at": self.challenge_expires_at.isoformat() if self.challenge_expires_at else None,
            "hours_to_respond": self.hours_to_respond,
            "destination": self.destination,
            "departure_date": self.departure_date,
            "tier_name": self.tier_name,
            "tier_id": self.tier_id,
            "base_price": float(self.base_price)
        }
```

## PricingCalculation

```python
@dataclass
class PricingCalculation:
    """Result of pricing calculation with credits applied."""
    
    # Tier info
    tier_id: str
    tier_name: str
    series: str
    
    # Base pricing
    base_price_per_person: Decimal
    total_base_price: Decimal
    travelers: int
    
    # Credit application
    available_credits: Decimal
    credit_cap_percentage: Decimal    # 1.0 for Community/Silver, 0.5 for Gold, 0.3 for Diamond
    max_applicable_credits: Decimal   # Based on tier cap
    credits_to_apply: Decimal         # Min of available and max applicable
    credits_remaining_after: Decimal
    
    # Final pricing
    subtotal_after_credits: Decimal
    deposit_required: Decimal
    balance_due: Decimal
    
    # BNPL options (None if not eligible)
    bnpl_eligible: bool
    bnpl_options: Optional[dict]      # klarna_4, affirm_3, affirm_6, affirm_12
    
    # Per-day framing (None if departure not specified or < 90 days)
    per_day_framing: Optional[dict]   # days, per_day_cost, message
    
    # Messaging
    credit_message: str
    tier_message: str
    
    def to_dict(self) -> dict:
        return asdict(self)
```

## UnifiedCustomerProfile (Updated)

```python
@dataclass
class UnifiedCustomerProfile:
    """Complete customer profile from all data sources."""
    
    # Identity
    customer_id: str
    email: Optional[str]
    phone: Optional[str]
    first_name: Optional[str]
    last_name: Optional[str]
    preferred_name: Optional[str]
    
    # Location
    country: Optional[str]
    state_province: Optional[str]
    city: Optional[str]
    timezone: Optional[str]
    
    # Customer segment flags
    is_new_customer: bool
    is_warm_lead: bool
    is_past_traveler: bool
    is_repeat_traveler: bool
    has_upcoming_trip: bool
    
    # Interaction history
    interaction_count: int
    first_interaction_at: Optional[datetime]
    last_interaction_at: Optional[datetime]
    channel_preference: Optional[str]
    
    # Persona and preferences
    primary_persona: Optional[str]
    secondary_personas: List[str]
    revealed_situation: dict
    identified_interests: List[str]
    identified_concerns: List[str]
    
    # Brand affinity
    brand_affinity: Optional[str]
    brand_affinity_confidence: Optional[float]
    
    # Trip intent
    trip_intent_stage: Optional[str]
    intended_destinations: List[str]
    intended_travel_dates: Optional[dict]
    intended_party_size: Optional[int]
    intended_budget_range: Optional[str]
    
    # Booking history (from DynamoDB)
    booking_history: List[dict]
    total_bookings: int
    total_revenue: Decimal
    most_recent_trip: Optional[dict]
    upcoming_trips: List[dict]
    preferred_tier: Optional[str]
    preferred_destinations: List[str]
    
    # NEW: Gift of Africa data
    credit_summary: CreditSummary
    active_holds: List[HoldSummary]
    waitlist_positions: List[dict]
    
    # Data source tracking
    data_sources_used: List[str]
    profile_freshness: str
    
    def to_dict(self) -> dict:
        result = asdict(self)
        result['credit_summary'] = self.credit_summary.to_dict()
        result['active_holds'] = [h.to_dict() for h in self.active_holds]
        return result
```

---

# CUSTOMER PROFILE SERVICE IMPLEMENTATION

```python
# services/customer_profile_service.py

"""
CustomerProfileService: Assembles unified customer profiles from multiple data sources.

This service is the single source of truth for customer context in the OPUS system.
It combines data from PostgreSQL, DynamoDB, and Redis to provide TravelAdvisorAgent
with complete customer knowledge.

Version 2.0 additions:
- Credit balance and referral tracking
- Hold management
- Pricing calculations with tier caps
"""

import logging
from typing import Optional, List, Dict, Any
from decimal import Decimal
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
import hashlib
import json

import boto3
from boto3.dynamodb.conditions import Key
from sqlalchemy.orm import Session
from sqlalchemy import text

from config.settings import settings
from models.customer import CustomerProfile
from models.referral import Referral
from models.hold import Hold
from models.departure import Departure
from models.trip_tier import TripTier
from models.waitlist import Waitlist

logger = logging.getLogger(__name__)


class CustomerProfileService:
    """
    Service for managing customer profiles and Gift of Africa program data.
    
    Responsibilities:
    - Assemble unified profiles from multiple data sources
    - Manage credit balances
    - Handle hold creation and management
    - Calculate pricing with tier-based credit caps
    - Generate and validate referral codes
    """
    
    # BNPL-eligible countries
    BNPL_ELIGIBLE_COUNTRIES = {'USA', 'CAN', 'US', 'CA'}
    
    # GCC countries (exclude from BNPL)
    GCC_COUNTRIES = {'ARE', 'SAU', 'QAT', 'KWT', 'BHR', 'OMN'}
    
    # Credit amounts
    REFERRAL_CREDIT_AMOUNT = Decimal('350.00')
    
    # Hold durations
    FREE_HOLD_DAYS = 7
    CHALLENGE_RESPONSE_HOURS = 48
    WAITLIST_RESPONSE_HOURS = 24
    
    def __init__(
        self,
        db_session: Session,
        dynamodb_resource=None,
        redis_client=None,
        app_url: str = None
    ):
        self.db = db_session
        self.dynamodb = dynamodb_resource or boto3.resource('dynamodb')
        self.redis = redis_client
        self.app_url = app_url or settings.APP_URL
        self.bookings_table = self.dynamodb.Table('heritage_africa_bookings')
    
    # =========================================================================
    # CREDIT MANAGEMENT
    # =========================================================================
    
    def get_customer_credits(self, customer_id: str) -> CreditSummary:
        """
        Get credit summary for a customer.
        
        Returns complete credit state including pending referrals.
        """
        # Get customer profile
        customer = self.db.query(CustomerProfile).filter_by(
            customer_id=customer_id
        ).first()
        
        if not customer:
            raise ValueError(f"Customer not found: {customer_id}")
        
        # Calculate available credits (handle both old and new field names)
        total_credits = Decimal(str(
            customer.total_credits or customer.referral_credits_earned or 0
        ))
        credits_used = Decimal(str(
            customer.credits_used or customer.referral_credits_used or 0
        ))
        pending_credits = Decimal(str(customer.pending_credits or 0))
        available_credits = total_credits - credits_used
        
        # Count referrals
        successful_referrals = self.db.query(Referral).filter(
            Referral.referrer_customer_id == customer_id,
            Referral.status == 'credited'
        ).count()
        
        pending_referrals = self.db.query(Referral).filter(
            Referral.referrer_customer_id == customer_id,
            Referral.status == 'joined'
        ).count()
        
        # Generate referral code if not exists
        referral_code = customer.referral_code
        if not referral_code:
            referral_code = self._generate_referral_code(customer_id)
            customer.referral_code = referral_code
            self.db.commit()
        
        return CreditSummary(
            customer_id=customer_id,
            total_credits=total_credits,
            pending_credits=pending_credits,
            credits_used=credits_used,
            available_credits=available_credits,
            referral_code=referral_code,
            referral_url=f"{self.app_url}/r/{referral_code}",
            referral_count=successful_referrals,
            pending_referrals=pending_referrals
        )
    
    def award_credit(
        self,
        customer_id: str,
        amount: Decimal,
        source: str,
        referral_id: str = None
    ) -> Dict[str, Any]:
        """
        Award credits to a customer.
        
        Args:
            customer_id: Customer to award credits to
            amount: Credit amount (typically $350)
            source: Source of credits ('referral', 'promotion', 'adjustment')
            referral_id: Associated referral ID if source is 'referral'
        
        Returns:
            Dict with previous_total, amount_awarded, new_total
        """
        customer = self.db.query(CustomerProfile).filter_by(
            customer_id=customer_id
        ).first()
        
        if not customer:
            raise ValueError(f"Customer not found: {customer_id}")
        
        # Get current total (handle both field names)
        previous_total = Decimal(str(
            customer.total_credits or customer.referral_credits_earned or 0
        ))
        
        new_total = previous_total + amount
        
        # Update both fields for compatibility
        customer.total_credits = new_total
        customer.referral_credits_earned = new_total
        
        # Update referral record if applicable
        if referral_id:
            referral = self.db.query(Referral).filter_by(
                referral_id=referral_id
            ).first()
            if referral:
                if referral.referrer_customer_id == customer_id:
                    referral.referrer_credited_at = datetime.utcnow()
                elif referral.referee_customer_id == customer_id:
                    referral.referee_credited_at = datetime.utcnow()
        
        self.db.commit()
        
        # Invalidate cache
        if self.redis:
            self.redis.delete(f"profile:{customer_id}")
        
        logger.info(
            f"Awarded ${amount} credits to customer {customer_id}",
            extra={
                "customer_id": customer_id,
                "amount": float(amount),
                "source": source,
                "new_total": float(new_total)
            }
        )
        
        return {
            "previous_total": float(previous_total),
            "amount_awarded": float(amount),
            "new_total": float(new_total),
            "source": source
        }
    
    def apply_credits(
        self,
        customer_id: str,
        amount: Decimal,
        booking_id: str
    ) -> Dict[str, Any]:
        """
        Apply credits to a booking.
        
        Args:
            customer_id: Customer using credits
            amount: Amount to apply
            booking_id: Associated booking
        
        Returns:
            Dict with credits applied and remaining
        """
        customer = self.db.query(CustomerProfile).filter_by(
            customer_id=customer_id
        ).first()
        
        if not customer:
            raise ValueError(f"Customer not found: {customer_id}")
        
        available = self.get_customer_credits(customer_id).available_credits
        
        if amount > available:
            raise ValueError(f"Insufficient credits. Available: {available}, Requested: {amount}")
        
        # Update used credits
        current_used = Decimal(str(
            customer.credits_used or customer.referral_credits_used or 0
        ))
        new_used = current_used + amount
        
        customer.credits_used = new_used
        customer.referral_credits_used = new_used
        
        self.db.commit()
        
        # Invalidate cache
        if self.redis:
            self.redis.delete(f"profile:{customer_id}")
        
        return {
            "credits_applied": float(amount),
            "credits_remaining": float(available - amount),
            "booking_id": booking_id
        }
    
    def _generate_referral_code(self, customer_id: str) -> str:
        """Generate unique referral code for customer."""
        hash_input = f"{customer_id}:heritage_africa:gift"
        hash_bytes = hashlib.sha256(hash_input.encode()).digest()[:6]
        code = hash_bytes.hex().upper()[:8]
        return f"GIFT{code}"
    
    # =========================================================================
    # REFERRAL MANAGEMENT
    # =========================================================================
    
    def validate_referral_code(
        self,
        referral_code: str,
        referee_email: str
    ) -> Dict[str, Any]:
        """
        Validate a referral code before applying.
        
        Checks:
        - Code exists and is valid
        - Referee is not the referrer (self-referral)
        - Referee hasn't already used a referral code
        """
        # Find customer with this referral code
        referrer = self.db.query(CustomerProfile).filter_by(
            referral_code=referral_code
        ).first()
        
        if not referrer:
            return {
                "valid": False,
                "error_message": "Invalid referral code"
            }
        
        # Check for self-referral
        referee = self.db.query(CustomerProfile).filter_by(
            email=referee_email
        ).first()
        
        if referee and referee.customer_id == referrer.customer_id:
            return {
                "valid": False,
                "error_message": "Cannot use your own referral code"
            }
        
        # Check if referee already has a referral
        if referee:
            existing_referral = self.db.query(Referral).filter_by(
                referee_customer_id=referee.customer_id
            ).first()
            if existing_referral:
                return {
                    "valid": False,
                    "error_message": "You have already used a referral code"
                }
        
        return {
            "valid": True,
            "referrer_customer_id": referrer.customer_id,
            "referrer_first_name": referrer.first_name,
            "credit_amount": float(self.REFERRAL_CREDIT_AMOUNT)
        }
    
    def create_referral(
        self,
        referrer_customer_id: str,
        referee_customer_id: str,
        referral_code: str,
        source_channel: str = None
    ) -> Referral:
        """
        Create a referral record when referee signs up.
        """
        referral = Referral(
            referrer_customer_id=referrer_customer_id,
            referee_customer_id=referee_customer_id,
            referral_code=referral_code,
            status='joined',
            credit_amount=self.REFERRAL_CREDIT_AMOUNT,
            campaign_id='gift_of_africa',
            source_channel=source_channel,
            referee_joined_at=datetime.utcnow()
        )
        
        self.db.add(referral)
        self.db.commit()
        
        return referral
    
    def complete_referral(
        self,
        referral_id: str,
        booking_id: str
    ) -> Dict[str, Any]:
        """
        Complete a referral and award credits to both parties.
        
        Called when referee completes a booking.
        """
        referral = self.db.query(Referral).filter_by(
            referral_id=referral_id
        ).first()
        
        if not referral:
            raise ValueError(f"Referral not found: {referral_id}")
        
        if referral.status == 'credited':
            raise ValueError("Referral already completed")
        
        credit_amount = referral.credit_amount
        
        # Award to referrer
        referrer_result = self.award_credit(
            customer_id=referral.referrer_customer_id,
            amount=credit_amount,
            source='referral',
            referral_id=referral_id
        )
        
        # Award to referee
        referee_result = self.award_credit(
            customer_id=referral.referee_customer_id,
            amount=credit_amount,
            source='referral',
            referral_id=referral_id
        )
        
        # Update referral status
        referral.status = 'credited'
        referral.referee_booked_at = datetime.utcnow()
        referral.booking_id = booking_id
        
        self.db.commit()
        
        return {
            "referral_id": referral_id,
            "referrer_credited": True,
            "referee_credited": True,
            "credit_amount": float(credit_amount),
            "referrer_new_total": referrer_result["new_total"],
            "referee_new_total": referee_result["new_total"]
        }
    
    def get_referral_by_referee(self, customer_id: str) -> Optional[Referral]:
        """Get pending referral where this customer is the referee."""
        return self.db.query(Referral).filter(
            Referral.referee_customer_id == customer_id,
            Referral.status == 'joined'
        ).first()
    
    # =========================================================================
    # HOLD MANAGEMENT
    # =========================================================================
    
    def create_hold(
        self,
        customer_id: str,
        departure_id: str,
        traveler_count: int = 1
    ) -> HoldSummary:
        """
        Create a 7-day free hold on a departure.
        
        Validates:
        - Departure has available spots
        - Customer doesn't already have an active hold on this departure
        """
        # Check for existing hold
        existing = self.db.query(Hold).filter(
            Hold.customer_id == customer_id,
            Hold.departure_id == departure_id,
            Hold.hold_status.in_(['active', 'challenged'])
        ).first()
        
        if existing:
            raise ValueError("You already have an active hold on this departure")
        
        # Check availability
        departure = self.db.query(Departure).filter_by(
            departure_id=departure_id
        ).first()
        
        if not departure:
            raise ValueError("Departure not found")
        
        available = departure.capacity - departure.booked_count - departure.held_count
        if available < traveler_count:
            raise ValueError(f"Only {available} spots available")
        
        # Get tier info
        tier = self.db.query(TripTier).filter_by(
            tier_id=departure.tier_id
        ).first()
        
        # Create hold
        expires_at = datetime.utcnow() + timedelta(days=self.FREE_HOLD_DAYS)
        
        hold = Hold(
            customer_id=customer_id,
            departure_id=departure_id,
            traveler_count=traveler_count,
            hold_type='free',
            hold_status='active',
            expires_at=expires_at
        )
        
        self.db.add(hold)
        
        # Update departure held count
        departure.held_count += traveler_count
        
        self.db.commit()
        
        return self._build_hold_summary(hold, departure, tier)
    
    def challenge_hold(
        self,
        hold_id: str,
        challenger_customer_id: str,
        deposit_amount: Decimal
    ) -> HoldSummary:
        """
        Challenge an existing hold with a deposit.
        
        Original holder has 48 hours to respond with their own deposit.
        """
        hold = self.db.query(Hold).filter_by(hold_id=hold_id).first()
        
        if not hold:
            raise ValueError("Hold not found")
        
        if hold.hold_status != 'active':
            raise ValueError(f"Hold is not active (status: {hold.hold_status})")
        
        if hold.customer_id == challenger_customer_id:
            raise ValueError("Cannot challenge your own hold")
        
        if hold.challenger_customer_id:
            raise ValueError("Hold already has a challenger")
        
        # Update hold with challenge
        hold.hold_status = 'challenged'
        hold.hold_type = 'challenged'
        hold.challenger_customer_id = challenger_customer_id
        hold.challenge_deposit_amount = deposit_amount
        hold.challenge_timestamp = datetime.utcnow()
        hold.challenge_expires_at = datetime.utcnow() + timedelta(
            hours=self.CHALLENGE_RESPONSE_HOURS
        )
        
        self.db.commit()
        
        # Get departure and tier for summary
        departure = self.db.query(Departure).filter_by(
            departure_id=hold.departure_id
        ).first()
        tier = self.db.query(TripTier).filter_by(
            tier_id=departure.tier_id
        ).first()
        
        return self._build_hold_summary(hold, departure, tier)
    
    def get_active_holds(self, customer_id: str) -> List[HoldSummary]:
        """Get all active holds for a customer."""
        holds = self.db.query(Hold).filter(
            Hold.customer_id == customer_id,
            Hold.hold_status.in_(['active', 'challenged'])
        ).all()
        
        results = []
        for hold in holds:
            departure = self.db.query(Departure).filter_by(
                departure_id=hold.departure_id
            ).first()
            tier = self.db.query(TripTier).filter_by(
                tier_id=departure.tier_id
            ).first()
            results.append(self._build_hold_summary(hold, departure, tier))
        
        return results
    
    def get_expiring_holds(
        self,
        within_hours: int = 24,
        reminder_sent: bool = None
    ) -> List[HoldSummary]:
        """Get holds expiring within specified hours."""
        cutoff = datetime.utcnow() + timedelta(hours=within_hours)
        
        query = self.db.query(Hold).filter(
            Hold.hold_status == 'active',
            Hold.expires_at <= cutoff,
            Hold.expires_at > datetime.utcnow()
        )
        
        if reminder_sent is not None:
            query = query.filter(Hold.final_reminder_sent == reminder_sent)
        
        holds = query.all()
        
        results = []
        for hold in holds:
            departure = self.db.query(Departure).filter_by(
                departure_id=hold.departure_id
            ).first()
            tier = self.db.query(TripTier).filter_by(
                tier_id=departure.tier_id
            ).first()
            results.append(self._build_hold_summary(hold, departure, tier))
        
        return results
    
    def get_expired_holds(self) -> List[HoldSummary]:
        """Get holds that have expired and need processing."""
        holds = self.db.query(Hold).filter(
            Hold.hold_status.in_(['active', 'challenged']),
            Hold.expires_at <= datetime.utcnow()
        ).all()
        
        results = []
        for hold in holds:
            departure = self.db.query(Departure).filter_by(
                departure_id=hold.departure_id
            ).first()
            tier = self.db.query(TripTier).filter_by(
                tier_id=departure.tier_id
            ).first()
            results.append(self._build_hold_summary(hold, departure, tier))
        
        return results
    
    def award_hold_to_challenger(self, hold_id: str) -> Dict[str, Any]:
        """Transfer hold to challenger after original holder fails to respond."""
        hold = self.db.query(Hold).filter_by(hold_id=hold_id).first()
        
        if not hold or not hold.challenger_customer_id:
            raise ValueError("Hold not found or has no challenger")
        
        original_holder_id = hold.customer_id
        challenger_id = hold.challenger_customer_id
        
        # Update hold to new owner
        hold.customer_id = challenger_id
        hold.hold_status = 'active'
        hold.hold_type = 'free'  # Reset since they paid deposit
        hold.challenger_customer_id = None
        hold.challenge_deposit_amount = None
        hold.challenge_timestamp = None
        hold.challenge_expires_at = None
        hold.expires_at = datetime.utcnow() + timedelta(days=self.FREE_HOLD_DAYS)
        hold.resolved_at = datetime.utcnow()
        hold.resolution = 'challenger_won'
        
        self.db.commit()
        
        return {
            "hold_id": hold_id,
            "resolution": "challenger_won",
            "new_holder_customer_id": challenger_id,
            "original_holder_id": original_holder_id
        }
    
    def expire_hold(self, hold_id: str) -> Dict[str, Any]:
        """Mark hold as expired (no challenger scenario)."""
        hold = self.db.query(Hold).filter_by(hold_id=hold_id).first()
        
        if not hold:
            raise ValueError("Hold not found")
        
        # Update departure held count
        departure = self.db.query(Departure).filter_by(
            departure_id=hold.departure_id
        ).first()
        departure.held_count -= hold.traveler_count
        
        # Update hold
        hold.hold_status = 'expired'
        hold.resolved_at = datetime.utcnow()
        hold.resolution = 'expired'
        
        self.db.commit()
        
        return {
            "hold_id": hold_id,
            "hold_status": "expired",
            "spots_released": hold.traveler_count,
            "departure_id": hold.departure_id
        }
    
    def convert_hold_to_booking(
        self,
        hold_id: str,
        payment_reference: str
    ) -> Dict[str, Any]:
        """Convert hold to booking after deposit payment."""
        hold = self.db.query(Hold).filter_by(hold_id=hold_id).first()
        
        if not hold:
            raise ValueError("Hold not found")
        
        # Update departure counts
        departure = self.db.query(Departure).filter_by(
            departure_id=hold.departure_id
        ).first()
        departure.held_count -= hold.traveler_count
        departure.booked_count += hold.traveler_count
        
        # Update hold
        hold.hold_status = 'converted'
        hold.resolved_at = datetime.utcnow()
        hold.resolution = 'converted'
        
        self.db.commit()
        
        # Generate booking ID (would normally create booking record)
        import uuid
        booking_id = str(uuid.uuid4())
        
        return {
            "hold_id": hold_id,
            "hold_status": "converted",
            "booking_id": booking_id,
            "converted_at": datetime.utcnow().isoformat()
        }
    
    def _build_hold_summary(
        self,
        hold: Hold,
        departure: Departure,
        tier: TripTier
    ) -> HoldSummary:
        """Build HoldSummary from database objects."""
        now = datetime.utcnow()
        hours_until_expiry = max(0, int((hold.expires_at - now).total_seconds() / 3600))
        
        hours_to_respond = None
        if hold.challenge_expires_at:
            hours_to_respond = max(0, int((hold.challenge_expires_at - now).total_seconds() / 3600))
        
        return HoldSummary(
            hold_id=str(hold.hold_id),
            customer_id=str(hold.customer_id),
            departure_id=str(hold.departure_id),
            traveler_count=hold.traveler_count,
            hold_type=hold.hold_type,
            hold_status=hold.hold_status,
            created_at=hold.created_at,
            expires_at=hold.expires_at,
            hours_until_expiry=hours_until_expiry,
            is_challenged=hold.challenger_customer_id is not None,
            challenger_customer_id=str(hold.challenger_customer_id) if hold.challenger_customer_id else None,
            challenge_expires_at=hold.challenge_expires_at,
            hours_to_respond=hours_to_respond,
            destination=departure.primary_destination,
            departure_date=departure.departure_date.isoformat(),
            tier_name=tier.tier_name,
            tier_id=str(tier.tier_id),
            base_price=tier.base_price
        )
    
    # =========================================================================
    # PRICING CALCULATIONS
    # =========================================================================
    
    def calculate_pricing(
        self,
        tier_id: str,
        customer_id: str,
        travelers: int = 1,
        departure_id: str = None
    ) -> PricingCalculation:
        """
        Calculate pricing with tier-based credit caps and BNPL options.
        
        CRITICAL: BNPL eligibility is gated by config.features.enable_bnpl.
        When False (WeTravel fallback), always returns bnpl_eligible=False.
        
        Credit caps:
        - Community/Silver: 100% (can cover entire trip)
        - Gold: 50% (BOGO for couples)
        - Diamond: 30% (maintains premium positioning)
        """
        from config.settings import config
        
        # Get tier
        tier = self.db.query(TripTier).filter_by(tier_id=tier_id).first()
        if not tier:
            raise ValueError("Tier not found")
        
        # Get base price (check for departure override)
        base_price = tier.base_price
        if departure_id:
            departure = self.db.query(Departure).filter_by(
                departure_id=departure_id
            ).first()
            if departure and departure.price_override:
                base_price = departure.price_override
        
        total_base = base_price * travelers
        
        # Get customer credits
        credits = self.get_customer_credits(customer_id)
        available = credits.available_credits
        
        # Calculate max applicable based on tier cap
        max_applicable = total_base * tier.max_credit_application_pct
        credits_to_apply = min(available, max_applicable)
        
        # Final pricing
        subtotal = total_base - credits_to_apply
        balance = subtotal - tier.deposit_amount
        
        # Get customer for BNPL eligibility
        customer = self.db.query(CustomerProfile).filter_by(
            customer_id=customer_id
        ).first()
        
        # BNPL options - GATED BY FEATURE FLAG
        # When enable_bnpl is False, always return bnpl_eligible=False
        # This prevents customer confusion when WeTravel (no BNPL) is active
        bnpl_eligible = False
        bnpl_options = None
        
        if config.features.enable_bnpl:
            # Only check customer eligibility if feature is enabled
            bnpl_eligible = (
                customer.country in self.BNPL_ELIGIBLE_COUNTRIES and
                customer.country not in self.GCC_COUNTRIES and
                subtotal > 3000
            )
            
            if bnpl_eligible:
                bnpl_options = {
                    "klarna_4_payments": round(float(subtotal) / 4, 2),
                    "affirm_3_months": round(float(subtotal) / 3, 2),
                    "affirm_6_months": round(float(subtotal) / 6, 2),
                    "affirm_12_months": round(float(subtotal) / 12, 2)
                }
        # else: bnpl_eligible stays False, bnpl_options stays None
        
        # Per-day framing (NOT gated by feature flag - this is budgeting math, not BNPL)
        per_day = None
        if departure_id:
            departure = self.db.query(Departure).filter_by(
                departure_id=departure_id
            ).first()
            if departure:
                from datetime import date
                days = (departure.departure_date - date.today()).days
                if days > 90:
                    per_day_cost = float(subtotal) / days
                    per_day = {
                        "days_until_departure": days,
                        "per_day_cost": round(per_day_cost, 2),
                        "message": f"That's just ${per_day_cost:.2f} per day until your departure"
                    }
        
        # Generate messaging
        credit_message = self._get_credit_message(credits_to_apply, total_base, tier)
        
        return PricingCalculation(
            tier_id=str(tier.tier_id),
            tier_name=tier.tier_name,
            series=tier.series,
            base_price_per_person=base_price,
            total_base_price=total_base,
            travelers=travelers,
            available_credits=available,
            credit_cap_percentage=tier.max_credit_application_pct,
            max_applicable_credits=max_applicable,
            credits_to_apply=credits_to_apply,
            credits_remaining_after=available - credits_to_apply,
            subtotal_after_credits=subtotal,
            deposit_required=tier.deposit_amount,
            balance_due=balance,
            bnpl_eligible=bnpl_eligible,
            bnpl_options=bnpl_options,
            per_day_framing=per_day,
            credit_message=credit_message,
            tier_message=tier.value_proposition
        )
    
    def _get_credit_message(
        self,
        credits_applied: Decimal,
        total_price: Decimal,
        tier: TripTier
    ) -> str:
        """Generate appropriate credit messaging."""
        if credits_applied == 0:
            return ""
        
        savings_pct = (credits_applied / total_price) * 100
        return f"Your ${credits_applied:.0f} in credits saves you {savings_pct:.0f}% on your {tier.tier_name} experience"
    
    # =========================================================================
    # UNIFIED PROFILE
    # =========================================================================
    
    async def get_unified_profile(
        self,
        customer_id: str = None,
        email: str = None,
        phone: str = None,
        skip_cache: bool = False
    ) -> UnifiedCustomerProfile:
        """
        Assemble complete customer profile from all data sources.
        
        This is the main method called by the message handler to get
        full customer context for TravelAdvisorAgent.
        """
        # Check cache first
        cache_key = f"profile:{customer_id or email or phone}"
        if not skip_cache and self.redis:
            cached = self.redis.get(cache_key)
            if cached:
                logger.debug(f"Profile cache hit: {cache_key}")
                return UnifiedCustomerProfile(**json.loads(cached))
        
        # Resolve customer_id if only email/phone provided
        if not customer_id:
            customer_id = await self._resolve_customer_id(email, phone)
        
        if not customer_id:
            # New customer - return minimal profile
            return self._create_new_customer_profile(email, phone)
        
        # Fetch from all sources
        postgres_data = self._fetch_postgres_profile(customer_id)
        dynamo_data = await self._fetch_booking_history(customer_id, email, phone)
        credits = self.get_customer_credits(customer_id)
        holds = self.get_active_holds(customer_id)
        waitlist = self._get_waitlist_positions(customer_id)
        
        # Assemble unified profile
        profile = self._assemble_profile(
            customer_id=customer_id,
            postgres_data=postgres_data,
            dynamo_data=dynamo_data,
            credit_summary=credits,
            active_holds=holds,
            waitlist_positions=waitlist
        )
        
        # Cache for 15 minutes
        if self.redis:
            self.redis.setex(
                cache_key,
                900,  # 15 minutes
                json.dumps(profile.to_dict())
            )
        
        return profile
    
    async def _resolve_customer_id(
        self,
        email: str = None,
        phone: str = None
    ) -> Optional[str]:
        """Resolve customer_id from email or phone."""
        if email:
            customer = self.db.query(CustomerProfile).filter_by(
                email=email
            ).first()
            if customer:
                return str(customer.customer_id)
        
        if phone:
            customer = self.db.query(CustomerProfile).filter_by(
                phone=phone
            ).first()
            if customer:
                return str(customer.customer_id)
        
        return None
    
    def _fetch_postgres_profile(self, customer_id: str) -> dict:
        """Fetch profile data from PostgreSQL."""
        customer = self.db.query(CustomerProfile).filter_by(
            customer_id=customer_id
        ).first()
        
        if not customer:
            return {}
        
        return {
            "customer_id": str(customer.customer_id),
            "email": customer.email,
            "phone": customer.phone,
            "first_name": customer.first_name,
            "last_name": customer.last_name,
            "preferred_name": customer.preferred_name,
            "country": customer.country,
            "state_province": customer.state_province,
            "city": customer.city,
            "timezone": customer.timezone,
            "primary_persona": customer.primary_persona,
            "secondary_personas": customer.secondary_personas or [],
            "revealed_situation": customer.revealed_situation or {},
            "identified_interests": customer.identified_interests or [],
            "identified_concerns": customer.identified_concerns or [],
            "brand_affinity": customer.brand_affinity,
            "brand_affinity_confidence": float(customer.brand_affinity_confidence) if customer.brand_affinity_confidence else None,
            "trip_intent_stage": customer.trip_intent_stage,
            "intended_destinations": customer.intended_destinations or [],
            "intended_travel_dates": customer.intended_travel_dates,
            "intended_party_size": customer.intended_party_size,
            "intended_budget_range": customer.intended_budget_range,
            "interaction_count": customer.interaction_count or 0,
            "first_interaction_at": customer.first_interaction_at,
            "last_interaction_at": customer.last_interaction_at,
            "channel_preference": customer.channel_preference,
            "total_bookings": customer.total_bookings or 0,
            "total_revenue": Decimal(str(customer.total_revenue or 0))
        }
    
    async def _fetch_booking_history(
        self,
        customer_id: str,
        email: str = None,
        phone: str = None
    ) -> dict:
        """Fetch booking history from DynamoDB."""
        bookings = []
        
        try:
            # Try customer_id first
            response = self.bookings_table.query(
                KeyConditionExpression=Key('customer_id').eq(customer_id)
            )
            bookings = response.get('Items', [])
            
            # Fallback to email GSI if no results
            if not bookings and email:
                response = self.bookings_table.query(
                    IndexName='email-index',
                    KeyConditionExpression=Key('email').eq(email)
                )
                bookings = response.get('Items', [])
            
            # Fallback to phone GSI
            if not bookings and phone:
                response = self.bookings_table.query(
                    IndexName='phone-index',
                    KeyConditionExpression=Key('phone').eq(phone)
                )
                bookings = response.get('Items', [])
                
        except Exception as e:
            logger.warning(f"DynamoDB query failed: {e}")
        
        # Process bookings
        completed = [b for b in bookings if b.get('status') == 'completed']
        upcoming = [b for b in bookings if b.get('status') in ['confirmed', 'paid']]
        
        # Determine preferred tier
        tiers = [b.get('accommodation_tier') for b in completed if b.get('accommodation_tier')]
        preferred_tier = max(set(tiers), key=tiers.count) if tiers else None
        
        # Determine preferred destinations
        destinations = [b.get('destination_country') for b in completed if b.get('destination_country')]
        preferred_destinations = list(set(destinations))
        
        # Most recent trip
        most_recent = max(completed, key=lambda x: x.get('departure_date', '')) if completed else None
        
        return {
            "booking_history": bookings,
            "completed_bookings": completed,
            "upcoming_trips": upcoming,
            "total_bookings": len(completed),
            "total_revenue": sum(Decimal(str(b.get('total_value', 0))) for b in completed),
            "most_recent_trip": most_recent,
            "preferred_tier": preferred_tier,
            "preferred_destinations": preferred_destinations
        }
    
    def _get_waitlist_positions(self, customer_id: str) -> List[dict]:
        """Get customer's waitlist positions."""
        entries = self.db.query(Waitlist).filter(
            Waitlist.customer_id == customer_id,
            Waitlist.status.in_(['waiting', 'notified'])
        ).all()
        
        results = []
        for entry in entries:
            departure = self.db.query(Departure).filter_by(
                departure_id=entry.departure_id
            ).first()
            tier = self.db.query(TripTier).filter_by(
                tier_id=departure.tier_id
            ).first() if departure else None
            
            results.append({
                "waitlist_id": str(entry.waitlist_id),
                "departure_id": str(entry.departure_id),
                "position": entry.position,
                "status": entry.status,
                "destination": departure.primary_destination if departure else None,
                "departure_date": departure.departure_date.isoformat() if departure else None,
                "tier_name": tier.tier_name if tier else None
            })
        
        return results
    
    def _create_new_customer_profile(
        self,
        email: str = None,
        phone: str = None
    ) -> UnifiedCustomerProfile:
        """Create minimal profile for new customer."""
        return UnifiedCustomerProfile(
            customer_id=None,
            email=email,
            phone=phone,
            first_name=None,
            last_name=None,
            preferred_name=None,
            country=None,
            state_province=None,
            city=None,
            timezone=None,
            is_new_customer=True,
            is_warm_lead=False,
            is_past_traveler=False,
            is_repeat_traveler=False,
            has_upcoming_trip=False,
            interaction_count=0,
            first_interaction_at=None,
            last_interaction_at=None,
            channel_preference=None,
            primary_persona=None,
            secondary_personas=[],
            revealed_situation={},
            identified_interests=[],
            identified_concerns=[],
            brand_affinity=None,
            brand_affinity_confidence=None,
            trip_intent_stage=None,
            intended_destinations=[],
            intended_travel_dates=None,
            intended_party_size=None,
            intended_budget_range=None,
            booking_history=[],
            total_bookings=0,
            total_revenue=Decimal('0'),
            most_recent_trip=None,
            upcoming_trips=[],
            preferred_tier=None,
            preferred_destinations=[],
            credit_summary=CreditSummary(
                customer_id='',
                total_credits=Decimal('0'),
                pending_credits=Decimal('0'),
                credits_used=Decimal('0'),
                available_credits=Decimal('0'),
                referral_code='',
                referral_url='',
                referral_count=0,
                pending_referrals=0
            ),
            active_holds=[],
            waitlist_positions=[],
            data_sources_used=['none'],
            profile_freshness='new'
        )
    
    def _assemble_profile(
        self,
        customer_id: str,
        postgres_data: dict,
        dynamo_data: dict,
        credit_summary: CreditSummary,
        active_holds: List[HoldSummary],
        waitlist_positions: List[dict]
    ) -> UnifiedCustomerProfile:
        """Assemble all data into unified profile."""
        
        # Determine customer segment
        has_bookings = dynamo_data.get('total_bookings', 0) > 0
        has_upcoming = len(dynamo_data.get('upcoming_trips', [])) > 0
        is_repeat = dynamo_data.get('total_bookings', 0) >= 2
        has_interactions = postgres_data.get('interaction_count', 0) > 0
        
        return UnifiedCustomerProfile(
            customer_id=customer_id,
            email=postgres_data.get('email'),
            phone=postgres_data.get('phone'),
            first_name=postgres_data.get('first_name'),
            last_name=postgres_data.get('last_name'),
            preferred_name=postgres_data.get('preferred_name'),
            country=postgres_data.get('country'),
            state_province=postgres_data.get('state_province'),
            city=postgres_data.get('city'),
            timezone=postgres_data.get('timezone'),
            is_new_customer=not has_interactions and not has_bookings,
            is_warm_lead=has_interactions and not has_bookings,
            is_past_traveler=has_bookings,
            is_repeat_traveler=is_repeat,
            has_upcoming_trip=has_upcoming,
            interaction_count=postgres_data.get('interaction_count', 0),
            first_interaction_at=postgres_data.get('first_interaction_at'),
            last_interaction_at=postgres_data.get('last_interaction_at'),
            channel_preference=postgres_data.get('channel_preference'),
            primary_persona=postgres_data.get('primary_persona'),
            secondary_personas=postgres_data.get('secondary_personas', []),
            revealed_situation=postgres_data.get('revealed_situation', {}),
            identified_interests=postgres_data.get('identified_interests', []),
            identified_concerns=postgres_data.get('identified_concerns', []),
            brand_affinity=postgres_data.get('brand_affinity'),
            brand_affinity_confidence=postgres_data.get('brand_affinity_confidence'),
            trip_intent_stage=postgres_data.get('trip_intent_stage'),
            intended_destinations=postgres_data.get('intended_destinations', []),
            intended_travel_dates=postgres_data.get('intended_travel_dates'),
            intended_party_size=postgres_data.get('intended_party_size'),
            intended_budget_range=postgres_data.get('intended_budget_range'),
            booking_history=dynamo_data.get('booking_history', []),
            total_bookings=dynamo_data.get('total_bookings', 0),
            total_revenue=dynamo_data.get('total_revenue', Decimal('0')),
            most_recent_trip=dynamo_data.get('most_recent_trip'),
            upcoming_trips=dynamo_data.get('upcoming_trips', []),
            preferred_tier=dynamo_data.get('preferred_tier'),
            preferred_destinations=dynamo_data.get('preferred_destinations', []),
            credit_summary=credit_summary,
            active_holds=active_holds,
            waitlist_positions=waitlist_positions,
            data_sources_used=self._determine_data_sources(postgres_data, dynamo_data),
            profile_freshness='fresh'
        )
    
    def _determine_data_sources(self, postgres_data: dict, dynamo_data: dict) -> List[str]:
        """Determine which data sources contributed to profile."""
        sources = []
        if postgres_data:
            sources.append('postgresql')
        if dynamo_data.get('booking_history'):
            sources.append('dynamodb')
        return sources if sources else ['none']
```

---

# FLASK API ENDPOINTS

```python
# api/routes/customer.py

"""
Customer profile and Gift of Africa API endpoints.
"""

from flask import Blueprint, request, jsonify
from services.customer_profile_service import CustomerProfileService
from middleware.correlation import get_correlation_id
from config.error_codes import get_error_response
import logging
import time

customer_bp = Blueprint('customer', __name__)
logger = logging.getLogger(__name__)

# Initialize service (injected at app startup)
profile_service: CustomerProfileService = None


def init_service(service: CustomerProfileService):
    global profile_service
    profile_service = service


@customer_bp.route('/api/v1/customer/<customer_id>/credits', methods=['GET'])
def get_credits(customer_id: str):
    """Get credit summary for customer."""
    correlation_id = get_correlation_id()
    
    try:
        credits = profile_service.get_customer_credits(customer_id)
        
        return jsonify({
            "success": True,
            "correlation_id": correlation_id,
            "data": credits.to_dict()
        }), 200
        
    except ValueError as e:
        return get_error_response("SESSION_NOT_FOUND", correlation_id, str(e))
    except Exception as e:
        logger.exception(f"Error getting credits: {correlation_id}")
        return get_error_response("INTERNAL_ERROR", correlation_id, str(e))


@customer_bp.route('/api/v1/customer/<customer_id>/award-credit', methods=['POST'])
def award_credit(customer_id: str):
    """Award credits to customer."""
    correlation_id = get_correlation_id()
    
    try:
        data = request.get_json()
        
        result = profile_service.award_credit(
            customer_id=customer_id,
            amount=Decimal(str(data['amount'])),
            source=data['source'],
            referral_id=data.get('referral_id')
        )
        
        return jsonify({
            "success": True,
            "correlation_id": correlation_id,
            "data": result
        }), 200
        
    except ValueError as e:
        return get_error_response("INVALID_REQUEST", correlation_id, str(e))
    except Exception as e:
        logger.exception(f"Error awarding credit: {correlation_id}")
        return get_error_response("INTERNAL_ERROR", correlation_id, str(e))


@customer_bp.route('/api/v1/pricing/calculate', methods=['GET'])
def calculate_pricing():
    """Calculate pricing with credits and BNPL."""
    correlation_id = get_correlation_id()
    
    try:
        tier_id = request.args.get('tier_id')
        customer_id = request.args.get('customer_id')
        travelers = int(request.args.get('travelers', 1))
        departure_id = request.args.get('departure_id')
        
        if not tier_id or not customer_id:
            return get_error_response(
                "MISSING_REQUIRED_FIELD", correlation_id,
                "tier_id and customer_id are required"
            )
        
        pricing = profile_service.calculate_pricing(
            tier_id=tier_id,
            customer_id=customer_id,
            travelers=travelers,
            departure_id=departure_id
        )
        
        return jsonify({
            "success": True,
            "correlation_id": correlation_id,
            "data": pricing.to_dict()
        }), 200
        
    except ValueError as e:
        return get_error_response("INVALID_REQUEST", correlation_id, str(e))
    except Exception as e:
        logger.exception(f"Error calculating pricing: {correlation_id}")
        return get_error_response("INTERNAL_ERROR", correlation_id, str(e))


@customer_bp.route('/api/v1/holds/create', methods=['POST'])
def create_hold():
    """Create 7-day free hold."""
    correlation_id = get_correlation_id()
    
    try:
        data = request.get_json()
        
        hold = profile_service.create_hold(
            customer_id=data['customer_id'],
            departure_id=data['departure_id'],
            traveler_count=data.get('traveler_count', 1)
        )
        
        return jsonify({
            "success": True,
            "correlation_id": correlation_id,
            "data": hold.to_dict()
        }), 200
        
    except ValueError as e:
        error_code = "DEPARTURE_FULL" if "spots" in str(e).lower() else "INVALID_REQUEST"
        return get_error_response(error_code, correlation_id, str(e))
    except Exception as e:
        logger.exception(f"Error creating hold: {correlation_id}")
        return get_error_response("INTERNAL_ERROR", correlation_id, str(e))


@customer_bp.route('/api/v1/holds/<hold_id>/challenge', methods=['POST'])
def challenge_hold(hold_id: str):
    """Challenge existing hold with deposit."""
    correlation_id = get_correlation_id()
    
    try:
        data = request.get_json()
        
        hold = profile_service.challenge_hold(
            hold_id=hold_id,
            challenger_customer_id=data['challenger_customer_id'],
            deposit_amount=Decimal(str(data['deposit_amount']))
        )
        
        return jsonify({
            "success": True,
            "correlation_id": correlation_id,
            "data": hold.to_dict()
        }), 200
        
    except ValueError as e:
        if "already" in str(e).lower():
            error_code = "HOLD_ALREADY_CHALLENGED"
        elif "not found" in str(e).lower():
            error_code = "HOLD_NOT_FOUND"
        else:
            error_code = "INVALID_REQUEST"
        return get_error_response(error_code, correlation_id, str(e))
    except Exception as e:
        logger.exception(f"Error challenging hold: {correlation_id}")
        return get_error_response("INTERNAL_ERROR", correlation_id, str(e))


@customer_bp.route('/api/v1/holds/<hold_id>/status', methods=['GET'])
def get_hold_status(hold_id: str):
    """Get hold status."""
    correlation_id = get_correlation_id()
    
    try:
        # Implementation would fetch specific hold
        # For brevity, showing the pattern
        return jsonify({
            "success": True,
            "correlation_id": correlation_id,
            "data": {"hold_id": hold_id, "status": "active"}
        }), 200
        
    except Exception as e:
        logger.exception(f"Error getting hold: {correlation_id}")
        return get_error_response("INTERNAL_ERROR", correlation_id, str(e))


@customer_bp.route('/api/v1/holds/expiring', methods=['GET'])
def get_expiring_holds():
    """Get holds expiring within specified hours."""
    correlation_id = get_correlation_id()
    
    try:
        within_hours = int(request.args.get('within_hours', 24))
        reminder_sent = request.args.get('reminder_sent')
        if reminder_sent is not None:
            reminder_sent = reminder_sent.lower() == 'true'
        
        holds = profile_service.get_expiring_holds(
            within_hours=within_hours,
            reminder_sent=reminder_sent
        )
        
        return jsonify({
            "success": True,
            "correlation_id": correlation_id,
            "data": {
                "holds": [h.to_dict() for h in holds],
                "count": len(holds)
            }
        }), 200
        
    except Exception as e:
        logger.exception(f"Error getting expiring holds: {correlation_id}")
        return get_error_response("INTERNAL_ERROR", correlation_id, str(e))


@customer_bp.route('/api/v1/holds/expired', methods=['GET'])
def get_expired_holds():
    """Get expired holds for processing."""
    correlation_id = get_correlation_id()
    
    try:
        holds = profile_service.get_expired_holds()
        
        return jsonify({
            "success": True,
            "correlation_id": correlation_id,
            "data": {
                "holds": [h.to_dict() for h in holds],
                "count": len(holds)
            }
        }), 200
        
    except Exception as e:
        logger.exception(f"Error getting expired holds: {correlation_id}")
        return get_error_response("INTERNAL_ERROR", correlation_id, str(e))


@customer_bp.route('/api/v1/referrals/validate-code', methods=['POST'])
def validate_referral_code():
    """Validate referral code."""
    correlation_id = get_correlation_id()
    
    try:
        data = request.get_json()
        
        result = profile_service.validate_referral_code(
            referral_code=data['referral_code'],
            referee_email=data['referee_email']
        )
        
        return jsonify({
            "success": True,
            "correlation_id": correlation_id,
            "data": result
        }), 200
        
    except Exception as e:
        logger.exception(f"Error validating code: {correlation_id}")
        return get_error_response("INTERNAL_ERROR", correlation_id, str(e))


@customer_bp.route('/api/v1/referrals/<referral_id>/complete', methods=['POST'])
def complete_referral(referral_id: str):
    """Complete referral and award credits."""
    correlation_id = get_correlation_id()
    
    try:
        data = request.get_json()
        
        result = profile_service.complete_referral(
            referral_id=referral_id,
            booking_id=data['booking_id']
        )
        
        return jsonify({
            "success": True,
            "correlation_id": correlation_id,
            "data": result
        }), 200
        
    except ValueError as e:
        return get_error_response("INVALID_REQUEST", correlation_id, str(e))
    except Exception as e:
        logger.exception(f"Error completing referral: {correlation_id}")
        return get_error_response("INTERNAL_ERROR", correlation_id, str(e))
```

---

# VERIFICATION CHECKLIST

```
CREDIT MANAGEMENT
[ ] get_customer_credits returns accurate balances
[ ] award_credit updates both old and new field names
[ ] apply_credits validates available balance
[ ] Referral code generation is deterministic
[ ] Cache invalidation on credit changes

REFERRAL MANAGEMENT
[ ] validate_referral_code catches self-referral
[ ] validate_referral_code catches duplicate use
[ ] create_referral links referrer and referee
[ ] complete_referral awards both parties
[ ] Status progression: pending -> joined -> credited

HOLD MANAGEMENT
[ ] create_hold validates availability
[ ] create_hold prevents duplicate holds
[ ] challenge_hold sets 48-hour timer
[ ] get_expiring_holds filters correctly
[ ] award_hold_to_challenger transfers ownership
[ ] expire_hold releases spots
[ ] convert_hold_to_booking updates counts

PRICING CALCULATION
[ ] Tier caps applied correctly (100%/50%/30%)
[ ] BNPL only for US/Canada customers
[ ] BNPL excluded for GCC customers
[ ] Per-day framing only for 90+ days out
[ ] Messaging appropriate for tier

UNIFIED PROFILE
[ ] PostgreSQL data fetched correctly
[ ] DynamoDB fallback to email/phone GSI
[ ] Credit summary included
[ ] Active holds included
[ ] Waitlist positions included
[ ] Cache hit/miss working
```

---

# DEPENDENCIES

This document depends on:
- **Document 02 (Database Schema):** customer_profiles, referrals, holds, departures, trip_tiers, waitlist tables
- **Document 10A (Integration Contract):** API endpoint specifications
- **Document 22 (Redis Setup):** Redis connection patterns

This document is required by:
- **Document 05 (TravelAdvisorAgent):** Customer context including credits
- **Document 10 (N8N Workflows):** Gift of Africa workflow implementations
- **Document 28 (Data Ingest Layer):** Cache invalidation when new data arrives

---

*Document created: December 13, 2025*
*Version: 2.0 updated December 21, 2025*
*Author: Claude (Opus 4.5)*
*Purpose: Gift of Africa credit, hold, and pricing management*
