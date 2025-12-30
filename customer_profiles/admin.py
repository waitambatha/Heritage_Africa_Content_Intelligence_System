from django.contrib import admin
from .models import CustomerProfile, Referral, TripTier, Departure, Hold, Waitlist

@admin.register(CustomerProfile)
class CustomerProfileAdmin(admin.ModelAdmin):
    list_display = ['customer_id', 'first_name', 'last_name', 'email', 'phone', 
                   'primary_persona', 'trip_intent_stage', 'total_revenue', 
                   'interaction_count', 'available_credits', 'last_interaction_at']
    list_filter = ['primary_persona', 'trip_intent_stage', 'brand_affinity', 
                  'source', 'created_at']
    search_fields = ['first_name', 'last_name', 'email', 'phone', 'referral_code']
    readonly_fields = ['customer_id', 'available_credits', 'created_at', 'updated_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('customer_id', 'email', 'phone', 'first_name', 'last_name', 'preferred_name')
        }),
        ('Location', {
            'fields': ('country', 'state_province', 'city', 'timezone')
        }),
        ('Profile Analysis', {
            'fields': ('primary_persona', 'secondary_personas', 'revealed_situation', 
                      'identified_interests', 'identified_concerns', 'trip_intent_stage')
        }),
        ('Brand & Intent', {
            'fields': ('brand_affinity', 'brand_affinity_confidence', 'intended_destinations',
                      'intended_travel_dates', 'intended_party_size', 'intended_budget_range')
        }),
        ('Engagement', {
            'fields': ('interaction_count', 'first_interaction_at', 'last_interaction_at', 'channel_preference')
        }),
        ('Booking History', {
            'fields': ('total_bookings', 'total_revenue', 'preferred_tier', 'preferred_destinations')
        }),
        ('Gift of Africa', {
            'fields': ('total_credits', 'credits_used', 'pending_credits', 'available_credits',
                      'referral_code', 'referral_credits_earned', 'referral_credits_used')
        }),
        ('Metadata', {
            'fields': ('source', 'created_at', 'updated_at'),
            'classes': ('collapse',)
        })
    )


@admin.register(Referral)
class ReferralAdmin(admin.ModelAdmin):
    list_display = ['referral_id', 'referrer_customer_id', 'referee_customer_id', 
                   'referral_code', 'status', 'credit_amount', 'referee_joined_at']
    list_filter = ['status', 'campaign_id', 'source_channel', 'referee_joined_at']
    search_fields = ['referral_code', 'referrer_customer_id', 'referee_customer_id', 'booking_id']
    readonly_fields = ['referral_id', 'referee_joined_at', 'referee_booked_at', 
                      'referrer_credited_at', 'referee_credited_at']


@admin.register(TripTier)
class TripTierAdmin(admin.ModelAdmin):
    list_display = ['tier_id', 'tier_name', 'series', 'base_price', 'deposit_amount', 
                   'max_credit_application_pct']
    list_filter = ['series', 'tier_name']
    search_fields = ['tier_name', 'series']
    readonly_fields = ['tier_id', 'created_at']


@admin.register(Departure)
class DepartureAdmin(admin.ModelAdmin):
    list_display = ['departure_id', 'tier', 'primary_destination', 'departure_date', 
                   'capacity', 'booked_count', 'held_count', 'available_spots']
    list_filter = ['tier__tier_name', 'primary_destination', 'departure_date']
    search_fields = ['primary_destination', 'tier__tier_name']
    readonly_fields = ['departure_id', 'available_spots', 'created_at']


@admin.register(Hold)
class HoldAdmin(admin.ModelAdmin):
    list_display = ['hold_id', 'customer_id', 'departure_id', 'traveler_count', 
                   'hold_status', 'hold_type', 'expires_at', 'is_challenged']
    list_filter = ['hold_status', 'hold_type', 'created_at', 'expires_at']
    search_fields = ['customer_id', 'departure_id']
    readonly_fields = ['hold_id', 'created_at', 'resolved_at']
    
    def is_challenged(self, obj):
        return obj.challenger_customer_id is not None
    is_challenged.boolean = True


@admin.register(Waitlist)
class WaitlistAdmin(admin.ModelAdmin):
    list_display = ['waitlist_id', 'customer_id', 'departure_id', 'position', 
                   'status', 'notified_at', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['customer_id', 'departure_id']
    readonly_fields = ['waitlist_id', 'created_at']
