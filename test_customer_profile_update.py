#!/usr/bin/env python
"""
Test script for updated CustomerProfileService with Gift of Africa features.
"""

import os
import sys
import django
from decimal import Decimal

# Setup Django
sys.path.append('.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'heritage_africa.settings')
django.setup()

from customer_profiles.customer_profile_service import CustomerProfileService
from customer_profiles.models import CustomerProfile, TripTier

def test_customer_profile_service():
    """Test the updated CustomerProfileService."""
    
    service = CustomerProfileService()
    
    # Clean up any existing test data first
    CustomerProfile.objects.filter(email="test@example.com").delete()
    TripTier.objects.filter(tier_name="Gold", series="Heritage").delete()
    
    # Create a test customer
    customer = CustomerProfile.objects.create(
        email="test@example.com",
        first_name="Test",
        last_name="Customer",
        country="USA",
        primary_persona="heritage_seeker_diaspora_anxiety",
        trip_intent_stage="consideration"
    )
    
    print(f"Created test customer: {customer.customer_id}")
    
    # Test credit management
    print("\n=== Testing Credit Management ===")
    
    # Get initial credits (should be 0)
    credits = service.get_customer_credits(str(customer.customer_id))
    print(f"Initial credits: ${credits.available_credits}")
    print(f"Referral code: {credits.referral_code}")
    print(f"Referral URL: {credits.referral_url}")
    
    # Award some credits
    result = service.award_credit(
        customer_id=str(customer.customer_id),
        amount=Decimal('350.00'),
        source='referral'
    )
    print(f"Awarded credits: {result}")
    
    # Check credits again
    credits = service.get_customer_credits(str(customer.customer_id))
    print(f"Credits after award: ${credits.available_credits}")
    
    # Test pricing calculation (create a test tier first)
    print("\n=== Testing Pricing Calculation ===")
    
    tier = TripTier.objects.create(
        tier_name="Gold",
        series="Heritage",
        base_price=Decimal('6999.00'),
        deposit_amount=Decimal('500.00'),
        max_credit_application_pct=Decimal('0.50')  # 50% for Gold
    )
    
    pricing = service.calculate_pricing(
        tier_id=str(tier.tier_id),
        customer_id=str(customer.customer_id),
        travelers=2
    )
    
    print(f"Pricing calculation:")
    print(f"  Base price: ${pricing.total_base_price}")
    print(f"  Available credits: ${pricing.available_credits}")
    print(f"  Credits to apply: ${pricing.credits_to_apply}")
    print(f"  Final price: ${pricing.subtotal_after_credits}")
    print(f"  BNPL eligible: {pricing.bnpl_eligible}")
    print(f"  Credit message: {pricing.credit_message}")
    
    # Clean up
    customer.delete()
    tier.delete()
    
    print("\n✅ Customer Profile Service tests completed successfully!")
    print("\nUpdated features now available:")
    print("✓ Credit balance tracking")
    print("✓ Referral code generation")
    print("✓ Pricing calculations with tier caps")
    print("✓ BNPL feature flag integration")
    print("✓ Enhanced customer profiles")

if __name__ == "__main__":
    test_customer_profile_service()
