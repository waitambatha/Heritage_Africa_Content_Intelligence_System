# Config Application

Core configuration and services for Heritage Africa's all-Opus architecture, providing centralized Claude API management with intelligent effort parameter optimization.

## Purpose

This application provides the foundational services for the Heritage Africa Content Intelligence System, implementing the all-Opus architecture with Claude 4.5 throughout the system. It handles API calls, effort level optimization, fallback handling, and cost management.

## Key Components

### ClaudeClient (`claude_client.py`)
Central service for all Claude Opus 4.5 API interactions with intelligent effort selection.

**Core Features:**
- **All-Opus Architecture** - Uses Claude Opus 4.5 exclusively across all agents
- **Intelligent Effort Selection** - Automatically escalates effort based on complexity
- **Fallback Handling** - Graceful degradation when API limits are reached
- **Cost Optimization** - Token-efficient prompting and batch processing support
- **Comprehensive Logging** - Detailed tracking of usage, costs, and performance

**Effort Levels:**
- **Low Effort** - Simple tasks, 2048 max tokens, temperature 0.5
- **Medium Effort** - Standard processing, 4096 max tokens, temperature 0.7
- **High Effort** - Complex reasoning, 8192 max tokens, temperature 0.7

**Agent-Specific Configuration:**
- **EvaluationAgent** - Medium effort default, escalates to high for complex questions
- **TravelAdvisorAgent** - Consistent medium effort for response generation
- **WriterAgent** - Medium for standard content, high for strategic pieces
- **ReviewExplainer** - Low effort for straightforward guidance

### Models

#### No database models
This application provides services only and does not define database models.

## API Configuration

### Effort Selection Logic

The system automatically escalates to high effort based on:
- Multiple questions or compound queries
- Identity/belonging signals ("enough", "belong", "accept")
- Family dynamics ("husband", "wife", "family")
- Safety with emotional undertones
- Price with justification signals
- Vague or open-ended questions

### Complexity Assessment

```python
def _assess_complexity(self, user_message: str) -> float:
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

## Configuration Settings

### Opus Configuration
```python
OPUS_CONFIG = {
    'model_id': 'claude-opus-4.5-20250514',
    'default_effort': 'medium',
    'max_retries': 3,
    'timeout_seconds': 120
}
```

### Effort Level Parameters
```python
EFFORT_LEVELS = {
    'low': {
        'max_tokens': 2048,
        'temperature': 0.5,
        'description': 'Simple tasks, quick responses'
    },
    'medium': {
        'max_tokens': 4096,
        'temperature': 0.7,
        'description': 'Standard processing, balanced quality'
    },
    'high': {
        'max_tokens': 8192,
        'temperature': 0.7,
        'description': 'Complex reasoning, maximum quality'
    }
}
```

### Agent Configurations
```python
AGENT_CONFIGS = {
    'evaluation': {
        'default_effort': 'medium',
        'high_complexity_threshold': 0.6,
        'escalation_enabled': True
    },
    'travel_advisor': {
        'default_effort': 'medium',
        'escalation_enabled': False
    },
    'writer': {
        'default_effort': 'medium',
        'escalation_enabled': True
    },
    'review_explainer': {
        'default_effort': 'low',
        'escalation_enabled': False
    }
}
```

## Usage Examples

### Basic API Call
```python
from config.claude_client import ClaudeClient

client = ClaudeClient()
response = client.call(
    agent_name='evaluation',
    system_prompt="You are an expert travel analyst...",
    user_message="What if I don't feel African enough to go to Ghana?"
)
```

### Override Effort Level
```python
response = client.call(
    agent_name='evaluation',
    system_prompt="You are an expert travel analyst...",
    user_message="Simple question about Ghana weather",
    effort='low'  # Override automatic selection
)
```

### Batch Processing
```python
responses = client.batch_call([
    {
        'agent_name': 'evaluation',
        'system_prompt': system_prompt,
        'user_message': message1
    },
    {
        'agent_name': 'evaluation', 
        'system_prompt': system_prompt,
        'user_message': message2
    }
])
```

## Response Format

```python
{
    'status': 'success',  # or 'error'
    'content': 'Generated response text...',
    'model': 'claude-opus-4.5-20250514',
    'effort': 'medium',
    'usage': {
        'input_tokens': 1250,
        'output_tokens': 890,
        'total_tokens': 2140
    },
    'timing': {
        'request_time_ms': 3450,
        'processing_time_ms': 3200
    },
    'timestamp': '2025-12-14T11:54:11.327Z',
    'cost_estimate': 0.0428  # USD
}
```

## Error Handling

### Fallback Strategy
1. **Rate Limit** - Exponential backoff with jitter
2. **API Error** - Retry with lower effort level
3. **Timeout** - Reduce max_tokens and retry
4. **Service Unavailable** - Queue for later processing

### Error Response Format
```python
{
    'status': 'error',
    'error_type': 'rate_limit',  # or 'api_error', 'timeout', 'service_unavailable'
    'error_message': 'Rate limit exceeded, retrying in 60 seconds',
    'retry_after': 60,
    'fallback_used': True,
    'original_effort': 'high',
    'fallback_effort': 'medium'
}
```

## Cost Optimization

### Token Efficiency
- **Prompt Caching** - 90% savings on repeated system prompts (when available)
- **Intelligent Effort Selection** - Most questions use medium effort (76% fewer tokens than alternatives)
- **Batch Processing** - 50% discount on batch requests (when available)

### Projected Costs
- **Monthly (10K inquiries)** - ~$520 with intelligent effort allocation
- **With caching** - ~$310 with 60% cache hit rate
- **Batch processing** - Additional 50% savings when available

## Monitoring & Logging

### Metrics Tracked
- Token usage by agent and effort level
- Response times and success rates
- Cost per inquiry and monthly totals
- Error rates and fallback usage
- Complexity assessment accuracy

### Log Format
```python
{
    'timestamp': '2025-12-14T11:54:11.327Z',
    'agent_name': 'evaluation',
    'effort_level': 'medium',
    'complexity_score': 0.45,
    'tokens_used': 2140,
    'cost_usd': 0.0428,
    'response_time_ms': 3450,
    'status': 'success'
}
```

## Integration Points

- **Agents App** - Primary consumer for customer inquiry analysis
- **PAA Processing** - Uses for PAA question analysis
- **Autocomplete** - Handles autocomplete suggestion analysis
- **All System Components** - Centralized Claude API access

## Environment Variables

```bash
# Required
ANTHROPIC_API_KEY=your-anthropic-api-key-here

# Optional
OPUS_MODEL_ID=claude-opus-4.5-20250514
DEFAULT_EFFORT_LEVEL=medium
MAX_RETRIES=3
TIMEOUT_SECONDS=120
ENABLE_BATCH_PROCESSING=true
ENABLE_PROMPT_CACHING=true
```
