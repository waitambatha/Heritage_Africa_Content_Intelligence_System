# Autocomplete Application

Harvests and analyzes Google autocomplete suggestions to understand real-time customer search behavior and intent patterns for African travel and heritage tourism.

## Purpose

This application captures Google's autocomplete suggestions for travel-related queries, analyzes them for market segmentation and customer intent, then clusters similar suggestions to understand search behavior patterns and optimize content strategy.

## Key Components

### Services (`services.py`)
- **AutocompleteHarvestService** - Extracts autocomplete suggestions from Google
- **AutocompleteAnalysisService** - Analyzes suggestions using Claude Opus for market segmentation
- **IntentClusteringService** - Groups similar suggestions into intent clusters
- **SuggestionProcessingService** - Orchestrates the full processing pipeline

### Models

#### IntentCluster
Groups similar autocomplete suggestions by intent and market segment.

**Fields:**
- `id` - UUID primary key
- `cluster_name` - Descriptive cluster name
- `canonical_phrase` - Representative phrase for the cluster
- `market_segment` - Target market (diaspora_heritage, luxury_safari, both, other)
- `primary_interpretation` - Main customer intent
- `secondary_interpretations` - Additional intent signals (JSON)
- `typical_journey_stage` - Customer journey position (awareness, consideration, decision, logistics)
- `variant_count` - Number of suggestions in cluster
- `created_at` - Creation timestamp

**Market Segments:**
- `diaspora_heritage` - African diaspora heritage tourism
- `luxury_safari` - High-end wildlife and safari travel
- `both` - Appeals to both market segments
- `other` - Outside primary target markets

**Journey Stages:**
- `awareness` - Initial interest and discovery
- `consideration` - Comparing options and research
- `decision` - Ready to book or commit
- `logistics` - Planning trip details

#### AutocompleteSuggestion
Individual Google autocomplete suggestions with analysis.

**Fields:**
- `id` - UUID primary key
- `seed_term` - Original search term that generated suggestion
- `suggestion_text` - The autocomplete suggestion text
- `suggestion_position` - Position in autocomplete dropdown (1-10)
- `market_segment` - Analyzed market segment
- `destination_country` - Target destination country
- `destination_region` - Specific region or city
- `interpretation_signals` - Intent analysis signals (JSON)
- `journey_stage` - Customer journey stage
- `intent_cluster` - Foreign key to IntentCluster
- `canonical_phrase` - Normalized phrase for clustering
- `source_country` - Country where suggestion was harvested (default: US)
- `harvested_at` - When suggestion was collected
- `analyzed_at` - When analysis was completed
- `suggestion_hash` - SHA256 hash for deduplication
- `processed` - Whether suggestion has been analyzed

**Interpretation Signals (JSON):**
```json
{
    "heritage_indicators": ["roots", "ancestry", "homeland"],
    "luxury_indicators": ["luxury", "premium", "exclusive"],
    "safety_concerns": ["safe", "security", "dangerous"],
    "budget_indicators": ["cheap", "budget", "expensive"],
    "timing_signals": ["best time", "when to", "season"]
}
```

## API Endpoints

### Harvest Autocomplete Suggestions
```http
POST /api/autocomplete/harvest/
Content-Type: application/json
{
    "seed_terms": ["ghana travel", "kenya safari", "nigeria tourism"],
    "source_country": "US",
    "max_suggestions": 10
}
```

### Analyze Suggestions
```http
POST /api/autocomplete/analyze/
Content-Type: application/json
{
    "suggestion_ids": [1, 2, 3],
    "force_reanalysis": false
}
```

### Get Suggestions by Market Segment
```http
GET /api/autocomplete/suggestions/?market_segment=diaspora_heritage&journey_stage=consideration
```

### Get Intent Clusters
```http
GET /api/autocomplete/clusters/?market_segment=luxury_safari
```

### Cluster Suggestions
```http
POST /api/autocomplete/cluster/
Content-Type: application/json
{
    "market_segment": "diaspora_heritage",
    "similarity_threshold": 0.8
}
```

## Management Commands

### Harvest Suggestions
```bash
python manage.py harvest_autocomplete --seeds "ghana travel,kenya safari" --country US
```

### Analyze Suggestions
```bash
python manage.py analyze_autocomplete --batch-size 50 --unprocessed-only
```

### Create Intent Clusters
```bash
python manage.py cluster_suggestions --market-segment diaspora_heritage --threshold 0.8
```

## Usage Examples

### Harvest and Analyze Suggestions
```python
from autocomplete.services import AutocompleteHarvestService, AutocompleteAnalysisService

# Harvest suggestions
harvester = AutocompleteHarvestService()
suggestions = harvester.harvest_suggestions([
    'ghana travel', 'kenya safari', 'nigeria tourism'
], source_country='US')

# Analyze suggestions
analyzer = AutocompleteAnalysisService()
for suggestion in suggestions:
    analysis = analyzer.analyze_suggestion(suggestion.suggestion_text)
```

### Query by Market Segment
```python
from autocomplete.models import AutocompleteSuggestion, IntentCluster

# Find diaspora heritage suggestions
heritage_suggestions = AutocompleteSuggestion.objects.filter(
    market_segment='diaspora_heritage',
    journey_stage='consideration'
)

# Get intent clusters for luxury safari
safari_clusters = IntentCluster.objects.filter(
    market_segment='luxury_safari'
).order_by('-variant_count')
```

### Intent Clustering
```python
from autocomplete.services import IntentClusteringService

# Cluster similar suggestions
clustering_service = IntentClusteringService()
clusters = clustering_service.create_clusters(
    market_segment='diaspora_heritage',
    similarity_threshold=0.8
)
```

## Analysis Dimensions

### Market Segmentation
- **Heritage Tourism** - Diaspora reconnection, ancestry exploration
- **Luxury Safari** - High-end wildlife experiences, premium accommodations
- **Cross-Market** - Appeals to both segments
- **General Travel** - Broader tourism interests

### Intent Recognition
- **Research Intent** - "best time to visit", "what to expect"
- **Comparison Intent** - "vs", "compared to", "better than"
- **Booking Intent** - "book", "reserve", "package deals"
- **Safety Intent** - "safe to travel", "security concerns"
- **Cultural Intent** - "culture", "traditions", "heritage sites"

### Journey Stage Mapping
- **Awareness** - Destination discovery, general interest
- **Consideration** - Comparing options, detailed research
- **Decision** - Ready to book, specific planning
- **Logistics** - Trip details, practical planning

## Database Indexes

- `suggestion_hash` - Fast deduplication
- `market_segment` - Market filtering
- `intent_cluster` - Cluster relationships
- `processed` - Processing status
- `market_segment` (IntentCluster) - Cluster filtering

## Integration Points

- **PAA Processing** - Shares intent analysis with PAA questions
- **Agents App** - Provides search behavior context for customer analysis
- **Content Strategy** - Informs SEO and content planning
- **Customer Intelligence** - Reveals real-time search trends and interests

## Data Flow

1. **Harvest** - Collect autocomplete suggestions from Google
2. **Analyze** - Use Claude Opus to determine market segment and intent
3. **Cluster** - Group similar suggestions by intent and meaning
4. **Integrate** - Feed insights into customer analysis and content strategy
