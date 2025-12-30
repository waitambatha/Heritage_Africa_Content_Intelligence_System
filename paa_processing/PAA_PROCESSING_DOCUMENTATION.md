# PAA Processing App - Complete Documentation

## Table of Contents
1. [Overview](#overview)
2. [Database Schema](#database-schema)
3. [Core Services](#core-services)
4. [Processing Pipeline](#processing-pipeline)
5. [API Endpoints](#api-endpoints)
6. [Management Commands](#management-commands)
7. [Admin Interface](#admin-interface)
8. [File Structure](#file-structure)

---

## 1. Overview

The **PAA Processing App** is a Django application that implements a comprehensive content intelligence system for Heritage Africa Safaris. It processes "People Also Ask" (PAA) questions through AI analysis to generate actionable business insights.

### Purpose
- **Extract** PAA questions from search engines
- **Analyze** questions using Claude AI for psychological and commercial insights
- **Enrich** data with related searches and Facebook comments
- **Store** results in PostgreSQL and Weaviate for retrieval
- **Provide** API access for integration with other systems

### Key Features
- 39-column comprehensive analysis per PAA question
- Claude AI integration for psychological profiling
- Weaviate vector database for semantic search
- Facebook comments integration for social intelligence
- REST API for external system integration

---

## 2. Database Schema

### 2.1 PAA Table (Main Entity)
**File**: `models.py` - `PAA` class
**Purpose**: Stores comprehensive analysis of each PAA question

#### Core Fields
- `question_text` (TextField): The actual PAA question
- `question_hash` (CharField): MD5 hash for duplicate detection
- `processed` (BooleanField): Processing status flag

#### Geographic Dimensions (Columns 1-3)
- `destination_country`: Target country (Kenya, Tanzania, etc.)
- `destination_region`: Specific region within country
- `destination_specifics`: Detailed location information

#### Temporal Dimensions (Columns 4-6)
- `time_of_year`: Seasonal preferences (dry season, migration, etc.)
- `trip_duration`: Length of stay indicators
- `booking_timeline`: How far in advance they're planning

#### Traveler Dimensions (Columns 7-10)
- `traveler_type`: solo, couple, family, group
- `group_size`: Number of travelers
- `age_categories`: Age demographics
- `special_requirements`: Accessibility, dietary needs, etc.

#### Intent Dimensions (Columns 11-14)
- `primary_intent`: research, planning, booking, comparison
- `secondary_intents`: Additional motivations
- `booking_stage`: Where in the funnel they are
- `urgency_level`: 1-10 scale of booking urgency

#### Concern Dimensions (Columns 15-17)
- `primary_concern`: Main worry or question
- `safety_concerns`: Security-related worries
- `logistical_concerns`: Practical planning issues

#### Commercial Dimensions (Columns 18-21)
- `price_sensitivity`: Budget consciousness indicators
- `budget_indicators`: Specific budget signals
- `value_expectations`: What they expect for their money
- `conversion_probability`: 0-1 likelihood to book

#### Psychological Insights (Columns 22-24)
- `emotional_trigger`: Underlying emotional driver
- `anxiety_indicators`: Specific fears or concerns
- `decision_factors`: What influences their choice

#### Commercial Intelligence (Columns 25-27)
- `commercial_value`: Estimated revenue potential
- `keyword_difficulty`: SEO competition level
- `priority_score`: Overall content priority ranking

#### Content Strategy (Columns 28-30)
- `content_type_recommendation`: blog, guide, comparison
- `target_funnel_stage`: awareness, consideration, decision
- `recommended_cta`: Suggested call-to-action

### 2.2 Seed Table
**File**: `models.py` - `Seed` class
**Purpose**: Initial keyword seeds for PAA extraction

#### Fields
- `category`: safari-destinations, safari-types, wildlife, etc.
- `seed`: The actual keyword (e.g., "Kenya safari")
- `processed`: Whether PAAs have been extracted for this seed

#### Usage
Seeds are used to generate PAA questions through DataForSEO API. Each seed can generate 5-10 related PAA questions.

### 2.3 FacebookComment Table
**File**: `models.py` - `FacebookComment` class
**Purpose**: Social intelligence from Facebook ads and posts

#### Fields
- `comment_id`: Unique Facebook comment identifier
- `post_id`/`ad_id`: Source post or ad
- `comment_text`: The actual comment content
- `author_name`: Commenter's name
- `sentiment_score`: -1 to 1 sentiment analysis
- `like_count`/`reply_count`: Engagement metrics
- `embedding_vector`: Vector representation for similarity search

#### Usage
Comments provide real customer voice data that enriches PAA analysis. Similar comments are found using vector search and included in Claude AI prompts.

### 2.4 RelatedSearch Table
**File**: `models.py` - `RelatedSearch` class
**Purpose**: Related searches for each PAA question

#### Fields
- `paa`: Foreign key to PAA question
- `search_term`: Related search query
- `relevance_score`: How relevant this search is (0-1)
- `search_volume`: Monthly search volume

#### Usage
Provides additional context about what users search for related to each PAA question.

### 2.5 Keyword Table
**File**: `models.py` - `Keyword` class
**Purpose**: Extracted keywords with search metrics

#### Fields
- `keyword`: The keyword phrase
- `competition`: Competition level (0-1)
- `cpc`: Cost per click
- `search_volume`: Monthly searches
- `competition_level`: low/medium/high

---

## 3. Core Services

### 3.1 DataForSEOService
**File**: `services.py` - `DataForSEOService` class
**Purpose**: Interface with DataForSEO API for PAA extraction

#### Methods
- `get_paa_questions(keyword)`: Extract PAA questions for a keyword
- `get_related_searches(keyword)`: Get related searches

#### Current Status
Mock implementation - returns sample data. Production would integrate with actual DataForSEO API.

### 3.2 RelatedSearchAnalyzer
**File**: `services.py` - `RelatedSearchAnalyzer` class
**Purpose**: Analyze PAA questions and extract related searches

#### Methods
- `analyze_paa_question(paa)`: Main analysis method
- `_extract_keywords(text)`: Extract keywords from question text

#### Process
1. Extract keywords from PAA question
2. Get related searches for each keyword
3. Store related searches in database
4. Return analysis summary

### 3.3 ClaudeAnalyzer
**File**: `services.py` - `ClaudeAnalyzer` class
**Purpose**: AI analysis using Claude for comprehensive insights

#### Configuration
- **Model**: Uses Heritage Africa's Opus configuration
- **Temperature**: 0.3 for consistent results
- **Max Tokens**: 4000 for detailed analysis

#### Methods
- `analyze_paa_question(question, comments, metrics)`: Main analysis
- `_create_analysis_prompt()`: Generate comprehensive prompt
- `_get_fallback_analysis()`: Fallback if AI fails

#### Analysis Process
1. Create comprehensive prompt with:
   - PAA question text
   - Related Facebook comments
   - Search metrics
   - Specific analysis requirements
2. Send to Claude AI
3. Parse JSON response
4. Extract all 39 analysis dimensions
5. Return structured data

#### Prompt Structure
```
Analyze this African travel question comprehensively:

QUESTION: [PAA question]

SEARCH METRICS:
- Search Volume: [volume]
- CPC: $[cost]
- Competition: [level]

CUSTOMER COMMENTS:
[Related Facebook comments]

Return JSON with exact fields for all 39 columns...
```

### 3.4 WeaviateService
**File**: `services.py` - `WeaviateService` class
**Purpose**: Vector database operations for semantic search

#### Methods
- `store_paa_question(paa)`: Store PAA in vector database
- `find_similar_paas(question_text)`: Find semantically similar questions

#### Usage
Enables the EvaluationAgent to find similar PAA questions for few-shot learning and context enrichment.

### 3.5 PAAPipeline
**File**: `services.py` - `PAAPipeline` class
**Purpose**: Main orchestrator that coordinates all services

#### Process Flow
1. **Input**: PAA question text and optional seed
2. **Duplicate Check**: Check if question already processed
3. **Create PAA Record**: Store initial question in database
4. **Related Search Analysis**: Extract and store related searches
5. **Facebook Comments**: Find related comments using keyword matching
6. **Search Metrics**: Get search volume, CPC, competition data
7. **Claude AI Analysis**: Comprehensive psychological and commercial analysis
8. **Update Database**: Store all analysis results in PAA record
9. **Weaviate Storage**: Store in vector database for semantic search
10. **Mark Complete**: Set processed=True

---

## 4. Processing Pipeline

### 4.1 Batch Processing Flow
**Purpose**: Pre-process large volumes of PAA questions before launch

```
1. Load Seeds → 2. Extract PAAs → 3. Analyze → 4. Store → 5. Index
     ↓              ↓              ↓         ↓         ↓
   Seeds Table → DataForSEO API → Claude → PostgreSQL → Weaviate
```

#### Step-by-Step Process
1. **Seed Loading**: Load keyword seeds into database
2. **PAA Extraction**: Use DataForSEO to get PAA questions for each seed
3. **Related Search Analysis**: Extract related searches and keywords
4. **Facebook Comment Matching**: Find relevant social comments
5. **Claude AI Analysis**: Comprehensive 39-column analysis
6. **Database Storage**: Store all results in PostgreSQL
7. **Vector Indexing**: Store in Weaviate for semantic search

### 4.2 Live Processing Flow
**Purpose**: Process individual customer questions in real-time

```
Customer Question → EvaluationAgent → Weaviate Search → Enhanced Analysis
```

#### Integration Points
- **Input**: Customer question from chat/email/form
- **Similarity Search**: Find similar processed PAAs
- **Context Enrichment**: Add related searches and analysis
- **Enhanced Response**: Return enriched analysis to EvaluationAgent

---

## 5. API Endpoints

### 5.1 PAA Endpoints
**File**: `views.py` - `PAAViewSet` class

#### GET /api/v1/paa/paas/
**Purpose**: List PAA questions with filtering
**Parameters**:
- `processed`: Filter by processing status
- `destination`: Filter by destination country
- `traveler_type`: Filter by traveler type
- `min_commercial_value`: Filter by minimum commercial value

#### POST /api/v1/paa/paas/process_question/
**Purpose**: Process a new PAA question through the pipeline
**Body**: `{"question_text": "What is the best time to visit Kenya?"}`
**Response**: Complete PAA analysis with all 39 fields

#### GET /api/v1/paa/paas/analytics/
**Purpose**: Get comprehensive analytics
**Returns**:
- Total questions processed
- Average commercial value
- Top destinations
- Top traveler types
- High-value opportunities count

#### GET /api/v1/paa/paas/search_similar/?q=query
**Purpose**: Semantic search for similar questions
**Returns**: List of similar PAAs with distance scores

### 5.2 Seed Endpoints
**File**: `views.py` - `SeedViewSet` class

#### POST /api/v1/paa/seeds/{id}/process_seed/
**Purpose**: Process all PAA questions for a specific seed
**Process**: Generates 5 PAA questions per seed and processes them

### 5.3 Facebook Comment Endpoints
**File**: `views.py` - `FacebookCommentViewSet` class

#### GET /api/v1/paa/facebook-comments/analytics/
**Purpose**: Social intelligence analytics
**Returns**: Sentiment analysis, engagement metrics

---

## 6. Management Commands

### 6.1 load_seed_data
**File**: `management/commands/load_seed_data.py`
**Purpose**: Load initial seed keywords into database

#### Seeds Loaded
- **Safari Destinations**: Kenya, Tanzania, Uganda, Rwanda, etc.
- **Safari Types**: luxury, budget, family, honeymoon, etc.
- **Wildlife**: big five, gorilla trekking, migration, etc.
- **Activities**: hot air balloon, walking safari, etc.
- **Accommodation**: safari lodge, tented camp, etc.

#### Usage
```bash
python manage.py load_seed_data
```

### 6.2 process_paa_questions
**File**: `management/commands/process_paa_questions.py`
**Purpose**: Process PAA questions through the complete pipeline

#### Options
- `--question "text"`: Process single question
- `--seed-id 1`: Process questions from specific seed
- `--batch-size 10`: Process batch of unprocessed questions

#### Usage Examples
```bash
# Process single question
python manage.py process_paa_questions --question "What wildlife can I see in Kenya?"

# Process from seed
python manage.py process_paa_questions --seed-id 1

# Process batch
python manage.py process_paa_questions --batch-size 5
```

---

## 7. Admin Interface

### 7.1 PAA Admin
**File**: `admin.py` - `PAAAdmin` class
**Purpose**: Comprehensive admin interface for PAA management

#### Features
- **List View**: Shows key fields with filtering
- **Detail View**: Organized fieldsets for all 39 columns
- **Actions**: Reprocess questions, mark as processed
- **Search**: Full-text search on questions and destinations
- **Filters**: By processing status, destination, traveler type

#### Fieldset Organization
- Basic Information
- Geographic Dimensions
- Temporal Dimensions
- Traveler Dimensions
- Intent & Concerns
- Commercial Intelligence
- Psychological Insights
- Content Strategy
- Processing Metadata

### 7.2 Seed Admin
**File**: `admin.py` - `SeedAdmin` class
**Purpose**: Manage keyword seeds

#### Features
- **Bulk Actions**: Mark seeds as processed/unprocessed
- **Category Filtering**: Filter by seed category
- **Processing Status**: Track which seeds have been processed

### 7.3 Facebook Comment Admin
**File**: `admin.py` - `FacebookCommentAdmin` class
**Purpose**: Manage social intelligence data

#### Features
- **Sentiment Filtering**: Filter by positive/negative/neutral
- **Engagement Metrics**: Sort by likes and replies
- **Processing Status**: Track comment processing

---

## 8. File Structure

```
paa_processing/
├── __init__.py
├── models.py              # Database models (PAA, Seed, FacebookComment, etc.)
├── services.py            # Core business logic and AI integration
├── views.py               # REST API endpoints and viewsets
├── serializers.py         # API serialization for JSON responses
├── admin.py               # Django admin interface configuration
├── urls.py                # URL routing for API endpoints
├── apps.py                # Django app configuration
├── migrations/            # Database migration files
│   └── 0001_initial.py    # Initial table creation
└── management/            # Custom management commands
    └── commands/
        ├── load_seed_data.py        # Load initial seeds
        └── process_paa_questions.py # Process PAA pipeline
```

### File Responsibilities

#### models.py
- **Database Schema**: Defines all table structures
- **Relationships**: Foreign keys and constraints
- **Indexes**: Performance optimization
- **Validation**: Data integrity rules

#### services.py
- **Business Logic**: Core processing algorithms
- **AI Integration**: Claude API communication
- **Vector Database**: Weaviate operations
- **Pipeline Orchestration**: Coordinates all services

#### views.py
- **API Endpoints**: REST API implementation
- **Request Handling**: Process HTTP requests
- **Response Formatting**: JSON response generation
- **Authentication**: API security (currently AllowAny for testing)

#### serializers.py
- **Data Serialization**: Convert models to JSON
- **Input Validation**: Validate API inputs
- **Field Selection**: Control which fields are exposed
- **Nested Relationships**: Handle related data

#### admin.py
- **Admin Interface**: Django admin customization
- **Bulk Operations**: Mass data operations
- **Filtering**: Advanced filtering options
- **Custom Actions**: Reprocessing and management

---

## 9. Integration Points

### 9.1 With EvaluationAgent
The PAA Processing app is designed to enhance the EvaluationAgent:

1. **Pre-processed Data**: Provides rich context for customer questions
2. **Semantic Search**: Finds similar questions for few-shot learning
3. **Commercial Intelligence**: Adds business value assessment
4. **Related Searches**: Enriches context with related queries

### 9.2 With Weaviate
- **Storage**: PAA questions stored as vectors
- **Retrieval**: Semantic search for similar questions
- **Embeddings**: OpenAI text-embedding-3-small integration

### 9.3 With PostgreSQL
- **Relational Data**: Complex relationships and constraints
- **Analytics**: Business intelligence queries
- **Performance**: Optimized indexes for fast queries
- **Integrity**: ACID compliance for data consistency

---

## 10. Current Status & Next Steps

### Current Status
- ✅ **Database**: All tables created and operational
- ✅ **Pipeline**: Complete processing flow working
- ✅ **API**: REST endpoints functional
- ✅ **Admin**: Management interface available
- ✅ **Commands**: Batch processing operational

### Limitations
- **DataForSEO**: Mock implementation (needs API key)
- **Weaviate**: Vector storage needs OpenAI API key
- **Facebook**: Mock comments (needs integration)

### Next Steps
1. **API Integration**: Connect real DataForSEO API
2. **Vector Storage**: Configure OpenAI key for Weaviate
3. **Social Intelligence**: Implement Facebook comments extraction
4. **EvaluationAgent**: Integrate with enhanced evaluation system
5. **Production**: Deploy with full API integrations


## seed ## 

1. Timing: "When to visit?"
2. Cost: "How much does it cost?"
3. Safety: "Is it safe for families?"
4. Preparation: "What to pack?"
5. Duration: "How long to spend?"
---

This documentation provides a complete understanding of the PAA Processing app, its architecture, and how each component contributes to the overall content intelligence system for Heritage Africa Safaris.
