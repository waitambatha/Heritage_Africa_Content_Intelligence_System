# Config Module - Core Infrastructure

## Overview
The `config` module provides the foundational infrastructure for Heritage Africa's all-Opus architecture, implementing centralized Claude API management with intelligent effort parameter optimization.

## Purpose
- **Centralized Claude API Management**: Single point of access for all Claude Opus 4.5 interactions
- **Intelligent Effort Selection**: Automatically escalates effort based on query complexity
- **Cost Optimization**: Token-efficient prompting with 76% fewer tokens than alternatives
- **Fallback Handling**: Graceful degradation when API limits are reached
- **Feature Flag Management**: System-wide feature control (BNPL, Gift of Africa, etc.)

## Key Components

### 1. ClaudeClient (`claude_client.py`)
**Central service for all Claude Opus 4.5 API interactions**

**Core Features:**
- All-Opus architecture using Claude Opus 4.5 exclusively
- Intelligent effort selection (low/medium/high)
- Comprehensive logging and cost tracking
- Fallback handling with exponential backoff
- Agent-specific configuration

**Effort Levels:**
- **Low**: 2048 tokens, temp 0.5 - Simple tasks
- **Medium**: 4096 tokens, temp 0.7 - Standard processing  
- **High**: 8192 tokens, temp 0.7 - Complex reasoning

**Agent Configurations:**
- **EvaluationAgent**: Medium default, escalates to high for complex questions
- **TravelAdvisorAgent**: Consistent medium effort
- **WriterAgent**: Medium default, high for strategic content
- **ReviewExplainer**: Low effort for straightforward guidance

### 2. Feature Flags (`settings.py`)
**System-wide feature control**

```python
@dataclass
class FeatureFlags:
    enable_gift_of_africa: bool = True      # Referral program
    enable_holds: bool = True               # 7-day hold system
    enable_bnpl: bool = False               # BNPL options (WeTravel compatibility)
    booking_engine: str = "wetravel"        # Current booking engine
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

### Complexity-Based Effort Selection
The system automatically escalates to high effort for:
- Multiple questions or compound queries
- Identity/belonging signals ("enough", "belong", "accept")
- Family dynamics ("husband", "wife", "family")
- Safety with emotional undertones
- Price with justification signals

### Feature Flag Usage
```python
from config.settings import config

if config.features.enable_bnpl:
    # Show BNPL options
    pass
```

## Response Format
```python
{
    'status': 'success',
    'content': 'Generated response...',
    'model': 'claude-opus-4.5-20250514',
    'effort': 'medium',
    'usage': {
        'input_tokens': 1250,
        'output_tokens': 890,
        'total_tokens': 2140
    },
    'cost_estimate': 0.0428
}
```

## Cost Optimization
- **Monthly (10K inquiries)**: ~$520 with intelligent effort allocation
- **With prompt caching**: ~$310 with 60% cache hit rate
- **Token efficiency**: 76% fewer tokens than Sonnet baseline

## Integration Points
- **All System Components**: Centralized Claude API access
- **Feature Flag Control**: System-wide capability management
- **Cost Monitoring**: Usage tracking and optimization
