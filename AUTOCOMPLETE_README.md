# Autocomplete Module - Search Intelligence

## Overview
The `autocomplete` module harvests and analyzes Google autocomplete suggestions to understand real-time customer search behavior and intent patterns for African travel and heritage tourism.

## Purpose
- **Search Behavior Intelligence**: Capture what people actually search for
- **Market Segmentation**: Identify diaspora heritage vs luxury safari intent
- **Intent Clustering**: Group similar search patterns for insights
- **Content Strategy**: Inform SEO and content planning with real data
- **Customer Journey Mapping**: Understand search progression from awareness to booking

## Key Components

### 1. GoogleSuggestHarvester (`services.py`)
**Extracts autocomplete suggestions from Google Suggest API**

**Features:**
- Rate-limited harvesting (0.5 requests/second)
- Multi-country source support (36 Heritage Africa destinations)
- Deduplication via SHA256 hashing
- Batch processing capabilities

**Destinations Covered:**
- **West Africa Heritage**: Ghana, Senegal, Benin, Nigeria, Gambia
- **East Africa Safari**: Kenya, Tanzania, Uganda, Rwanda, Ethiopia
- **Southern Africa**: South Africa, Botswana, Zambia, Zimbabwe
- **North Africa**: Morocco, Egypt, Tunisia

### 2. AutocompleteAnalysisService (`services.py`)
**Analyzes suggestions using Claude Opus for market segmentation**

**Analysis Dimensions:**
- **Market Segment**: diaspora_heritage, luxury_safari, both, other
- **Journey Stage**: awareness, consideration, decision, logistics
- **Intent Signals**: heritage indicators, luxury markers, safety concerns
- **Destination Mapping**: Country and region identification

### 3. IntentClusteringService (`services.py`)
**Groups similar suggestions into intent clusters**

**Clustering Features:**
- Semantic similarity analysis
- Market segment grouping
- Canonical phrase extraction
- Variant counting and tracking

## Data Models

### IntentCluster
Groups similar autocomplete suggestions by intent and market segment.

**Key Fields:**
- `cluster_name`: Descriptive cluster name
- `market_segment`: diaspora_heritage, luxury_safari, both, other
- `primary_interpretation`: Main customer intent
- `typical_journey_stage`: Customer journey position
- `variant_count`: Number of suggestions in cluster

### AutocompleteSuggestion
Individual Google autocomplete suggestions with analysis.

**Key Fields:**
- `suggestion_text`: The autocomplete suggestion
- `market_segment`: Analyzed market segment
- `destination_country`: Target destination
- `interpretation_signals`: Intent analysis (JSON)
- `journey_stage`: Customer journey stage
- `intent_cluster`: Link to cluster

## API Endpoints

### Harvest Suggestions
```http
POST /api/autocomplete/harvest/
{
    "seed_terms": ["ghana travel", "kenya safari"],
    "source_country": "US",
    "max_suggestions": 10
}
```

### Get Market Intelligence
```http
GET /api/autocomplete/suggestions/?market_segment=diaspora_heritage&journey_stage=consideration
```

### Intent Clusters
```http
GET /api/autocomplete/clusters/?market_segment=luxury_safari
```

## Usage Examples

### Harvest and Analyze
```python
from autocomplete.services import GoogleSuggestHarvester, AutocompleteAnalysisService

# Harvest suggestions
harvester = GoogleSuggestHarvester()
suggestions = harvester.harvest_batch([
    'ghana travel', 'kenya safari', 'nigeria tourism'
])

# Analyze for market segmentation
analyzer = AutocompleteAnalysisService()
for suggestion in suggestions:
    analysis = analyzer.analyze_suggestion(suggestion.suggestion_text)
```

### Query Market Intelligence
```python
from autocomplete.models import AutocompleteSuggestion, IntentCluster

# Find diaspora heritage search patterns
heritage_searches = AutocompleteSuggestion.objects.filter(
    market_segment='diaspora_heritage',
    journey_stage='consideration'
)

# Get top intent clusters
top_clusters = IntentCluster.objects.filter(
    market_segment='luxury_safari'
).order_by('-variant_count')[:10]
```

## Market Segmentation

### Diaspora Heritage
- **Indicators**: "roots", "ancestry", "homeland", "heritage sites"
- **Journey Stages**: Awareness → Consideration → Decision
- **Common Patterns**: "ghana roots tour", "senegal ancestry trip"

### Luxury Safari
- **Indicators**: "luxury", "premium", "exclusive", "high-end"
- **Journey Stages**: Research → Comparison → Booking
- **Common Patterns**: "luxury kenya safari", "exclusive tanzania lodge"

### Cross-Market
- **Appeals to Both**: Cultural + wildlife experiences
- **Examples**: "south africa heritage and safari", "ghana and kenya combo"

## Intent Recognition

### Research Intent
- **Patterns**: "best time to visit", "what to expect", "guide to"
- **Stage**: Awareness/Consideration
- **Action**: Provide comprehensive information

### Comparison Intent
- **Patterns**: "vs", "compared to", "better than"
- **Stage**: Consideration
- **Action**: Comparative content and decision support

### Booking Intent
- **Patterns**: "book", "reserve", "package deals", "tours"
- **Stage**: Decision
- **Action**: Direct to booking or consultation

### Safety Intent
- **Patterns**: "safe to travel", "security", "dangerous"
- **Stage**: Consideration (barrier removal)
- **Action**: Safety information and reassurance

## Integration Points
- **Agents Module**: Provides search behavior context for customer analysis
- **PAA Processing**: Shares intent analysis patterns
- **Content Strategy**: Informs SEO and content planning
- **Customer Intelligence**: Reveals real-time search trends

## Data Flow
1. **Harvest**: Collect autocomplete suggestions from Google
2. **Analyze**: Use Claude Opus for market segmentation and intent analysis
3. **Cluster**: Group similar suggestions by semantic meaning
4. **Integrate**: Feed insights into customer analysis and content strategy

## Management Commands
```bash
# Harvest suggestions
python manage.py harvest_autocomplete --seeds "ghana travel,kenya safari" --country US

# Analyze suggestions
python manage.py analyze_autocomplete --batch-size 50 --unprocessed-only

# Create intent clusters
python manage.py cluster_suggestions --market-segment diaspora_heritage --threshold 0.8
```
