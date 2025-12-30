# Heritage Africa API Endpoints Documentation

## New Endpoints Added

### 1. Travel Advisor Standalone Endpoint

**Endpoint:** `POST /api/travel_advisor/ask/`

**Description:** Generate travel advisor response from just a customer question without requiring prior evaluation.

**Request Body:**
```json
{
    "question": "I'm thinking about visiting Ghana but I'm not sure if I'll fit in. What should I expect?",
    "customer_id": "optional_customer_id",
    "conversation_history": ["optional", "previous", "messages"],
    "customer_profile": {
        "optional": "profile_data"
    }
}
```

**Response:**
```json
{
    "status": "success",
    "response_id": 123,
    "response_text": "I understand your concerns about fitting in...",
    "brand_voice": "motherland_discovery",
    "emotional_tone": "empathetic_reassuring",
    "confidence_in_response": 0.85
}
```

**Use Case:** When you just want a travel advisor response without the full system analysis.

---

### 2. Full System Integration Endpoint

**Endpoint:** `POST /api/v1/complete/`

**Description:** Complete end-to-end processing that runs the question through all system components: evaluation, customer profiling, and travel response generation.

**Request Body:**
```json
{
    "question": "What if I don't feel African enough to go to Ghana?",
    "customer_id": "user_123",
    "conversation_history": ["optional", "previous", "messages"]
}
```

**Response:**
```json
{
    "status": "success",
    "inquiry_id": 456,
    "evaluation": {
        "interpretations": [
            {
                "category": "biracial_appearance_concern",
                "probability": 0.48,
                "reasoning": "The 'enough' phrasing strongly indicates biracial experience...",
                "signals": ["enough", "feel", "African"]
            }
        ],
        "primary_interpretation": "biracial_appearance_concern",
        "primary_confidence": 0.48,
        "brand_fit": "motherland_discovery"
    },
    "customer_profile": {
        "customer_id": "user_123",
        "profile_data": {
            "heritage_connection": "biracial_identity",
            "travel_experience": "limited_africa",
            "primary_concerns": ["belonging", "acceptance"]
        },
        "confidence_score": 0.75
    },
    "travel_response": {
        "response_id": 789,
        "response_text": "I completely understand your feelings about not feeling 'African enough'...",
        "brand_voice": "motherland_discovery",
        "emotional_tone": "empathetic_reassuring",
        "confidence_in_response": 0.85,
        "anticipatory_topics_included": ["biracial_experience", "belonging_concerns"],
        "disambiguation_question": null
    },
    "processing_time_ms": 2500
}
```

**Use Case:** When you want the complete system analysis and response for a customer inquiry.

---

## Testing the Endpoints

### Prerequisites
1. Django server running: `python manage.py runserver`
2. Database migrated: `python manage.py migrate`
3. Environment variables configured (`.env` file)

### Test Script
Run the provided test script:
```bash
python test_new_endpoints.py
```

### Manual Testing with curl

**Travel Advisor Standalone:**
```bash
curl -X POST http://localhost:8000/api/travel_advisor/ask/ \
  -H "Content-Type: application/json" \
  -d '{
    "question": "I want to visit Ghana but I am worried about safety",
    "customer_id": "test_user"
  }'
```

**Full System Integration:**
```bash
curl -X POST http://localhost:8000/api/v1/complete/ \
  -H "Content-Type: application/json" \
  -d '{
    "question": "What if I dont feel African enough to go to Ghana?",
    "customer_id": "test_user"
  }'
```

---

## Error Handling

Both endpoints return consistent error responses:

```json
{
    "status": "error",
    "message": "Descriptive error message"
}
```

Common HTTP status codes:
- `200`: Success
- `400`: Bad Request (missing required fields, invalid JSON)
- `500`: Internal Server Error

---

## Integration Notes

1. **Travel Advisor Standalone** (`/api/travel_advisor/ask/`):
   - Minimal processing, just generates travel response
   - Uses basic evaluation internally
   - Faster response time
   - Good for simple travel questions

2. **Full System Integration** (`/api/v1/complete/`):
   - Complete analysis pipeline
   - Stores all data in database
   - Creates/updates customer profiles
   - Comprehensive response with all system insights
   - Longer processing time but full intelligence

Choose the endpoint based on your use case:
- Use **standalone** for quick travel advice
- Use **complete** for full customer intelligence and analysis
