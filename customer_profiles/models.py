import uuid
from django.db import models
from django.contrib.postgres.fields import ArrayField
from django.utils import timezone
from decimal import Decimal

class CustomerProfile(models.Model):
    """
    Unified customer profile combining interaction history, persona, and preferences
    Based on Document 27: Customer Profile Service
    """
    # Primary identifiers
    customer_id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    email = models.EmailField(unique=True, null=True, blank=True)
    phone = models.CharField(max_length=20, unique=True, null=True, blank=True)
    
    # Basic info
    first_name = models.CharField(max_length=100, blank=True)
    last_name = models.CharField(max_length=100, blank=True)
    preferred_name = models.CharField(max_length=100, blank=True)
    
    # Location
    country = models.CharField(max_length=100, blank=True)
    state_province = models.CharField(max_length=100, blank=True)
    city = models.CharField(max_length=100, blank=True)
    timezone = models.CharField(max_length=50, blank=True)
    
    # Persona and situation (from EvaluationAgent analysis)
    primary_persona = models.CharField(max_length=100, blank=True, null=True,
        help_text="heritage_seeker_diaspora_anxiety, biracial_appearance_concern, etc.")
    secondary_personas = ArrayField(models.CharField(max_length=100), blank=True, default=list)
    revealed_situation = models.JSONField(blank=True, default=dict,
        help_text="Detailed situation analysis from conversations")
    
    # Travel interests and concerns
    identified_interests = ArrayField(models.CharField(max_length=100), blank=True, default=list,
        help_text="Heritage sites, wildlife, cultural experiences, etc.")
    identified_concerns = ArrayField(models.CharField(max_length=100), blank=True, default=list,
        help_text="Safety, budget, accessibility, etc.")
    
    # Brand affinity
    brand_affinity = models.CharField(max_length=20, blank=True, null=True,
        choices=[
            ('motherland_discovery', 'Motherland Discovery'),
            ('majestic_africa', 'Majestic Africa'),
            ('either', 'Either brand'),
            ('undetermined', 'Not yet determined')
        ])
    brand_affinity_confidence = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True)
    
    # Trip intent
    trip_intent_stage = models.CharField(max_length=50, blank=True, null=True,
        choices=[
            ('awareness', 'Awareness - exploring options'),
            ('consideration', 'Consideration - comparing destinations'),
            ('decision', 'Decision - ready to book'),
            ('logistics', 'Logistics - planning details'),
            ('booked', 'Booked - trip confirmed'),
            ('traveled', 'Traveled - past customer')
        ])
    intended_destinations = ArrayField(models.CharField(max_length=100), blank=True, default=list)
    intended_travel_dates = models.JSONField(blank=True, null=True)
    intended_party_size = models.IntegerField(null=True, blank=True)
    intended_budget_range = models.CharField(max_length=50, blank=True)
    
    # Interaction tracking
    interaction_count = models.IntegerField(default=0)
    first_interaction_at = models.DateTimeField(null=True, blank=True)
    last_interaction_at = models.DateTimeField(null=True, blank=True)
    channel_preference = models.CharField(max_length=50, blank=True)
    
    # Booking history summary
    total_bookings = models.IntegerField(default=0)
    total_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal('0'))
    preferred_tier = models.CharField(max_length=50, blank=True)
    preferred_destinations = ArrayField(models.CharField(max_length=100), blank=True, default=list)
    
    # Gift of Africa - Credit tracking
    total_credits = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0'),
        help_text="Total credits ever earned")
    credits_used = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0'),
        help_text="Credits already redeemed")
    pending_credits = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0'),
        help_text="Credits pending (referee hasn't completed trip)")
    
    # Legacy field names for backward compatibility
    referral_credits_earned = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0'))
    referral_credits_used = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('0'))
    
    # Referral code
    referral_code = models.CharField(max_length=20, unique=True, blank=True, null=True,
        help_text="Customer's unique referral code")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Source tracking
    source = models.CharField(max_length=50, default='conversation',
        choices=[
            ('conversation', 'From conversation'),
            ('ghl_webhook', 'GoHighLevel webhook'),
            ('typeform_webhook', 'Typeform webhook'),
            ('manual', 'Manual entry')
        ])
    
    @property
    def available_credits(self):
        """Calculate available credits (total - used)."""
        return self.total_credits - self.credits_used
    
    class Meta:
        db_table = 'customer_profiles'
        indexes = [
            models.Index(fields=['email']),
            models.Index(fields=['phone']),
            models.Index(fields=['primary_persona']),
            models.Index(fields=['trip_intent_stage']),
            models.Index(fields=['total_revenue']),
            models.Index(fields=['last_interaction_at']),
            models.Index(fields=['referral_code']),
        ]
    
    def __str__(self):
        name = f"{self.first_name} {self.last_name}".strip()
        return name or self.email or str(self.customer_id)


class Referral(models.Model):
    """Gift of Africa referral tracking."""
    
    referral_id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    referrer_customer_id = models.UUIDField(help_text="Customer who made the referral")
    referee_customer_id = models.UUIDField(help_text="Customer who was referred")
    referral_code = models.CharField(max_length=20, help_text="Code used for referral")
    
    # Status tracking
    status = models.CharField(max_length=20, default='joined',
        choices=[
            ('joined', 'Referee joined but not booked'),
            ('credited', 'Both parties credited'),
            ('expired', 'Referral expired')
        ])
    
    # Credit details
    credit_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('350.00'))
    campaign_id = models.CharField(max_length=50, default='gift_of_africa')
    source_channel = models.CharField(max_length=50, blank=True)
    
    # Booking reference
    booking_id = models.CharField(max_length=100, blank=True, help_text="Referee's booking ID")
    
    # Timestamps
    referee_joined_at = models.DateTimeField(auto_now_add=True)
    referee_booked_at = models.DateTimeField(null=True, blank=True)
    referrer_credited_at = models.DateTimeField(null=True, blank=True)
    referee_credited_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'referrals'
        indexes = [
            models.Index(fields=['referrer_customer_id']),
            models.Index(fields=['referee_customer_id']),
            models.Index(fields=['referral_code']),
            models.Index(fields=['status']),
        ]


class TripTier(models.Model):
    """Trip tier definitions for pricing calculations."""
    
    tier_id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    tier_name = models.CharField(max_length=50)  # Community, Silver, Gold, Diamond
    series = models.CharField(max_length=50)  # Heritage, Safari, etc.
    
    # Pricing
    base_price = models.DecimalField(max_digits=10, decimal_places=2)
    deposit_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal('500.00'))
    
    # Credit application limits
    max_credit_application_pct = models.DecimalField(max_digits=3, decimal_places=2, default=Decimal('1.00'),
        help_text="1.0 for Community/Silver, 0.5 for Gold, 0.3 for Diamond")
    
    # Description
    value_proposition = models.TextField(blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'trip_tiers'
        unique_together = ['tier_name', 'series']


class Departure(models.Model):
    """Trip departure instances."""
    
    departure_id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    tier = models.ForeignKey(TripTier, on_delete=models.CASCADE)
    
    # Trip details
    primary_destination = models.CharField(max_length=100)
    departure_date = models.DateField()
    return_date = models.DateField()
    
    # Capacity management
    capacity = models.IntegerField()
    booked_count = models.IntegerField(default=0)
    held_count = models.IntegerField(default=0)
    
    # Pricing override
    price_override = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    @property
    def available_spots(self):
        return self.capacity - self.booked_count - self.held_count
    
    class Meta:
        db_table = 'departures'
        indexes = [
            models.Index(fields=['departure_date']),
            models.Index(fields=['primary_destination']),
        ]


class Hold(models.Model):
    """7-day free holds on departures."""
    
    hold_id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    customer_id = models.UUIDField()
    departure_id = models.UUIDField(default='00000000-0000-0000-0000-000000000000')  # Temporary default
    
    # Hold details
    traveler_count = models.IntegerField(default=1)
    hold_type = models.CharField(max_length=20, default='free',
        choices=[
            ('free', 'Free 7-day hold'),
            ('challenged', 'Challenged hold')
        ])
    hold_status = models.CharField(max_length=20, default='active',
        choices=[
            ('active', 'Active hold'),
            ('challenged', 'Being challenged'),
            ('converted', 'Converted to booking'),
            ('expired', 'Expired'),
            ('released', 'Released by customer')
        ])
    
    # Timing
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    
    # Challenge system
    challenger_customer_id = models.UUIDField(null=True, blank=True)
    challenge_deposit_amount = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    challenge_timestamp = models.DateTimeField(null=True, blank=True)
    challenge_expires_at = models.DateTimeField(null=True, blank=True)
    
    # Resolution
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolution = models.CharField(max_length=20, blank=True,
        choices=[
            ('converted', 'Converted to booking'),
            ('expired', 'Expired naturally'),
            ('challenger_won', 'Challenger won'),
            ('original_won', 'Original holder won'),
            ('released', 'Released by customer')
        ])
    
    # Notifications
    final_reminder_sent = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'holds'
        indexes = [
            models.Index(fields=['customer_id']),
            models.Index(fields=['departure_id']),
            models.Index(fields=['hold_status']),
            models.Index(fields=['expires_at']),
        ]


class Waitlist(models.Model):
    """Waitlist for sold-out departures."""
    
    waitlist_id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    customer_id = models.UUIDField()
    departure_id = models.UUIDField(default='00000000-0000-0000-0000-000000000000')  # Temporary default
    
    # Position and status
    position = models.IntegerField()
    status = models.CharField(max_length=20, default='waiting',
        choices=[
            ('waiting', 'Waiting for spot'),
            ('notified', 'Notified of availability'),
            ('converted', 'Converted to booking'),
            ('expired', 'Notification expired'),
            ('removed', 'Removed from waitlist')
        ])
    
    # Notification tracking
    notified_at = models.DateTimeField(null=True, blank=True)
    notification_expires_at = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'waitlist'
        unique_together = ['customer_id', 'departure_id']  # Updated field name
        indexes = [
            models.Index(fields=['customer_id']),
            models.Index(fields=['departure_id']),  # Updated field name
            models.Index(fields=['status']),
            models.Index(fields=['position']),
        ]

class CustomerInteraction(models.Model):
    """
    Individual conversation interactions for learning and context
    """
    interaction_id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    customer = models.ForeignKey(CustomerProfile, on_delete=models.CASCADE, 
                                related_name='interactions')
    
    # Message content
    customer_message = models.TextField()
    system_response = models.TextField()
    
    # Analysis results
    interpretation_results = models.JSONField(default=dict, blank=True,
        help_text="EvaluationAgent interpretation output")
    primary_interpretation = models.CharField(max_length=100, blank=True)
    confidence_score = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    
    # Context
    conversation_id = models.CharField(max_length=100, blank=True,
        help_text="Session/conversation identifier")
    channel = models.CharField(max_length=50, default='web',
        choices=[
            ('web', 'Website chat'),
            ('whatsapp', 'WhatsApp'),
            ('email', 'Email'),
            ('phone', 'Phone call'),
            ('other', 'Other channel')
        ])
    
    # Engagement signals
    response_rating = models.IntegerField(null=True, blank=True,
        help_text="1-5 rating if customer provided feedback")
    engagement_signals = models.JSONField(default=dict, blank=True,
        help_text="Click-through, time spent, follow-up questions, etc.")
    
    # Learning loop data
    human_reviewed = models.BooleanField(default=False)
    correct_interpretation = models.CharField(max_length=100, blank=True, null=True)
    teaching_value = models.IntegerField(null=True, blank=True,
        help_text="1-5 rating for instructional value")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'customer_interactions'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['customer', '-created_at']),
            models.Index(fields=['conversation_id']),
            models.Index(fields=['primary_interpretation']),
            models.Index(fields=['human_reviewed']),
            models.Index(fields=['teaching_value']),
        ]
    
    def __str__(self):
        return f"Interaction {self.interaction_id} - {self.customer}"

class CustomerInsight(models.Model):
    """
    Extracted insights from conversations for profile enrichment
    Based on Document 28A: Insight Extraction
    """
    insight_id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    customer = models.ForeignKey(CustomerProfile, on_delete=models.CASCADE,
                                related_name='insights')
    interaction = models.ForeignKey(CustomerInteraction, on_delete=models.CASCADE,
                                   related_name='insights')
    
    # Insight categories
    insight_type = models.CharField(max_length=50,
        choices=[
            ('interest', 'Travel interest'),
            ('concern', 'Travel concern'),
            ('requirement', 'Special requirement'),
            ('preference', 'Travel preference'),
            ('companion', 'Travel companion'),
            ('occasion', 'Travel occasion'),
            ('budget', 'Budget indication'),
            ('timeline', 'Travel timeline'),
            ('experience', 'Past experience'),
            ('persona', 'Persona indicator')
        ])
    
    # Extracted data
    insight_key = models.CharField(max_length=100,
        help_text="Structured key like 'special_requirements' or 'travel_companions'")
    insight_value = models.TextField(
        help_text="Extracted value like 'wheelchair accessibility' or 'traveling with mother'")
    
    # Context
    source_text = models.TextField(
        help_text="Original text that generated this insight")
    confidence = models.DecimalField(max_digits=3, decimal_places=2,
        help_text="Confidence in extraction accuracy (0.0-1.0)")
    
    # Processing
    applied_to_profile = models.BooleanField(default=False,
        help_text="Whether this insight has been applied to customer profile")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'customer_insights'
        indexes = [
            models.Index(fields=['customer', 'insight_type']),
            models.Index(fields=['applied_to_profile']),
            models.Index(fields=['confidence']),
        ]
    
    def __str__(self):
        return f"{self.insight_type}: {self.insight_key} = {self.insight_value[:50]}"

class CustomerBooking(models.Model):
    """
    Local booking records (mirrors DynamoDB heritage_africa_bookings)
    For customers who book directly vs through WeTravel
    """
    booking_id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    customer = models.ForeignKey(CustomerProfile, on_delete=models.CASCADE,
                                related_name='bookings')
    
    # Trip details
    destination = models.CharField(max_length=100)
    trip_name = models.CharField(max_length=200)
    departure_date = models.DateField()
    return_date = models.DateField()
    
    # Booking details
    party_size = models.IntegerField(default=1)
    total_amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default='USD')
    
    # Status
    booking_status = models.CharField(max_length=20,
        choices=[
            ('pending', 'Pending payment'),
            ('confirmed', 'Confirmed'),
            ('completed', 'Trip completed'),
            ('cancelled', 'Cancelled')
        ])
    
    # Experience data
    accommodation_tier = models.CharField(max_length=20, blank=True,
        choices=[
            ('budget', 'Budget'),
            ('mid_range', 'Mid-range'),
            ('luxury', 'Luxury'),
            ('ultra_luxury', 'Ultra-luxury')
        ])
    special_requests = models.TextField(blank=True)
    satisfaction_rating = models.IntegerField(null=True, blank=True,
        help_text="1-5 post-trip satisfaction rating")
    
    # Timestamps
    booked_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'customer_bookings'
        ordering = ['-departure_date']
        indexes = [
            models.Index(fields=['customer', '-departure_date']),
            models.Index(fields=['booking_status']),
            models.Index(fields=['destination']),
        ]
    
    def __str__(self):
        return f"{self.customer} - {self.destination} ({self.departure_date})"
