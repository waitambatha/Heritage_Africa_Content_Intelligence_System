# Heritage Africa Content Intelligence System - Integration Overview

## System Architecture

The Heritage Africa Content Intelligence System implements an **all-Opus architecture** using Claude Opus 4.5 throughout, with intelligent effort parameter optimization. The system treats customer inquiries as **discovery opportunities** rather than classification problems.

## Core Integration Flow

```
Customer Message → EvaluationAgent → TravelAdvisorAgent → Customer Response
                       ↓                    ↑
                 CustomerProfile ←→ AutocompleteInsights
                       ↓                    ↑
                 Gift of Africa ←→ Search Intelligence
```

## Module Integration Details

### 1. Config Module - Foundation Layer
**Role**: Centralized infrastructure and feature management

**Provides:**
- **ClaudeClient**: Single point of access for all Claude Opus 4.5 interactions
- **Feature Flags**: System-wide capability control (BNPL, Gift of Africa, holds)
- **Effort Optimization**: Intelligent escalation based on query complexity
- **Cost Management**: Token efficiency and usage tracking

**Integration Points:**
- **All Modules**: Centralized Claude API access
- **Travel Advisor**: BNPL feature flag control
- **Customer Profiles**: Gift of Africa feature flags
- **Agents**: Effort level determination and API calls

### 2. Agents Module - Intelligence Core
**Role**: Customer inquiry analysis and interpretation

**Provides:**
- **EvaluationAgent**: Multi-interpretation analysis with confidence scores
- **Complexity Assessment**: Automatic effort escalation for nuanced queries
- **Brand Fit Determination**: Motherland Discovery vs Majestic Africa alignment
- **Learning Loop**: Human review and continuous improvement

**Integration Points:**
- **Config**: Uses ClaudeClient for API calls and effort optimization
- **Customer Profiles**: Enriches analysis with customer context and history
- **Travel Advisor**: Provides interpretation results for response generation
- **Autocomplete**: Leverages search behavior insights for context

**Data Flow:**
```python
# Customer inquiry arrives
inquiry = "What if I don't feel African enough to go to Ghana?"

# EvaluationAgent analyzes with customer context
customer_context = customer_profile_service.get_unified_profile(customer_id)
analysis = evaluation_agent.analyze_question(inquiry, customer_context)

# Results feed into response generation
response = travel_advisor_agent.generate_response(inquiry, analysis, customer_context)
```

### 3. Customer Profiles Module - Context Engine
**Role**: Unified customer intelligence and Gift of Africa program management

**Provides:**
- **Unified Profiles**: Complete customer context from multiple data sources
- **Credit Management**: Gift of Africa referral program and credit tracking
- **Pricing Intelligence**: Tier-based credit caps and BNPL eligibility
- **Hold System**: 7-day free holds with challenge mechanism

**Integration Points:**
- **Agents**: Provides customer context for complexity assessment
- **Travel Advisor**: Supplies credit summary and customer preferences
- **Config**: Uses feature flags for BNPL and Gift of Africa controls
- **DynamoDB**: Fetches booking history for complete customer picture

**Data Flow:**
```python
# Assemble complete customer context
profile = customer_profile_service.get_unified_profile(
    customer_id=customer_id,
    email=email,
    phone=phone
)

# Profile includes:
# - Interaction history and persona analysis
# - Booking history from DynamoDB
# - Credit balance and referral status
# - Active holds and waitlist positions
# - Brand affinity and preferences
```

### 4. Travel Advisor Module - Response Engine
**Role**: Customer-facing response generation with anticipatory content

**Provides:**
- **Multi-Path Responses**: Serves all plausible interpretations simultaneously
- **Anticipatory Content**: Addresses common next questions before they're asked
- **Gift of Africa Integration**: Referral messaging and credit application
- **BNPL Options**: Payment breakdowns for eligible customers (feature flag controlled)

**Integration Points:**
- **Agents**: Receives interpretation analysis for response generation
- **Customer Profiles**: Uses credit summary and customer preferences
- **Config**: Respects BNPL feature flag and uses ClaudeClient
- **PAA Processing**: Leverages related searches for anticipatory content

**Data Flow:**
```python
# Generate response with full context
response = travel_advisor_agent.generate_response(
    original_message=inquiry,
    evaluation_result=analysis,
    customer_profile=profile,
    conversation_history=history
)

# Response includes:
# - Multi-interpretation coverage
# - Anticipatory content from search patterns
# - Gift of Africa messaging when appropriate
# - BNPL options for eligible customers
```

### 5. Autocomplete Module - Search Intelligence
**Role**: Real-time search behavior analysis and market intelligence

**Provides:**
- **Search Pattern Analysis**: What customers actually search for
- **Market Segmentation**: Diaspora heritage vs luxury safari intent
- **Intent Clustering**: Grouped search patterns for insights
- **Journey Stage Mapping**: Search progression from awareness to booking

**Integration Points:**
- **Agents**: Provides search behavior context for customer analysis
- **Travel Advisor**: Supplies anticipatory content based on search patterns
- **Config**: Uses ClaudeClient for suggestion analysis
- **Content Strategy**: Informs SEO and content planning

**Data Flow:**
```python
# Harvest and analyze search patterns
suggestions = autocomplete_harvester.harvest_batch([
    'ghana travel', 'kenya safari', 'nigeria tourism'
])

# Analyze for market intelligence
for suggestion in suggestions:
    analysis = autocomplete_analyzer.analyze_suggestion(suggestion.text)
    # Results feed into customer analysis context
```

## Integrated Customer Journey

### 1. Initial Contact
```
Customer Message → EvaluationAgent (with autocomplete context)
                ↓
Multi-interpretation analysis with search behavior insights
                ↓
Customer profile lookup/creation
```

### 2. Response Generation
```
Interpretation Results + Customer Profile → TravelAdvisorAgent
                ↓
Multi-path response with:
- Anticipatory content (from search patterns)
- Gift of Africa messaging (if applicable)
- BNPL options (if feature enabled and customer eligible)
- Brand-appropriate voice (Motherland Discovery vs Majestic Africa)
```

### 3. Continuous Learning
```
Human Review → FewShotExample storage → Improved future analysis
Customer Interaction → Profile enrichment → Better context for next interaction
Search Pattern Changes → Updated anticipatory content → More relevant responses
```

## Feature Flag Integration

### BNPL Feature Control
```python
# In CustomerProfileService
if config.features.enable_bnpl:
    # Calculate BNPL options for eligible customers
    bnpl_options = calculate_bnpl_options(customer, pricing)
else:
    # WeTravel mode - no BNPL messaging
    bnpl_options = None

# In TravelAdvisorAgent
if config.features.enable_bnpl and customer_eligible:
    # Include BNPL messaging in response
    include_bnpl_instructions()
```

### Gift of Africa Program
```python
# Credit management across modules
if config.features.enable_gift_of_africa:
    # Show referral opportunities
    if customer.available_credits < 1050:  # Three referrals = $1,050
        include_referral_messaging()
    
    # Apply credit caps by tier
    max_credits = apply_tier_credit_cap(tier, total_price)
```

## Data Flow Architecture

### Request Processing
1. **Customer Message** arrives via API/webhook
2. **EvaluationAgent** analyzes with customer context and search insights
3. **CustomerProfileService** provides unified customer intelligence
4. **TravelAdvisorAgent** generates response with anticipatory content
5. **Response** delivered with appropriate messaging and options

### Background Processing
1. **AutocompleteHarvester** continuously collects search patterns
2. **IntentClustering** groups similar search behaviors
3. **ProfileEnrichment** updates customer context from interactions
4. **CalibrationTracking** monitors AI accuracy and adjusts confidence

### Learning Loop
1. **Human Review** of AI interpretations and responses
2. **FewShotExample** storage for improved future analysis
3. **CalibrationData** tracking for confidence adjustment
4. **ProfileUpdates** from interaction insights

## Performance Optimization

### Cost Efficiency
- **All-Opus Architecture**: 76% fewer tokens than Sonnet baseline
- **Intelligent Effort Selection**: Most queries use medium effort
- **Prompt Caching**: 90% savings on repeated system prompts
- **Batch Processing**: 50% discount when available

### Response Quality
- **Multi-interpretation approach**: Reduces single-point-of-failure
- **Customer context integration**: Personalized responses
- **Anticipatory content**: Addresses next questions proactively
- **Human-in-the-loop**: Continuous quality improvement

### System Scalability
- **Centralized API management**: Efficient resource utilization
- **Feature flag control**: Gradual rollout capabilities
- **Modular architecture**: Independent scaling of components
- **Caching strategies**: Reduced redundant processing

## Monitoring and Analytics

### System Health
- **API Response Times**: Claude API performance tracking
- **Error Rates**: Fallback usage and recovery metrics
- **Cost Tracking**: Token usage and monthly spend monitoring
- **Feature Usage**: Adoption rates for new capabilities

### Quality Metrics
- **Interpretation Accuracy**: Human review agreement rates
- **Confidence Calibration**: Predicted vs actual confidence alignment
- **Customer Satisfaction**: Response quality and engagement
- **Learning Effectiveness**: Improvement from human feedback

### Business Intelligence
- **Search Trends**: Real-time market intelligence from autocomplete
- **Customer Segments**: Heritage vs safari interest patterns
- **Journey Analytics**: Progression from awareness to booking
- **Credit Program Performance**: Referral rates and usage patterns

This integrated system provides Heritage Africa with a comprehensive, AI-powered customer intelligence platform that understands customer intent, provides personalized responses, and continuously learns from interactions while maintaining cost efficiency and quality control.
