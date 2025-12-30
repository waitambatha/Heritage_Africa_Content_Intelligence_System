"""
Data classes for Customer Profile Service.
"""

from dataclasses import dataclass, asdict
from decimal import Decimal
from typing import Optional, List, Dict, Any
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
    
    # Gift of Africa data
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
