#!/usr/bin/env python
"""
Test Swagger API Documentation
"""

import requests
import json

def test_swagger_endpoints():
    """Test that Swagger is working with all endpoints."""
    
    base_url = "http://localhost:8000"
    
    print("🧪 Testing Heritage Africa Swagger Documentation")
    print("=" * 50)
    
    # Test Swagger UI
    print("1. Testing Swagger UI...")
    try:
        response = requests.get(f"{base_url}/swagger/", timeout=5)
        if response.status_code == 200 and "swagger-ui" in response.text:
            print("✅ Swagger UI loads successfully")
        else:
            print(f"❌ Swagger UI failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Swagger UI error: {e}")
        return False
    
    # Test Swagger JSON Schema
    print("2. Testing Swagger JSON schema...")
    try:
        response = requests.get(f"{base_url}/swagger/?format=openapi", timeout=5)
        if response.status_code == 200:
            schema = response.json()
            paths = schema.get('paths', {})
            print(f"✅ Schema generated with {len(paths)} endpoints")
            
            # Show some key endpoints
            key_endpoints = [ep for ep in paths.keys() if any(x in ep for x in ['analyze', 'customer', 'paa'])]
            print(f"📡 Key endpoints found: {len(key_endpoints)}")
            for endpoint in key_endpoints[:5]:
                print(f"   - {endpoint}")
                
        else:
            print(f"❌ Schema generation failed: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Schema error: {e}")
        return False
    
    # Test ReDoc
    print("3. Testing ReDoc...")
    try:
        response = requests.get(f"{base_url}/redoc/", timeout=5)
        if response.status_code == 200:
            print("✅ ReDoc loads successfully")
        else:
            print(f"❌ ReDoc failed: {response.status_code}")
    except Exception as e:
        print(f"❌ ReDoc error: {e}")
    
    print("\n🎉 Swagger Documentation Test Complete!")
    print(f"📚 Access documentation at:")
    print(f"   - Swagger UI: {base_url}/swagger/")
    print(f"   - ReDoc: {base_url}/redoc/")
    print(f"   - JSON Schema: {base_url}/swagger.json")
    
    return True

if __name__ == "__main__":
    test_swagger_endpoints()
