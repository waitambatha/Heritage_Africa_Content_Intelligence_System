# Agents Module - Customer Intelligence Engine

## Overview
The `agents` module implements Heritage Africa's core evaluation engine using Claude Opus 4.5 with intelligent effort optimization. It treats customer inquiries as **discovery opportunities** rather than classification problems, generating multiple weighted interpretations.

## Purpose
- **Customer Inquiry Analysis**: Deep understanding of customer questions and intent
- **Multi-Interpretation Generation**: Probability distributions over customer situations
- **Complexity Assessment**: Intelligent effort escalation for nuanced queries
- **Brand Fit Determination**: Motherland Discovery vs Majestic Africa alignment
- **Human-in-the-Loop Learning**: Continuous improvement through human review

## Key Components

### 1. EvaluationAgent (`evaluation_agent.py`)
**Core customer inquiry analysis engine**

**Features:**
- Uses Claude Opus 4.5 with medium effort default
- Escalates to high effort for complex cases (identity, family dynamics, emotional undertones)
- Generates multiple weighted interpretations with confidence scores
- Integrates customer context for complexity assessment
- Handles conversation history for multi-turn analysis

**Complexity Escalation Triggers:**
- Multiple questions or compound queries
- Identity/belonging signals ("enough", "belong", "accept")
- Family dynamics ("husband", "wife", "family", "partner")
- Safety with emotional undertones
- Price with justification signals
- Vague or open-ended questions

### 2. Interpretation Categories
**Comprehensive customer situation taxonomy**

**Heritage Tourism:**
- `heritage_seeker_diaspora_anxiety`: Standard diaspora concerns about belonging
- `biracial_appearance_concern`: Mixed heritage, appearance doesn't signal African ancestry
- `white_partner_heritage_journey`: Supporting loved one's heritage exploration
- `dna_discovered_heritage`: Genetic testing revealed African ancestry

**Travel Planning:**
- `price_comparison_shopping`: Comparing costs across providers
- `spousal_justification_needed`: Seeking language to convince partner/family
- `safety_logistics_concern`: Practical safety questions
- `solo_travel_anxiety`: Concerns about traveling alone

**Brand Fit Assessment:**
- `motherland_discovery`: Heritage tourism for African diaspora
- `majestic_africa`: Wildlife safari and luxury travel
- `either`: Could respond to both framings
- `undetermined`: Insufficient signal

## Data Models

### CustomerInquiry
**Primary model storing customer questions and analysis results**

**Key Fields:**
- `question_text`: Original customer question
- `analysis_result`: EvaluationAgent analysis results (JSON)
- `primary_interpretation`: Primary interpretation category
- `primary_confidence`: Confidence in primary interpretation (0-1)
- `brand_fit`: Brand alignment assessment
- `effort_level`: Effort level used (low/medium/high)
- `human_reviewed`: Whether human reviewed for accuracy
- `human_selected_interpretation`: Human-verified correct interpretation

### AgentResponse
**Generated responses from various agents**

**Key Fields:**
- `inquiry`: Link to CustomerInquiry
- `agent_name`: Agent that generated response (evaluation, travel_advisor, etc.)
- `response_content`: Generated response content
- `effort_level`: Effort level used
- `human_approved`: Whether response approved by human reviewer

### CalibrationData
**Tracks prediction accuracy for confidence calibration**

**Key Fields:**
- `predicted_interpretation`: AI prediction
- `predicted_confidence`: AI confidence score
- `actual_interpretation`: Human-verified correct interpretation
- `was_correct`: Whether AI prediction was correct
- `confidence_bucket`: Confidence range for analysis

### FewShotExample
**Stores reviewed examples for dynamic few-shot learning**

**Key Fields:**
- `example_text`: Question text for similarity matching
- `correct_interpretation`: Human-verified interpretation
- `contrastive_reasoning`: Why this interpretation vs alternatives
- `embedding_id`: Weaviate object ID for similarity search
- `times_retrieved`: Usage tracking for popular examples

## API Endpoints

### Analyze Customer Question
```http
POST /api/v1/analyze/
Content-Type: application/json
{
    "question": "What if I don't feel African enough to go to Ghana?",
    "context": {
        "customer_id": "user123",
        "channel": "whatsapp"
    }
}
```

**Response:**
```json
{
    "status": "success",
    "interpretations": [
        {
            "category": "biracial_appearance_concern",
            "probability": 0.48,
            "reasoning": "The 'enough' phrasing strongly indicates biracial experience...",
            "signals": ["enough", "feel", "African"]
        }
    ],
    "primary_confidence": 0.48,
    "brand_fit": "motherland_discovery",
    "inquiry_id": 123
}
```

### List Inquiries
```http
GET /api/v1/inquiries/?page=1&page_size=20
```

### Submit Human Review
```http
POST /api/v1/inquiries/123/review/
Content-Type: application/json
{
    "selected_interpretation": "biracial_appearance_concern",
    "notes": "The 'enough' phrasing is diagnostic for biracial experience",
    "contrastive_reasoning": "Standard diaspora anxiety uses 'will they accept me' rather than measuring against threshold"
}
```

## Usage Examples

### Basic Analysis
```python
from agents.evaluation_agent import EvaluationAgent

agent = EvaluationAgent()
result = agent.analyze_question(
    "What if I don't feel African enough to go to Ghana?",
    customer_context={"customer_id": "user123"},
    conversation_history=[]
)
```

### With Customer Context
```python
customer_context = {
    "customer_id": "user123",
    "country": "USA",
    "previous_interactions": 3,
    "identified_concerns": ["belonging", "acceptance"]
}

result = agent.analyze_question(
    question_text="My husband thinks it's too expensive",
    customer_context=customer_context
)
```

### Multi-Turn Conversation
```python
conversation_history = [
    {"role": "customer", "content": "I'm interested in visiting Ghana"},
    {"role": "agent", "content": "Ghana offers incredible heritage experiences..."},
    {"role": "customer", "content": "But what if I don't look African enough?"}
]

result = agent.analyze_question(
    question_text="But what if I don't look African enough?",
    conversation_history=conversation_history
)
```

## Analysis Process

### 1. Complexity Assessment
```python
def _assess_complexity(self, question_text, customer_context, conversation_history):
    """Assess message complexity for effort selection"""
    complexity_indicators = {
        'multiple_questions': ['?.*?', '\\band\\b', '\\bor\\b'],
        'identity_signals': ['enough', 'belong', 'accept', 'fit in'],
        'family_dynamics': ['husband', 'wife', 'family', 'partner'],
        'emotional_undertones': ['feel', 'worry', 'scared', 'nervous'],
        'justification_needed': ['convince', 'justify', 'explain'],
        'vague_queries': ['what about', 'how about', 'tell me about']
    }
```

### 2. Effort Level Determination
- **Low Complexity (< 0.3)**: Low effort, quick response
- **Medium Complexity (0.3-0.6)**: Medium effort, standard analysis
- **High Complexity (> 0.6)**: High effort, deep reasoning

### 3. Multi-Interpretation Generation
- Generate 3-5 possible interpretations with probabilities
- Rank by confidence and supporting evidence
- Provide reasoning chain for each interpretation

### 4. Brand Fit Assessment
- Analyze for heritage tourism signals (diaspora, roots, ancestry)
- Check for safari/wildlife indicators (animals, luxury, adventure)
- Determine primary brand alignment

## Learning Loop

### Human Review Process
1. **Review Interface**: Human reviewers see AI interpretations
2. **Selection**: Choose correct interpretation or add new one
3. **Reasoning**: Explain why selection differs from AI
4. **Feedback**: System learns from corrections

### Calibration Tracking
- Monitor AI confidence vs actual accuracy
- Adjust confidence thresholds based on performance
- Track improvement over time

### Few-Shot Learning
- Store high-quality reviewed examples
- Retrieve similar examples for new queries
- Dynamic few-shot prompt construction

## Integration Points
- **Config Module**: Uses ClaudeClient for API calls
- **Autocomplete Module**: Leverages search behavior insights
- **Travel Advisor**: Provides analysis for response generation
- **Customer Profiles**: Enriches analysis with customer context
- **PAA Processing**: Shares interpretation patterns

## Performance Metrics
- **Accuracy**: Human review agreement rate
- **Confidence Calibration**: Predicted vs actual confidence alignment
- **Processing Time**: Average analysis time by complexity
- **Cost Efficiency**: Token usage optimization
- **Learning Rate**: Improvement from human feedback

## Quality Assurance
- **Multi-interpretation approach**: Reduces single-point-of-failure
- **Confidence scoring**: Transparent uncertainty quantification
- **Human oversight**: Continuous quality monitoring
- **Contrastive reasoning**: Understanding why interpretations differ
