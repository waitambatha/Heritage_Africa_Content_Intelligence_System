# ✅ Heritage Africa API Endpoints - Working!

## 🎯 Both Endpoints Are Now Functional

### 1. Travel Advisor Standalone
**URL:** `POST http://localhost:8000/api/travel_advisor/ask/`

**Postman Setup:**
- Method: POST
- Headers: `Content-Type: application/json`
- Body (raw JSON):
```json
{
  "question": "I'm thinking about visiting Ghana but I'm not sure if I'll fit in. What should I expect?",
  "customer_id": "user123"
}
```

**Response:**
```json
{
  "status": "success",
  "response_id": 3,
  "response_text": "Thank you for your question about visiting Ghana...",
  "brand_voice": "motherland_discovery",
  "emotional_tone": "welcoming_reassuring",
  "confidence_in_response": 0.7
}
```

### 2. Full System Integration
**URL:** `POST http://localhost:8000/api/v1/complete/`

**Postman Setup:**
- Method: POST
- Headers: `Content-Type: application/json`
- Body (raw JSON):
```json
{
  "question": "What if I don't feel African enough to visit Ghana?",
  "customer_id": "user123"
}
```

**Response:**
```json
{
  "status": "success",
  "inquiry_id": 16,
  "evaluation": {
    "interpretations": [
      {
        "category": "heritage_seeker_diaspora_anxiety",
        "probability": 0.35,
        "reasoning": "This is the classic diaspora anxiety..."
      }
    ],
    "primary_interpretation": "heritage_seeker_diaspora_anxiety",
    "primary_confidence": 0.35,
    "brand_fit": "motherland_discovery"
  },
  "customer_profile": {
    "customer_id": "user123",
    "profile_data": {
      "heritage_connection": "general_interest",
      "travel_experience": "unknown",
      "primary_concerns": ["general_inquiry"]
    },
    "confidence_score": 0.6
  },
  "travel_response": {
    "response_id": 4,
    "response_text": "Thank you for your question...",
    "brand_voice": "motherland_discovery",
    "emotional_tone": "welcoming_professional",
    "confidence_in_response": 0.75
  },
  "processing_time_ms": 29912
}
```

## 🚀 Quick Test Commands

Start server:
```bash
python manage.py runserver
```

Test Travel Advisor:
```bash
curl -X POST http://localhost:8000/api/travel_advisor/ask/ \
  -H "Content-Type: application/json" \
  -d '{"question": "Is Ghana safe for solo travelers?", "customer_id": "test"}'
```

Test Full System:
```bash
curl -X POST http://localhost:8000/api/v1/complete/ \
  -H "Content-Type: application/json" \
  -d '{"question": "What if I dont feel African enough?", "customer_id": "test"}'
```

## 📊 What Each Endpoint Does

**Travel Advisor (`/ask/`):**
- Simple travel advice
- Basic response generation
- Stores response in database
- Fast processing (~1-2 seconds)

**Full System (`/complete/`):**
- Complete AI analysis pipeline
- Question interpretation with probabilities
- Customer profile creation/update
- Comprehensive travel response
- All data stored for learning
- Longer processing (~30 seconds due to AI analysis)

Both endpoints are ready for Postman testing! 🎉
