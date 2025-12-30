#!/usr/bin/env python3
"""
Test script for the new travel advisor and full system integration endpoints.
"""

import requests
import json
import sys

BASE_URL = "http://localhost:8000"

def test_travel_advisor_standalone():
    """Test the standalone travel advisor endpoint."""
    print("Testing Travel Advisor Standalone Endpoint...")
    
    url = f"{BASE_URL}/api/travel_advisor/ask/"
    data = {
        "question": "I'm thinking about visiting Ghana but I'm not sure if I'll fit in. What should I expect?",
        "customer_id": "test_user_123"
    }
    
    try:
        response = requests.post(url, json=data, headers={'Content-Type': 'application/json'})
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Travel Advisor Response:")
            print(f"Response ID: {result.get('response_id')}")
            print(f"Brand Voice: {result.get('brand_voice')}")
            print(f"Emotional Tone: {result.get('emotional_tone')}")
            print(f"Confidence: {result.get('confidence_in_response')}")
            print(f"Response Text: {result.get('response_text', '')[:200]}...")
        else:
            print(f"❌ Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection Error: Make sure Django server is running on localhost:8000")
    except Exception as e:
        print(f"❌ Error: {e}")

def test_full_system_integration():
    """Test the full system integration endpoint."""
    print("\nTesting Full System Integration Endpoint...")
    
    url = f"{BASE_URL}/api/v1/complete/"
    data = {
        "question": "What if I don't feel African enough to go to Ghana?",
        "customer_id": "test_user_456"
    }
    
    try:
        response = requests.post(url, json=data, headers={'Content-Type': 'application/json'})
        print(f"Status Code: {response.status_code}")
        
        if response.status_code == 200:
            result = response.json()
            print("✅ Full System Integration Response:")
            print(f"Inquiry ID: {result.get('inquiry_id')}")
            print(f"Processing Time: {result.get('processing_time_ms')}ms")
            
            # Evaluation results
            evaluation = result.get('evaluation', {})
            print(f"\nEvaluation:")
            print(f"  Primary Interpretation: {evaluation.get('primary_interpretation')}")
            print(f"  Confidence: {evaluation.get('primary_confidence')}")
            print(f"  Brand Fit: {evaluation.get('brand_fit')}")
            
            # Customer profile
            profile = result.get('customer_profile')
            if profile:
                print(f"\nCustomer Profile:")
                print(f"  Customer ID: {profile.get('customer_id')}")
                print(f"  Confidence Score: {profile.get('confidence_score')}")
            
            # Travel response
            travel_response = result.get('travel_response', {})
            print(f"\nTravel Response:")
            print(f"  Response ID: {travel_response.get('response_id')}")
            print(f"  Brand Voice: {travel_response.get('brand_voice')}")
            print(f"  Emotional Tone: {travel_response.get('emotional_tone')}")
            print(f"  Response Text: {travel_response.get('response_text', '')[:200]}...")
            
        else:
            print(f"❌ Error: {response.text}")
            
    except requests.exceptions.ConnectionError:
        print("❌ Connection Error: Make sure Django server is running on localhost:8000")
    except Exception as e:
        print(f"❌ Error: {e}")

def main():
    """Run all tests."""
    print("Heritage Africa API Endpoint Tests")
    print("=" * 50)
    
    test_travel_advisor_standalone()
    test_full_system_integration()
    
    print("\n" + "=" * 50)
    print("Test completed!")

if __name__ == "__main__":
    main()
