#!/usr/bin/env python
"""
Full System Integration Test
Tests EvaluationAgent + TravelAdvisorAgent + CustomerProfileService with Safari and Heritage questions
"""

import os
import sys
import django
from decimal import Decimal

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'heritage_africa.settings')
django.setup()

from agents.evaluation_agent import EvaluationAgent
from travel_advisor.travel_advisor_agent import TravelAdvisorAgent
from customer_profiles.customer_profile_service import CustomerProfileService
from customer_profiles.models import CustomerProfile, TripTier
from config.claude_client import ClaudeClient

def create_test_data():
    """Create test customer and trip tiers."""
    print("🔧 Setting up test data...")
    
    # Create test customer
    customer, created = CustomerProfile.objects.get_or_create(
        email="test@example.com",
        defaults={
            'first_name': 'Sarah',
            'last_name': 'Johnson',
            'country': 'USA',
            'total_credits': Decimal('700.00'),
            'credits_used': Decimal('0.00'),
            'referral_code': 'GIFT12345'
        }
    )
    
    # Create test trip tiers
    heritage_tier, _ = TripTier.objects.get_or_create(
        tier_name='Gold',
        series='Heritage',
        defaults={
            'base_price': Decimal('4500.00'),
            'deposit_amount': Decimal('500.00'),
            'max_credit_application_pct': Decimal('0.50'),
            'value_proposition': 'Premium heritage experience with luxury accommodations'
        }
    )
    
    safari_tier, _ = TripTier.objects.get_or_create(
        tier_name='Silver',
        series='Safari',
        defaults={
            'base_price': Decimal('3200.00'),
            'deposit_amount': Decimal('500.00'),
            'max_credit_application_pct': Decimal('1.00'),
            'value_proposition': 'Authentic safari adventure with comfortable lodging'
        }
    )
    
    print(f"✅ Customer created: {customer.customer_id}")
    print(f"✅ Heritage tier: {heritage_tier.tier_id}")
    print(f"✅ Safari tier: {safari_tier.tier_id}")
    
    return customer, heritage_tier, safari_tier

def test_heritage_questions(customer, heritage_tier):
    """Test heritage-focused questions."""
    print("\n🏛️ TESTING HERITAGE QUESTIONS")
    print("=" * 50)
    
    heritage_questions = [
        "I'm thinking about visiting Ghana to connect with my roots",
        "What if I don't feel African enough to go to Ghana?",
        "My DNA test showed I have West African ancestry - should I visit?",
        "I want to take my family to see where our ancestors came from"
    ]
    
    claude_client = ClaudeClient()
    evaluation_agent = EvaluationAgent(claude_client)
    travel_advisor = TravelAdvisorAgent(claude_client)
    profile_service = CustomerProfileService()
    
    for i, question in enumerate(heritage_questions, 1):
        print(f"\n--- Heritage Test {i} ---")
        print(f"Question: {question}")
        
        # Step 1: Evaluation Agent Analysis
        print("🔍 EvaluationAgent analyzing...")
        evaluation_result = evaluation_agent.analyze_customer_question(question)
        print(f"Primary interpretation: {evaluation_result.get('primary_interpretation', 'N/A')}")
        print(f"Brand fit: {evaluation_result.get('brand_fit', 'N/A')}")
        
        # Step 2: Get Customer Profile
        print("👤 Getting customer profile...")
        profile = profile_service.get_unified_profile(
            customer_id=str(customer.customer_id),
            email=customer.email
        )
        
        # Step 3: Calculate Pricing
        print("💰 Calculating pricing...")
        pricing = profile_service.calculate_pricing(
            tier_id=str(heritage_tier.tier_id),
            customer_id=str(customer.customer_id),
            travelers=1
        )
        print(f"Base price: ${pricing.base_price_per_person}")
        print(f"After credits: ${pricing.subtotal_after_credits}")
        print(f"BNPL eligible: {pricing.bnpl_eligible}")
        
        # Step 4: Travel Advisor Response
        print("🎯 TravelAdvisorAgent responding...")
        response = travel_advisor.generate_response(
            customer_message=question,
            evaluation_result=evaluation_result,
            customer_profile=profile,
            pricing_info=pricing.to_dict()
        )
        print(f"Response preview: {response[:200]}...")
        print()

def test_safari_questions(customer, safari_tier):
    """Test safari-focused questions."""
    print("\n🦁 TESTING SAFARI QUESTIONS")
    print("=" * 50)
    
    safari_questions = [
        "I want to see the Great Migration in Tanzania",
        "What's the best time to visit Kenya for wildlife viewing?",
        "I'm interested in a luxury safari experience in Botswana",
        "Can you recommend a family-friendly safari in South Africa?"
    ]
    
    claude_client = ClaudeClient()
    evaluation_agent = EvaluationAgent(claude_client)
    travel_advisor = TravelAdvisorAgent(claude_client)
    profile_service = CustomerProfileService()
    
    for i, question in enumerate(safari_questions, 1):
        print(f"\n--- Safari Test {i} ---")
        print(f"Question: {question}")
        
        # Step 1: Evaluation Agent Analysis
        print("🔍 EvaluationAgent analyzing...")
        evaluation_result = evaluation_agent.analyze_customer_question(question)
        print(f"Primary interpretation: {evaluation_result.get('primary_interpretation', 'N/A')}")
        print(f"Brand fit: {evaluation_result.get('brand_fit', 'N/A')}")
        
        # Step 2: Get Customer Profile
        print("👤 Getting customer profile...")
        profile = profile_service.get_unified_profile(
            customer_id=str(customer.customer_id),
            email=customer.email
        )
        
        # Step 3: Calculate Pricing
        print("💰 Calculating pricing...")
        pricing = profile_service.calculate_pricing(
            tier_id=str(safari_tier.tier_id),
            customer_id=str(customer.customer_id),
            travelers=1
        )
        print(f"Base price: ${pricing.base_price_per_person}")
        print(f"After credits: ${pricing.subtotal_after_credits}")
        print(f"BNPL eligible: {pricing.bnpl_eligible}")
        
        # Step 4: Travel Advisor Response
        print("🎯 TravelAdvisorAgent responding...")
        response = travel_advisor.generate_response(
            customer_message=question,
            evaluation_result=evaluation_result,
            customer_profile=profile,
            pricing_info=pricing.to_dict()
        )
        print(f"Response preview: {response[:200]}...")
        print()

def test_system_integration():
    """Test full system integration."""
    print("🚀 HERITAGE AFRICA FULL SYSTEM INTEGRATION TEST")
    print("=" * 60)
    
    try:
        # Setup test data
        customer, heritage_tier, safari_tier = create_test_data()
        
        # Test heritage questions
        test_heritage_questions(customer, heritage_tier)
        
        # Test safari questions  
        test_safari_questions(customer, safari_tier)
        
        print("\n✅ ALL TESTS COMPLETED SUCCESSFULLY!")
        print("🎉 System integration working correctly")
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    test_system_integration()
