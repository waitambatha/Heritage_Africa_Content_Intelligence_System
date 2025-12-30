"""
CustomerProfileService: Assembles unified customer profiles from multiple data sources.

This service is the single source of truth for customer context in the OPUS system.
It combines data from PostgreSQL, DynamoDB, and Redis to provide TravelAdvisorAgent
with complete customer knowledge.

Version 4.0 additions:
- Credit balance and referral tracking
- Hold management
- Pricing calculations with tier caps
- BNPL feature flag integration
"""

import logging
import hashlib
import json
from typing import Optional, List, Dict, Any
from decimal import Decimal
from datetime import datetime, timedelta, date

from django.db import transaction
from django.core.cache import cache
from config.settings import config
from .models import CustomerProfile, Referral, TripTier, Departure, Hold, Waitlist
from .data_classes import CreditSummary, HoldSummary, PricingCalculation, UnifiedCustomerProfile
from .dynamodb_service import dynamodb_booking_service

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
    
    def __init__(self, app_url: str = None):
        self.app_url = app_url or "https://heritageafrica.com"
        self.dynamo_service = dynamodb_booking_service
    
    # =========================================================================
    # CREDIT MANAGEMENT
    # =========================================================================
    
    def get_customer_credits(self, customer_id: str) -> CreditSummary:
        """
        Get credit summary for a customer.
        
        Returns complete credit state including pending referrals.
        """
        try:
            customer = CustomerProfile.objects.get(customer_id=customer_id)
        except CustomerProfile.DoesNotExist:
            raise ValueError(f"Customer not found: {customer_id}")
        
        # Calculate available credits (handle both old and new field names)
        total_credits = customer.total_credits or customer.referral_credits_earned or Decimal('0')
        credits_used = customer.credits_used or customer.referral_credits_used or Decimal('0')
        pending_credits = customer.pending_credits or Decimal('0')
        available_credits = total_credits - credits_used
        
        # Count referrals
        successful_referrals = Referral.objects.filter(
            referrer_customer_id=customer_id,
            status='credited'
        ).count()
        
        pending_referrals = Referral.objects.filter(
            referrer_customer_id=customer_id,
            status='joined'
        ).count()
        
        # Generate referral code if not exists
        referral_code = customer.referral_code
        if not referral_code:
            referral_code = self._generate_referral_code(customer_id)
            customer.referral_code = referral_code
            customer.save()
        
        return CreditSummary(
            customer_id=str(customer_id),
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
        with transaction.atomic():
            try:
                customer = CustomerProfile.objects.select_for_update().get(
                    customer_id=customer_id
                )
            except CustomerProfile.DoesNotExist:
                raise ValueError(f"Customer not found: {customer_id}")
            
            # Get current total (handle both field names)
            previous_total = customer.total_credits or customer.referral_credits_earned or Decimal('0')
            new_total = previous_total + amount
            
            # Update both fields for compatibility
            customer.total_credits = new_total
            customer.referral_credits_earned = new_total
            customer.save()
            
            # Update referral record if applicable
            if referral_id:
                try:
                    referral = Referral.objects.get(referral_id=referral_id)
                    if referral.referrer_customer_id == customer_id:
                        referral.referrer_credited_at = datetime.now()
                    elif referral.referee_customer_id == customer_id:
                        referral.referee_credited_at = datetime.now()
                    referral.save()
                except Referral.DoesNotExist:
                    pass
            
            # Invalidate cache
            cache.delete(f"profile:{customer_id}")
            
            logger.info(
                f"Awarded ${amount} credits to customer {customer_id}",
                extra={
                    "customer_id": str(customer_id),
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
    
    def _generate_referral_code(self, customer_id: str) -> str:
        """Generate unique referral code for customer."""
        hash_input = f"{customer_id}:heritage_africa:gift"
        hash_bytes = hashlib.sha256(hash_input.encode()).digest()[:6]
        code = hash_bytes.hex().upper()[:8]
        return f"GIFT{code}"
    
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
        
        # Get tier
        try:
            tier = TripTier.objects.get(tier_id=tier_id)
        except TripTier.DoesNotExist:
            raise ValueError("Tier not found")
        
        # Get base price (check for departure override)
        base_price = tier.base_price
        if departure_id:
            try:
                departure = Departure.objects.get(departure_id=departure_id)
                if departure.price_override:
                    base_price = departure.price_override
            except Departure.DoesNotExist:
                pass
        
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
        try:
            customer = CustomerProfile.objects.get(customer_id=customer_id)
        except CustomerProfile.DoesNotExist:
            customer = None
        
        # BNPL options - GATED BY FEATURE FLAG
        # When enable_bnpl is False, always return bnpl_eligible=False
        # This prevents customer confusion when WeTravel (no BNPL) is active
        bnpl_eligible = False
        bnpl_options = None
        
        if config.features.enable_bnpl and customer:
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
            try:
                departure = Departure.objects.get(departure_id=departure_id)
                days = (departure.departure_date - date.today()).days
                if days > 90:
                    per_day_cost = float(subtotal) / days
                    per_day = {
                        "days_until_departure": days,
                        "per_day_cost": round(per_day_cost, 2),
                        "message": f"That's just ${per_day_cost:.2f} per day until your departure"
                    }
            except Departure.DoesNotExist:
                pass
        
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
    # REFERRAL MANAGEMENT
    # =========================================================================
    
    def validate_referral_code(
        self,
        referral_code: str,
        referee_email: str
    ) -> Dict[str, Any]:
        """Validate a referral code before applying."""
        try:
            referrer = CustomerProfile.objects.get(referral_code=referral_code)
        except CustomerProfile.DoesNotExist:
            return {
                "valid": False,
                "error_message": "Invalid referral code"
            }
        
        # Check for self-referral
        try:
            referee = CustomerProfile.objects.get(email=referee_email)
            if referee.customer_id == referrer.customer_id:
                return {
                    "valid": False,
                    "error_message": "Cannot use your own referral code"
                }
            
            # Check if referee already has a referral
            existing_referral = Referral.objects.filter(
                referee_customer_id=referee.customer_id
            ).first()
            if existing_referral:
                return {
                    "valid": False,
                    "error_message": "You have already used a referral code"
                }
        except CustomerProfile.DoesNotExist:
            pass
        
        return {
            "valid": True,
            "referrer_customer_id": str(referrer.customer_id),
            "referrer_first_name": referrer.first_name,
            "credit_amount": float(self.REFERRAL_CREDIT_AMOUNT)
        }
    
    def create_referral(
        self,
        referrer_customer_id: str,
        referee_customer_id: str,
        referral_code: str,
        source_channel: str = None
    ) -> 'Referral':
        """Create a referral record when referee signs up."""
        referral = Referral.objects.create(
            referrer_customer_id=referrer_customer_id,
            referee_customer_id=referee_customer_id,
            referral_code=referral_code,
            status='joined',
            credit_amount=self.REFERRAL_CREDIT_AMOUNT,
            campaign_id='gift_of_africa',
            source_channel=source_channel
        )
        return referral
    
    # =========================================================================
    # HOLD MANAGEMENT
    # =========================================================================
    
    def create_hold(
        self,
        customer_id: str,
        departure_id: str,
        traveler_count: int = 1
    ) -> HoldSummary:
        """Create a 7-day free hold on a departure."""
        with transaction.atomic():
            # Check for existing hold
            existing = Hold.objects.filter(
                customer_id=customer_id,
                departure_id=departure_id,
                hold_status__in=['active', 'challenged']
            ).first()
            
            if existing:
                raise ValueError("You already have an active hold on this departure")
            
            # Check availability
            try:
                departure = Departure.objects.select_for_update().get(
                    departure_id=departure_id
                )
            except Departure.DoesNotExist:
                raise ValueError("Departure not found")
            
            available = departure.capacity - departure.booked_count - departure.held_count
            if available < traveler_count:
                raise ValueError(f"Only {available} spots available")
            
            # Create hold
            expires_at = datetime.now() + timedelta(days=self.FREE_HOLD_DAYS)
            
            hold = Hold.objects.create(
                customer_id=customer_id,
                departure_id=departure_id,
                traveler_count=traveler_count,
                hold_type='free',
                hold_status='active',
                expires_at=expires_at
            )
            
            # Update departure held count
            departure.held_count += traveler_count
            departure.save()
            
            return self._build_hold_summary(hold)
    
    def get_active_holds(self, customer_id: str) -> List[HoldSummary]:
        """Get all active holds for a customer."""
        holds = Hold.objects.filter(
            customer_id=customer_id,
            hold_status__in=['active', 'challenged']
        )
        
        results = []
        for hold in holds:
            departure = Departure.objects.get(departure_id=hold.departure_id)
            results.append(self._build_hold_summary(hold, departure))
        
        return results
    
    def _build_hold_summary(self, hold: 'Hold', departure: 'Departure' = None) -> HoldSummary:
        """Build HoldSummary from database objects."""
        if not departure:
            departure = Departure.objects.get(departure_id=hold.departure_id)
        
        tier = TripTier.objects.get(tier_id=departure.tier_id)
        
        now = datetime.now()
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
    # UNIFIED PROFILE
    # =========================================================================
    
    def get_unified_profile(
        self,
        customer_id: str = None,
        email: str = None,
        phone: str = None,
        skip_cache: bool = False
    ) -> UnifiedCustomerProfile:
        """Assemble complete customer profile from all data sources."""
        # Check cache first
        cache_key = f"profile:{customer_id or email or phone}"
        if not skip_cache:
            cached = cache.get(cache_key)
            if cached:
                logger.debug(f"Profile cache hit: {cache_key}")
                return UnifiedCustomerProfile(**cached)
        
        # Resolve customer_id if only email/phone provided
        if not customer_id:
            customer_id = self._resolve_customer_id(email, phone)
        
        if not customer_id:
            # New customer - return minimal profile
            return self._create_new_customer_profile(email, phone)
        
        # Fetch from all sources
        postgres_data = self._fetch_postgres_profile(customer_id)
        dynamo_data = self._fetch_booking_history(customer_id, email, phone)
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
        cache.set(cache_key, profile.to_dict(), 900)
        
        return profile
    
    def _resolve_customer_id(self, email: str = None, phone: str = None) -> Optional[str]:
        """Resolve customer_id from email or phone."""
        if email:
            try:
                customer = CustomerProfile.objects.get(email=email)
                return str(customer.customer_id)
            except CustomerProfile.DoesNotExist:
                pass
        
        if phone:
            try:
                customer = CustomerProfile.objects.get(phone=phone)
                return str(customer.customer_id)
            except CustomerProfile.DoesNotExist:
                pass
        
        return None
    
    def _fetch_postgres_profile(self, customer_id: str) -> dict:
        """Fetch profile data from PostgreSQL."""
        try:
            customer = CustomerProfile.objects.get(customer_id=customer_id)
        except CustomerProfile.DoesNotExist:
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
            "total_revenue": customer.total_revenue or Decimal('0')
        }
    
    def _fetch_booking_history(self, customer_id: str, email: str = None, phone: str = None) -> dict:
        """Fetch booking history from DynamoDB."""
        try:
            # Use email for DynamoDB lookup since that's what the service expects
            if email:
                booking_data = self.dynamo_service.get_customer_bookings(email)
                bookings = booking_data.get('past_bookings', []) + booking_data.get('upcoming_bookings', [])
            else:
                bookings = []
        except Exception as e:
            logger.warning(f"DynamoDB query failed: {e}")
            bookings = []
        
        # Process bookings
        completed = [b for b in bookings if b.get('booking_status') in ['completed', 'confirmed']]
        upcoming = [b for b in bookings if b.get('booking_status') in ['confirmed', 'paid']]
        
        # Determine preferred tier
        tiers = [b.get('accommodation_tier') for b in completed if b.get('accommodation_tier')]
        preferred_tier = max(set(tiers), key=tiers.count) if tiers else None
        
        # Determine preferred destinations
        destinations = [b.get('destination') for b in completed if b.get('destination')]
        preferred_destinations = list(set(destinations))
        
        # Most recent trip
        most_recent = max(completed, key=lambda x: x.get('departure_date', '')) if completed else None
        
        return {
            "booking_history": bookings,
            "completed_bookings": completed,
            "upcoming_trips": upcoming,
            "total_bookings": len(completed),
            "total_revenue": sum(Decimal(str(b.get('total_amount', 0))) for b in completed),
            "most_recent_trip": most_recent,
            "preferred_tier": preferred_tier,
            "preferred_destinations": preferred_destinations
        }
    
    def _get_waitlist_positions(self, customer_id: str) -> List[dict]:
        """Get customer's waitlist positions."""
        entries = Waitlist.objects.filter(
            customer_id=customer_id,
            status__in=['waiting', 'notified']
        )
        
        results = []
        for entry in entries:
            departure = Departure.objects.get(departure_id=entry.departure_id)
            tier = TripTier.objects.get(tier_id=departure.tier_id)
            
            results.append({
                "waitlist_id": str(entry.waitlist_id),
                "departure_id": str(entry.departure_id),
                "position": entry.position,
                "status": entry.status,
                "destination": departure.primary_destination,
                "departure_date": departure.departure_date.isoformat(),
                "tier_name": tier.tier_name
            })
        
        return results
    
    def _create_new_customer_profile(self, email: str = None, phone: str = None) -> UnifiedCustomerProfile:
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
