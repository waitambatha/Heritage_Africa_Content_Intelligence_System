# Heritage Africa Content Intelligence System

A Django-based AI system implementing the all-Opus architecture for analyzing customer inquiries about African heritage tourism and wildlife travel.

## 🏗️ Architecture Overview

This system implements Heritage Africa's **all-Opus architecture** using Claude Opus 4.5 throughout with intelligent effort parameter optimization. The core principle is treating customer inquiries as **discovery opportunities** rather than classification problems.

### Key Components

- **EvaluationAgent**: Analyzes customer questions and generates multiple weighted interpretations
- **ClaudeClient**: Handles all-Opus API calls with intelligent effort selection and fallback handling
- **Multi-Interpretation Analysis**: Produces probability distributions over customer situations
- **Human-in-the-Loop**: Captures human review for continuous learning
- **Calibration Tracking**: Monitors AI confidence accuracy over time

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

### 2. Configuration

Copy `.env` file and add your credentials:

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
python manage.py migrate

# Create superuser (optional)
python manage.py createsuperuser
```

### 4. Run the System

```bash
# Start development server
python manage.py runserver
```

## 📡 API Endpoints

### Analyze Customer Question

```http
POST /api/v1/analyze/
Content-Type: application/json

{
    "question": "What if I don't feel African enough to go to Ghana?",
    "context": {
        "customer_id": "user123"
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

### Get Specific Inquiry

```http
GET /api/v1/inquiries/123/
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

### System Statistics

```http
GET /api/v1/stats/
```

## 🧠 Model Allocation Strategy

The system uses **Claude Opus 4.5 exclusively** with intelligent effort parameter optimization:

### Effort Levels

- **Low Effort**: Simple tasks, 2048 max tokens, temperature 0.5
- **Medium Effort**: Standard processing, 4096 max tokens, temperature 0.7  
- **High Effort**: Complex reasoning, 8192 max tokens, temperature 0.7

### Agent-Specific Configuration

- **EvaluationAgent**: Medium effort default, escalates to high for complex questions
- **TravelAdvisorAgent**: Consistent medium effort for response generation
- **WriterAgent**: Medium for standard content, high for strategic pieces
- **ReviewExplainer**: Low effort for straightforward guidance

### Complexity Assessment

The system automatically escalates to high effort based on:
- Multiple questions or compound queries
- Identity/belonging signals ("enough", "belong", "accept")
- Family dynamics ("husband", "wife", "family")
- Safety with emotional undertones
- Price with justification signals
- Vague or open-ended questions

## 🎯 Multi-Interpretation Analysis

Instead of single classifications, the system generates multiple weighted interpretations:

### Interpretation Categories

- `heritage_seeker_diaspora_anxiety`: Standard diaspora concerns about belonging
- `biracial_appearance_concern`: Mixed heritage, appearance doesn't signal African ancestry
- `white_partner_heritage_journey`: Supporting loved one's heritage exploration
- `dna_discovered_heritage`: Genetic testing revealed African ancestry
- `price_comparison_shopping`: Comparing costs across providers
- `spousal_justification_needed`: Seeking language to convince partner/family
- `safety_logistics_concern`: Practical safety questions
- `solo_travel_anxiety`: Concerns about traveling alone

### Brand Fit Assessment

- **Motherland Discovery**: Heritage tourism for African diaspora
- **Majestic Africa**: Wildlife safari and luxury travel
- **Either**: Could respond to both framings
- **Undetermined**: Insufficient signal

## 🔄 Learning Loop

The system implements continuous learning through:

1. **Human Review**: Captures correct interpretations and reasoning
2. **Calibration Tracking**: Monitors AI confidence accuracy
3. **Few-Shot Examples**: Builds database of reviewed examples
4. **Dynamic Retrieval**: Uses similar examples for future analysis

## 📊 Monitoring & Analytics

### Database Schema

- **CustomerInquiry**: Stores questions and analysis results
- **AgentResponse**: Generated responses from various agents
- **CalibrationData**: Tracks prediction accuracy for confidence calibration
- **FewShotExample**: Reviewed examples for dynamic few-shot learning

### Admin Interface

Access Django admin at `/admin/` to:
- Review customer inquiries
- Monitor system performance
- Manage calibration data
- Export few-shot examples

## 🛠️ Development

### Project Structure

```
Heritage_Africa_Content_Intelligence_System/
├── heritage_africa/          # Django project settings
├── agents/                   # Customer inquiry analysis (EvaluationAgent)
├── config/                   # Claude API client and configuration
├── paa_processing/           # People Also Ask question processing
├── autocomplete/             # Google autocomplete analysis
├── travel_advisor/           # Customer response generation (TravelAdvisorAgent)
├── GUIDE_DOC/               # System documentation
├── requirements.txt         # Python dependencies
├── .env                     # Environment variables
└── manage.py               # Django management
```

### Adding New Agents

1. Create agent class in `agents/` or new dedicated app
2. Add system prompt and logic
3. Update `claude_client.py` effort configuration
4. Add API endpoints in `views.py`
5. Update URL routing

### Testing

```bash
# Run Django tests
python manage.py test

# Check system stats
curl http://localhost:8000/api/v1/stats/
```

## 📈 Cost Optimization

The all-Opus architecture achieves cost efficiency through:

- **Token Efficiency**: Opus at medium effort uses 76% fewer tokens than Sonnet
- **Intelligent Effort Selection**: Most questions use medium effort
- **Prompt Caching**: 90% savings on repeated system prompts (when available)
- **Batch Processing**: 50% discount on batch requests (when available)

### Projected Costs

- **Monthly (10K inquiries)**: ~$520 with intelligent effort allocation
- **With caching**: ~$310 with 60% cache hit rate
- **One-time PAA processing**: ~$8,465 for 119K questions

## 🔒 Security & Production

### Environment Variables

Set these in production:
- `SECRET_KEY`: Django secret key
- `DEBUG=False`: Disable debug mode
- `ALLOWED_HOSTS`: Your domain names
- `ANTHROPIC_API_KEY`: Your Anthropic API key

### Database

For production, update `settings.py` to use PostgreSQL:

```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': 'heritage_africa_db',
        'USER': 'your_user',
        'PASSWORD': 'your_password',
        'HOST': 'localhost',
        'PORT': '5432',
    }
}
```

## 📚 Documentation

- **System Philosophy**: `GUIDE_DOC/01_SYSTEM_PHILOSOPHY_OPUS_Dec7_2025_v1.md`
- **Model Allocation**: `GUIDE_DOC/03_MODEL_ALLOCATION_OPUS_Dec7_2025_v1.md`

## 🤝 Contributing

1. Read the system philosophy document first
2. Follow the all-Opus architecture principles
3. Preserve the multi-interpretation approach
4. Add human review capabilities for new features
5. Update documentation and tests
