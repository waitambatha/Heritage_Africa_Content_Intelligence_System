# Heritage Africa System - Complete Setup & Testing Guide

## 🚀 Quick Start

### 1. Environment Setup
```bash
# Clone and navigate to project
cd Heritage_Africa_Content_Intelligence_System

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Environment Variables
Create `.env` file with:
```bash
# Django Configuration
SECRET_KEY=your-secret-key-here
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Anthropic API Configuration
ANTHROPIC_API_KEY=your-anthropic-api-key-here

# Model Configuration
OPUS_MODEL_ID=claude-opus-4.5-20250514
```

### 3. Database Setup
```bash
# Run migrations
python manage.py makemigrations
python manage.py migrate

# Create superuser (optional)
python manage.py createsuperuser
```

## 🧪 Testing Options

### Option 1: Full Integration Test
```bash
# Run comprehensive test with Safari and Heritage questions
python test_full_system_integration.py
```

### Option 2: Individual Component Testing
```bash
# Test EvaluationAgent only
python -c "
import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'heritage_africa.settings')
django.setup()
from agents.evaluation_agent import EvaluationAgent
from config.claude_client import ClaudeClient
agent = EvaluationAgent(ClaudeClient())
result = agent.analyze_customer_question('I want to visit Ghana to connect with my roots')
print(result)
"

# Test TravelAdvisorAgent only
python -c "
import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'heritage_africa.settings')
django.setup()
from travel_advisor.travel_advisor_agent import TravelAdvisorAgent
from config.claude_client import ClaudeClient
agent = TravelAdvisorAgent(ClaudeClient())
response = agent.generate_response('What safari destinations do you recommend?')
print(response)
"

# Test CustomerProfileService
python -c "
import os, django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'heritage_africa.settings')
django.setup()
from customer_profiles.customer_profile_service import CustomerProfileService
service = CustomerProfileService()
# Test methods here
"
```

### Option 3: API Testing via Django Server
```bash
# Start Django development server
python manage.py runserver

# Then test endpoints:
# Heritage question
curl -X POST http://localhost:8000/api/v1/analyze/ \
  -H "Content-Type: application/json" \
  -d '{"question": "I want to visit Ghana to connect with my roots"}'

# Safari question  
curl -X POST http://localhost:8000/api/v1/analyze/ \
  -H "Content-Type: application/json" \
  -d '{"question": "I want to see the Great Migration in Tanzania"}'
```

## 📚 API Documentation

### Access Swagger Documentation
Once the server is running, access:

- **Swagger UI**: http://localhost:8000/swagger/
- **ReDoc**: http://localhost:8000/redoc/
- **JSON Schema**: http://localhost:8000/swagger.json

### Key Endpoints

#### Customer Analysis
- `POST /api/v1/analyze/` - Analyze customer questions (EvaluationAgent)
- `POST /api/v1/travel-advisor/respond/` - Generate responses (TravelAdvisorAgent)

#### Customer Profiles
- `GET /api/v1/customer-profiles/customers/` - List customers
- `POST /api/v1/customer-profiles/customers/create/` - Create customer
- `GET /api/v1/customer-profiles/customers/{id}/` - Get customer details
- `GET /api/v1/customer-profiles/profile/unified/` - Get unified profile

#### Credits & Referrals
- `GET /api/v1/customer-profiles/customers/{id}/credits/` - Get credit summary
- `POST /api/v1/customer-profiles/customers/{id}/award-credit/` - Award credits
- `POST /api/v1/customer-profiles/referrals/validate-code/` - Validate referral code

#### Pricing & Holds
- `GET /api/v1/customer-profiles/pricing/calculate/` - Calculate pricing with credits
- `POST /api/v1/customer-profiles/holds/create/` - Create 7-day hold
- `GET /api/v1/customer-profiles/customers/{id}/holds/` - Get customer holds

## 🔧 System Components

### 1. EvaluationAgent
- **Purpose**: Analyzes customer questions and generates weighted interpretations
- **Location**: `agents/evaluation_agent.py`
- **Test Questions**:
  - Heritage: "What if I don't feel African enough to go to Ghana?"
  - Safari: "What's the best time to visit Kenya for wildlife viewing?"

### 2. TravelAdvisorAgent  
- **Purpose**: Generates personalized responses using customer context
- **Location**: `travel_advisor/travel_advisor_agent.py`
- **Integration**: Uses customer profiles, credits, and pricing data

### 3. CustomerProfileService
- **Purpose**: Assembles unified customer profiles from multiple data sources
- **Location**: `customer_profiles/customer_profile_service.py`
- **Features**: Credit management, hold system, referral tracking

### 4. Feature Flags
- **Location**: `config/settings.py`
- **Key Flags**:
  - `enable_bnpl`: BNPL payment options (currently False for WeTravel)
  - `enable_gift_of_africa`: Referral program features
  - `enable_holds`: 7-day hold system

## 🎯 Test Scenarios

### Heritage Questions
1. "I'm thinking about visiting Ghana to connect with my roots"
2. "What if I don't feel African enough to go to Ghana?"
3. "My DNA test showed I have West African ancestry - should I visit?"
4. "I want to take my family to see where our ancestors came from"

### Safari Questions
1. "I want to see the Great Migration in Tanzania"
2. "What's the best time to visit Kenya for wildlife viewing?"
3. "I'm interested in a luxury safari experience in Botswana"
4. "Can you recommend a family-friendly safari in South Africa?"

## 🔄 Full System Flow

1. **Customer Question** → EvaluationAgent analyzes → Multi-interpretation result
2. **Customer Lookup** → CustomerProfileService → Unified profile with credits/holds
3. **Pricing Calculation** → Tier-based credit caps → BNPL eligibility check
4. **Response Generation** → TravelAdvisorAgent → Personalized response with context

## 🐛 Troubleshooting

### Common Issues
1. **Missing API Key**: Ensure `ANTHROPIC_API_KEY` is set in `.env`
2. **Database Errors**: Run `python manage.py migrate`
3. **Import Errors**: Ensure virtual environment is activated
4. **Port Conflicts**: Use `python manage.py runserver 8001` for different port

### Debug Mode
```bash
# Enable detailed logging
export DEBUG=True

# Run with verbose output
python manage.py runserver --verbosity=2
```

## 🎉 Success Indicators

✅ **System Working Correctly When**:
- EvaluationAgent returns interpretations with confidence scores
- TravelAdvisorAgent generates contextual responses
- Customer profiles include credit balances and booking history
- Pricing calculations apply credit caps correctly
- BNPL eligibility respects feature flag settings
- API documentation loads at /swagger/

## 📊 Monitoring

### Check System Health
```bash
# Test all components
python test_full_system_integration.py

# Check database
python manage.py shell -c "
from customer_profiles.models import CustomerProfile
print(f'Customers: {CustomerProfile.objects.count()}')
"

# Verify API endpoints
curl http://localhost:8000/swagger.json | jq '.paths | keys'
```

This setup provides comprehensive testing for both Safari and Heritage questions with full system integration!
