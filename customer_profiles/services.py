"""
Customer Profile Service
Based on Document 27: Customer Profile Service Specification
Assembles unified customer profiles from PostgreSQL + DynamoDB + Redis
"""
import logging
from typing import Optional, Dict, Any, List
from dataclasses import dataclass
from datetime import datetime, timedelta
from django.core.cache import cache
from django.db import transaction
from .models import CustomerProfile, CustomerInteraction, CustomerInsight

logger = logging.getLogger(__name__)

@dataclass
class UnifiedCustomerProfile:
    """Unified customer profile combining all data sources"""
    # Basic info
    customer_id: str
    email: Optional[str]
    phone: Optional[str]
    first_name: str
    last_name: str
    
    # Profile data
    primary_persona: Optional[str]
    revealed_situation: Optional[str]
    interests: List[str]
    concerns: List[str]
    trip_intent_stage: Optional[str]
    
    # Value metrics
    lifetime_value: float
    interaction_count: int
    is_high_value: bool  # LTV > $10,000
    
    # Special considerations
    special_requirements: List[str]
    past_anxiety_concerns: Optional[str]
    is_first_time_africa: bool
    
    # Preferences
    preferred_destinations: List[str]
    preferred_travel_style: Optional[str]
    travel_companions: Optional[str]
    brand_affinity: Optional[str]
    
    # Recent context
    recent_interactions: List[Dict[str, Any]]
    last_interaction_at: Optional[datetime]
    
    # Booking history (from DynamoDB when available)
    past_bookings: List[Dict[str, Any]]
    upcoming_bookings: List[Dict[str, Any]]
    
    # Complexity factors for EvaluationAgent
    complexity_factors: Dict[str, float]

class CustomerProfileService:
    """
    Assembles unified customer profiles from multiple data sources
    """
    
    def __init__(self):
        self.cache_timeout = 900  # 15 minutes
    
    def get_unified_profile(self, 
                          customer_id: Optional[str] = None,
                          email: Optional[str] = None, 
                          phone: Optional[str] = None) -> Optional[UnifiedCustomerProfile]:
        """
        Get unified customer profile by any identifier
        Returns None if customer not found
        """
        if not any([customer_id, email, phone]):
            return None
        
        # Try cache first
        cache_key = self._get_cache_key(customer_id, email, phone)
        cached_profile = cache.get(cache_key)
        if cached_profile:
            logger.info(f"Retrieved cached profile for {cache_key}")
            return cached_profile
        
        try:
            # Get customer from PostgreSQL
            customer = self._get_customer_record(customer_id, email, phone)
            if not customer:
                return None
            
            # Build unified profile
            profile = self._build_unified_profile(customer)
            
            # Cache the result
            cache.set(cache_key, profile, self.cache_timeout)
            logger.info(f"Built and cached profile for {customer}")
            
            return profile
            
        except Exception as e:
            logger.error(f"Error building customer profile: {e}")
            return None
    
    def _get_customer_record(self, customer_id: Optional[str], 
                           email: Optional[str], 
                           phone: Optional[str]) -> Optional[CustomerProfile]:
        """Get customer record from PostgreSQL"""
        try:
            if customer_id:
                return CustomerProfile.objects.get(customer_id=customer_id)
            elif email:
                return CustomerProfile.objects.get(email=email)
            elif phone:
                return CustomerProfile.objects.get(phone=phone)
        except CustomerProfile.DoesNotExist:
            return None
    
    def _build_unified_profile(self, customer: CustomerProfile) -> UnifiedCustomerProfile:
        """Build unified profile from customer record"""
        
        # Get recent interactions
        recent_interactions = self._get_recent_interactions(customer)
        
        # Get booking history (from DynamoDB when available)
        past_bookings, upcoming_bookings = self._get_booking_history(customer)
        
        # Calculate complexity factors for EvaluationAgent
        complexity_factors = self._calculate_complexity_factors(customer, past_bookings)
        
        return UnifiedCustomerProfile(
            # Basic info
            customer_id=str(customer.customer_id),
            email=customer.email,
            phone=customer.phone,
            first_name=customer.first_name,
            last_name=customer.last_name,
            
            # Profile data
            primary_persona=customer.primary_persona,
            revealed_situation=customer.revealed_situation,
            interests=customer.interests,
            concerns=customer.concerns,
            trip_intent_stage=customer.trip_intent_stage,
            
            # Value metrics
            lifetime_value=float(customer.lifetime_value),
            interaction_count=customer.interaction_count,
            is_high_value=customer.lifetime_value > 10000,
            
            # Special considerations
            special_requirements=customer.special_requirements,
            past_anxiety_concerns=customer.past_anxiety_concerns,
            is_first_time_africa=self._is_first_time_africa(customer, past_bookings),
            
            # Preferences
            preferred_destinations=customer.preferred_destinations,
            preferred_travel_style=customer.preferred_travel_style,
            travel_companions=customer.travel_companions,
            brand_affinity=customer.brand_affinity,
            
            # Recent context
            recent_interactions=recent_interactions,
            last_interaction_at=customer.last_interaction_at,
            
            # Booking history
            past_bookings=past_bookings,
            upcoming_bookings=upcoming_bookings,
            
            # Complexity factors
            complexity_factors=complexity_factors
        )
    
    def _get_recent_interactions(self, customer: CustomerProfile) -> List[Dict[str, Any]]:
        """Get recent interactions for context"""
        interactions = CustomerInteraction.objects.filter(
            customer=customer
        ).order_by('-created_at')[:5]
        
        return [
            {
                'message': interaction.customer_message,
                'response': interaction.system_response,
                'interpretation': interaction.primary_interpretation,
                'confidence': float(interaction.confidence_score) if interaction.confidence_score else None,
                'created_at': interaction.created_at.isoformat(),
                'channel': interaction.channel
            }
            for interaction in interactions
        ]
    
    def _get_booking_history(self, customer: CustomerProfile) -> tuple[List[Dict], List[Dict]]:
        """
        Get booking history from external DynamoDB and local bookings
        Returns (past_bookings, upcoming_bookings)
        """
        past_bookings = []
        upcoming_bookings = []
        
        # Try to get bookings from external DynamoDB first
        if customer.email:
            try:
                from .dynamodb_service import dynamodb_booking_service
                
                if dynamodb_booking_service.is_service_available():
                    dynamodb_bookings = dynamodb_booking_service.get_customer_bookings(customer.email)
                    past_bookings.extend(dynamodb_bookings.get('past_bookings', []))
                    upcoming_bookings.extend(dynamodb_bookings.get('upcoming_bookings', []))
                    
                    # Update customer LTV from DynamoDB if higher
                    dynamodb_ltv = dynamodb_booking_service.get_customer_lifetime_value(customer.email)
                    if dynamodb_ltv > customer.lifetime_value:
                        customer.lifetime_value = dynamodb_ltv
                        customer.save()
                        
            except Exception as e:
                logger.warning(f"Could not retrieve DynamoDB bookings: {e}")
        
        # Also get local bookings
        from .models import CustomerBooking
        
        now = datetime.now().date()
        
        # Past bookings (local)
        past_booking_records = CustomerBooking.objects.filter(
            customer=customer,
            return_date__lt=now
        ).order_by('-return_date')[:5]
        
        for booking in past_booking_records:
            past_bookings.append({
                'booking_id': str(booking.booking_id),
                'destination': booking.destination,
                'trip_name': booking.trip_name,
                'departure_date': booking.departure_date.isoformat(),
                'return_date': booking.return_date.isoformat(),
                'party_size': booking.party_size,
                'total_amount': float(booking.total_amount),
                'accommodation_tier': booking.accommodation_tier,
                'satisfaction_rating': booking.satisfaction_rating,
                'special_requests': booking.special_requests,
                'source': 'local'
            })
        
        # Upcoming bookings (local)
        upcoming_booking_records = CustomerBooking.objects.filter(
            customer=customer,
            departure_date__gte=now,
            booking_status__in=['confirmed', 'pending']
        ).order_by('departure_date')
        
        for booking in upcoming_booking_records:
            upcoming_bookings.append({
                'booking_id': str(booking.booking_id),
                'destination': booking.destination,
                'trip_name': booking.trip_name,
                'departure_date': booking.departure_date.isoformat(),
                'return_date': booking.return_date.isoformat(),
                'party_size': booking.party_size,
                'total_amount': float(booking.total_amount),
                'booking_status': booking.booking_status,
                'source': 'local'
            })
        
        return past_bookings, upcoming_bookings
    
    def _is_first_time_africa(self, customer: CustomerProfile, past_bookings: List[Dict]) -> bool:
        """Determine if customer is first-time Africa traveler"""
        # Check if they have any completed Africa trips
        return len(past_bookings) == 0
    
    def _calculate_complexity_factors(self, customer: CustomerProfile, 
                                    past_bookings: List[Dict]) -> Dict[str, float]:
        """
        Calculate complexity factors for EvaluationAgent effort escalation
        Based on Document 03 v5.0: Customer Context factors
        """
        factors = {}
        
        # High-value customer (LTV > $10K): +0.1
        if customer.lifetime_value > 10000:
            factors['high_value_customer'] = 0.1
        
        # Past anxiety/concerns documented: +0.15
        if customer.past_anxiety_concerns:
            factors['past_anxiety_concerns'] = 0.15
        
        # Special requirements: +0.1
        if customer.special_requirements:
            factors['special_requirements'] = 0.1
        
        # First-time Africa traveler: +0.1
        if self._is_first_time_africa(customer, past_bookings):
            factors['first_time_africa'] = 0.1
        
        return factors
    
    def _get_cache_key(self, customer_id: Optional[str], 
                      email: Optional[str], 
                      phone: Optional[str]) -> str:
        """Generate cache key for profile"""
        if customer_id:
            return f"customer_profile:{customer_id}"
        elif email:
            return f"customer_profile:email:{email}"
        elif phone:
            return f"customer_profile:phone:{phone}"
        return "customer_profile:unknown"
    
    def invalidate_cache(self, customer: CustomerProfile):
        """Invalidate cached profile after updates"""
        cache_keys = [
            f"customer_profile:{customer.customer_id}",
        ]
        if customer.email:
            cache_keys.append(f"customer_profile:email:{customer.email}")
        if customer.phone:
            cache_keys.append(f"customer_profile:phone:{customer.phone}")
        
        for key in cache_keys:
            cache.delete(key)
        
        logger.info(f"Invalidated cache for customer {customer}")
    
    def update_profile_from_interaction(self, customer: CustomerProfile, 
                                      interaction: CustomerInteraction):
        """Update profile based on new interaction"""
        with transaction.atomic():
            # Update interaction count and timestamp
            customer.interaction_count += 1
            customer.last_interaction_at = interaction.created_at
            
            # Update persona if this interaction provided better insight
            if (interaction.primary_interpretation and 
                interaction.confidence_score and 
                interaction.confidence_score > 0.7):
                
                if not customer.primary_persona:
                    customer.primary_persona = interaction.primary_interpretation
            
            customer.save()
            
            # Invalidate cache
            self.invalidate_cache(customer)

# Global service instance
customer_profile_service = CustomerProfileService()
