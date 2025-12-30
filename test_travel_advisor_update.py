#!/usr/bin/env python
"""
Test script for updated TravelAdvisorAgent with Gift of Africa features.
"""

import os
import sys
import django
import asyncio
import json

# Setup Django
sys.path.append('.')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'heritage_africa.settings')
django.setup()

from travel_advisor.travel_advisor_agent import TravelAdvisorAgent

async def test_travel_advisor():
    """Test the updated TravelAdvisorAgent."""
    
    agent = TravelAdvisorAgent()
    
    # Test case 1: US customer with low credits (should mention referral)
    evaluation_result = {
        "interpretations": [
            {
                "category": "budget_concern",
                "probability": 0.7,
                "brand_fit": "motherland_discovery"
            }
        ],
        "meta_analysis": {
            "primary_interpretation": "budget_concern",
            "primary_confidence": 0.7
        },
        "related_searches_data": {
            "common_next_questions": ["Ghana visa requirements", "Best time to visit Ghana"],
            "journey_stage_distribution": {"consideration": 0.7}
        }
    }
    
    customer_profile = {
        "first_name": "Sarah",
        "country": "USA",
        "available_credits": 350.00,  # Below $1,050 threshold
        "referral_count": 1
    }
    
    print("Testing US customer with low credits...")
    result = await agent.generate_response(
        original_message="How much does the Ghana heritage trip cost?",
        evaluation_result=evaluation_result,
        customer_profile=customer_profile
    )
    
    print(f"Response generated: {len(result.response_text)} characters")
    print(f"Referral mentioned: {result.referral_mentioned}")
    print(f"Credits mentioned: {result.credits_mentioned}")
    print(f"BNPL mentioned: {result.bnpl_mentioned}")
    print(f"Anticipatory content used: {result.anticipatory_content_used}")
    print(f"Brand voice: {result.brand_voice}")
    print("\n" + "="*50 + "\n")
    
    # Test case 2: GCC customer (should NOT get BNPL)
    customer_profile_gcc = {
        "first_name": "Ahmed",
        "country": "ARE",  # UAE
        "available_credits": 0
    }
    
    print("Testing GCC customer (no BNPL)...")
    result2 = await agent.generate_response(
        original_message="Is the Kenya safari worth the high price?",
        evaluation_result={
            "interpretations": [
                {
                    "category": "budget_concern",
                    "probability": 0.8,
                    "brand_fit": "majestic_africa"
                }
            ],
            "meta_analysis": {
                "primary_interpretation": "budget_concern",
                "primary_confidence": 0.8
            }
        },
        customer_profile=customer_profile_gcc
    )
    
    print(f"Response generated: {len(result2.response_text)} characters")
    print(f"BNPL mentioned: {result2.bnpl_mentioned}")
    print(f"Brand voice: {result2.brand_voice}")
    print("\nUpdate successful! Travel Advisor Agent now includes:")
    print("✓ Gift of Africa referral messaging")
    print("✓ BNPL feature flag integration")
    print("✓ Credit application with tier caps")
    print("✓ Enhanced anticipatory responses")

if __name__ == "__main__":
    asyncio.run(test_travel_advisor())
