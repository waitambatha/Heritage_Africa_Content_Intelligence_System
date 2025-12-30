# Agents Application

The core evaluation engine implementing Heritage Africa's all-Opus architecture for analyzing customer inquiries about African heritage tourism and wildlife travel.

## Purpose

This application handles the primary customer inquiry analysis using Claude Opus 4.5 with intelligent effort parameter optimization. It treats customer inquiries as **discovery opportunities** rather than classification problems, generating multiple weighted interpretations.

## Key Components

### EvaluationAgent (`evaluation_agent.py`)
- Analyzes customer questions using Claude Opus 4.5
- Generates multiple weighted interpretations with probability distributions
- Implements intelligent effort escalation (medium → high for complex cases)
- Handles identity/belonging signals, family dynamics, and emotional undertones

### Models

#### CustomerInquiry
Primary model storing customer questions and analysis results.

**Fields:**
- `question_text` - Original customer question
- `channel` - Source channel (whatsapp, email, chat, api)
- `customer_id` - Customer identifier if available
- `analysis_result` - EvaluationAgent analysis results (JSON)
- `primary_interpretation` - Primary interpretation category
- `primary_confidence` - Confidence in primary interpretation
- `brand_fit` - Brand fit assessment (motherland_discovery, majestic_africa, either, undetermined)
- `model_used` - Model used for analysis
- `effort_level` - Effort level used (low, medium, high)
- `tokens_used` - Total tokens consumed
- `processing_time_ms` - Processing time in milliseconds
- `human_reviewed` - Whether human reviewed
- `human_selected_interpretation` - Human-verified correct interpretation
- `review_notes` - Human reviewer notes
- `contrastive_reasoning` - Why human selection differs from AI

#### AgentResponse
Stores generated responses from various agents.

**Fields:**
- `inquiry` - Foreign key to CustomerInquiry
- `agent_name` - Agent that generated response
- `response_content` - Generated response content
- `model_used` - Model used for generation
- `effort_level` - Effort level used
- `tokens_used` - Tokens consumed
- `generation_time_ms` - Generation time
- `human_approved` - Whether response approved
- `human_edited` - Whether response was edited
- `final_response` - Human-edited final response

#### CalibrationData
Tracks prediction accuracy for confidence calibration.

**Fields:**
- `inquiry` - One-to-one with CustomerInquiry
- `predicted_interpretation` - AI prediction
- `predicted_confidence` - AI confidence score
- `actual_interpretation` - Human-verified correct interpretation
- `was_correct` - Whether AI prediction was correct
- `confidence_bucket` - Confidence range for grouping (e.g., '0.7-0.8')

#### FewShotExample
Stores reviewed examples for dynamic few-shot learning.

**Fields:**
- `inquiry` - One-to-one with CustomerInquiry
- `example_text` - Question text for similarity matching
- `correct_interpretation` - Human-verified interpretation
- `contrastive_reasoning` - Why this interpretation vs alternatives
- `embedding_id` - Weaviate object ID for similarity search
- `times_retrieved` - Usage tracking
- `last_used` - Last retrieval timestamp

## Interpretation Categories

- `heritage_seeker_diaspora_anxiety` - Standard diaspora concerns about belonging
- `biracial_appearance_concern` - Mixed heritage, appearance doesn't signal African ancestry
- `white_partner_heritage_journey` - Supporting loved one's heritage exploration
- `dna_discovered_heritage` - Genetic testing revealed African ancestry
- `price_comparison_shopping` - Comparing costs across providers
- `spousal_justification_needed` - Seeking language to convince partner/family
- `safety_logistics_concern` - Practical safety questions
- `solo_travel_anxiety` - Concerns about traveling alone

## API Endpoints

### Analyze Customer Question
```http
POST /api/v1/analyze/
```

### List Inquiries
```http
GET /api/v1/inquiries/
```

### Get Specific Inquiry
```http
GET /api/v1/inquiries/{id}/
```

### Submit Human Review
```http
POST /api/v1/inquiries/{id}/review/
```

## Usage

```python
from paa_processing.agents import EvaluationAgent

agent = EvaluationAgent()
result = agent.analyze_question(
    "What if I don't feel African enough to go to Ghana?",
    context={"channel": "whatsapp", "customer_id": "user123"}
)
```

## Database Indexes

- `primary_interpretation` - Fast filtering by interpretation
- `brand_fit` - Brand fit queries
- `human_reviewed` - Review status filtering
- `created_at` - Chronological ordering
- `confidence_bucket` - Calibration analysis
- `was_correct` - Accuracy tracking
