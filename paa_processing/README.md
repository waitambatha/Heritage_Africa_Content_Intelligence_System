# PAA Processing Application

Extracts and analyzes "People Also Ask" (PAA) questions from Google search results to understand customer intent patterns and build comprehensive travel intelligence.

## Purpose

This application harvests PAA questions related to African travel and heritage tourism, then analyzes them across 21 dimensional categories to understand customer psychology, commercial intent, and content opportunities.

## Key Components

### Services (`services.py`)
- **PAAExtractionService** - Extracts PAA questions from Google search
- **PAAAnalysisService** - Analyzes questions using Claude Opus across 21 dimensions
- **KeywordService** - Manages keyword seeds and metrics
- **FacebookService** - Extracts social media comments for additional intelligence

### Models

#### Seed
Initial keyword seeds for PAA extraction.

**Fields:**
- `category` - Keyword category
- `seed` - Unique seed keyword
- `processed` - Whether seed has been processed
- `created_at` - Creation timestamp

#### Keyword
Extracted keywords with search metrics.

**Fields:**
- `category` - Keyword category
- `keyword` - Keyword text
- `competition` - Competition score (0-1)
- `competition_level` - Competition level (low/medium/high)
- `cpc` - Cost per click
- `high_top_of_page_bid` - High bid estimate
- `low_top_of_page_bid` - Low bid estimate
- `search_volume` - Monthly search volume

#### PAA
Core model storing PAA questions with comprehensive 21-dimensional analysis.

**Geographic Dimensions (1-3):**
- `destination_country` - Target country
- `destination_region` - Specific region/city
- `destination_specifics` - Detailed location info

**Temporal Dimensions (4-6):**
- `time_of_year` - Seasonal preferences
- `trip_duration` - Length of stay
- `booking_timeline` - How far in advance

**Traveler Dimensions (7-10):**
- `traveler_type` - Solo, couple, family, group
- `group_size` - Number of travelers
- `age_categories` - Age demographics
- `special_requirements` - Accessibility, dietary, etc.

**Intent Dimensions (11-14):**
- `primary_intent` - Main travel purpose
- `secondary_intents` - Additional motivations
- `booking_stage` - Research, comparison, booking
- `urgency_level` - Decision timeline urgency (1-5)

**Concern Dimensions (15-17):**
- `primary_concern` - Main worry/question
- `safety_concerns` - Security-related concerns
- `logistical_concerns` - Practical planning issues

**Commercial Dimensions (18-21):**
- `price_sensitivity` - Budget consciousness
- `budget_indicators` - Price range signals
- `value_expectations` - What they expect for money
- `conversion_probability` - Likelihood to book (0-1)

**Additional Analysis:**
- `emotional_trigger` - Psychological motivators
- `anxiety_indicators` - Stress/worry signals
- `decision_factors` - Key decision criteria
- `commercial_value` - Business value score
- `keyword_difficulty` - SEO difficulty (1-100)
- `priority_score` - Content priority ranking
- `content_type_recommendation` - Suggested content format
- `target_funnel_stage` - Marketing funnel position
- `recommended_cta` - Call-to-action suggestion

#### FacebookComment
Social media comments for additional customer intelligence.

**Fields:**
- `comment_id` - Unique Facebook comment ID
- `post_id` - Parent post ID
- `ad_id` - Advertisement ID if from ad
- `comment_text` - Comment content
- `author_name` - Commenter name
- `created_time` - Original comment timestamp
- `like_count` - Number of likes
- `reply_count` - Number of replies
- `sentiment_score` - Sentiment analysis (-1 to 1)
- `embedding_vector` - Vector representation for similarity

#### RelatedSearch
Related search terms for PAA questions.

**Fields:**
- `paa` - Foreign key to PAA question
- `search_term` - Related search phrase
- `relevance_score` - Relevance to parent PAA
- `search_volume` - Monthly search volume

## API Endpoints

### Extract PAA Questions
```http
POST /api/paa/extract/
Content-Type: application/json
{
    "seeds": ["ghana travel", "kenya safari"],
    "max_questions": 100
}
```

### Analyze PAA Questions
```http
POST /api/paa/analyze/
Content-Type: application/json
{
    "question_ids": [1, 2, 3],
    "force_reanalysis": false
}
```

### Get PAA Analysis
```http
GET /api/paa/questions/?destination_country=Ghana&primary_intent=heritage
```

### Bulk Process Seeds
```http
POST /api/paa/process-seeds/
Content-Type: application/json
{
    "category": "heritage_tourism",
    "batch_size": 50
}
```

## Management Commands

### Extract PAA Questions
```bash
python manage.py extract_paa --seeds "ghana travel,kenya safari" --limit 100
```

### Analyze Questions
```bash
python manage.py analyze_paa --batch-size 50 --unprocessed-only
```

### Import Keywords
```bash
python manage.py import_keywords --file keywords.csv --category heritage
```

## Usage Examples

### Extract and Analyze PAA Questions
```python
from paa_processing.services import PAAExtractionService, PAAAnalysisService

# Extract questions
extractor = PAAExtractionService()
questions = extractor.extract_from_seeds(['ghana travel', 'kenya safari'])

# Analyze questions
analyzer = PAAAnalysisService()
for question in questions:
    analysis = analyzer.analyze_question(question.question_text)
```

### Query Analyzed Data
```python
from paa_processing.models import PAA

# Find heritage-related questions
heritage_questions = PAA.objects.filter(
    primary_intent='heritage_tourism',
    destination_country='Ghana',
    conversion_probability__gte=0.7
)

# Get high-priority content opportunities
priority_content = PAA.objects.filter(
    priority_score__gte=8.0,
    processed=True
).order_by('-priority_score')
```

## Database Indexes

- `destination_country, primary_intent` - Geographic + intent filtering
- `traveler_type, primary_concern` - Traveler segmentation
- `conversion_probability, commercial_value` - Commercial analysis
- `processed` - Processing status
- `priority_score` - Content prioritization
- `post_id` - Facebook comment grouping
- `sentiment_score` - Sentiment analysis

## Integration Points

- **Agents App** - Uses PAA insights for customer inquiry analysis
- **Autocomplete App** - Shares intent clustering with autocomplete suggestions
- **Content Strategy** - Provides data for content planning and SEO
- **Customer Intelligence** - Feeds into customer journey mapping
