# Heritage Africa Content Intelligence System
# 24A: TRAVEL INTENT SCORE PREPROCESSING
## Version 1.0 | December 27, 2025
## Priority: HIGH - Complete Before PAA Processing Begins

---

# DOCUMENT PURPOSE

This document specifies the travel_intent_score preprocessing step for the 119,234 PAA (People Also Ask) questions in the Heritage Africa database. This score identifies which questions are asked by potential travelers versus academics, expats, or general curiosity searches. The preprocessing enables intelligent filtering and prioritization before questions enter the full EvaluationAgent and TravelAdvisorAgent pipeline defined in Documents 04 and 05.

**Relationship to Other Documents:**
- Precedes Document 25 (Test Data Setup Using PAA Questions)
- Precedes Document 25A (Weaviate Seed Dataset Creation)
- Feeds filtered data into Document 04 (Evaluation Agent)
- Supports Document 08 (Content Production)

---

# EXECUTIVE SUMMARY

## The Problem

The 119,234 PAA questions in the database include a mix of travel-relevant questions and questions that are academic, immigration-focused, or general curiosity. Processing all questions equally through the EvaluationAgent wastes API costs on irrelevant content and pollutes the few-shot learning library with non-travel examples.

## The Solution

Add a travel_intent_score (0.0-1.0) to every PAA question before further processing. This score is derived from three data sources: the PAA question text itself (40% weight), associated related searches (35% weight), and autocomplete suggestions (25% weight). The combination of all three sources provides more reliable classification than any single source.

## Key Benefits

Quality filtering ensures only travel-relevant questions enter the processing pipeline. Cost optimization reduces API costs by not processing irrelevant questions through the full agents. Better training data ensures the 100 pilot PAAs and few-shot library contain only high-value examples. Market intelligence captures demand signals for non-operational destinations that may inform future business decisions.

---

# CRITICAL DISTINCTION: PROCESSING VS. SURFACING

**All destination countries** in the PAA database are processed through travel intent scoring for market intelligence. However, **only operational destinations** have content surfaced to the community.

Non-operational destinations (Nigeria, Senegal, Benin, Ethiopia, Uganda, and others) are processed and stored for future use, but community members asking about these destinations receive a simple response: "Heritage Africa doesn't currently operate trips to [destination]. Would you like to be notified if we add it to our offerings?"

This approach captures market intelligence without creating community management complexity around destinations where Heritage Africa cannot provide operational guidance.

---

# OPERATIONAL DESTINATIONS

Content is surfaced to the community ONLY for these eight destination countries where Heritage Africa operates trips:

| Priority | Destination | Brand | Notes |
|----------|-------------|-------|-------|
| 1 | South Africa | Both | Calibration country - process first |
| 2 | Ghana | Motherland only | Primary heritage destination |
| 3 | Kenya | Both | Safari + Masai cultural heritage |
| 3 | Tanzania (including Zanzibar) | Both | Safari + Stone Town/Zanzibar heritage |
| 4 | Botswana | Majestic | Premium safari destination |
| 5 | Rwanda | Majestic | Preferred gorilla trekking destination |
| 6 | Zimbabwe | Majestic | Victoria Falls |
| 6 | Zambia | Majestic | Victoria Falls |

## Zanzibar Treatment

Zanzibar is part of Tanzania and is treated as such in all processing. PAAs about Zanzibar, Stone Town, and related Tanzanian island destinations are categorized under Tanzania (Priority 3). Zanzibar's heritage significance (Indian Ocean slave trade history, Stone Town's cultural importance) makes it relevant to both Majestic Africa and Motherland Discovery positioning.

## Non-Operational Destinations

The following destinations are PROCESSED for market intelligence but content is NOT SURFACED to the community: Nigeria, Senegal, Benin, Ethiopia, Uganda, and all other African destinations in the PAA database.

---

# THE SCORING SYSTEM

## Score Definition

Each PAA question receives a travel_intent_score from 0.0 to 1.0, where higher scores indicate stronger travel relevance. The score is derived from three data sources with the following weights:

| Data Source | Weight | What It Contributes |
|-------------|--------|---------------------|
| PAA Question Text | 40% | Initial classification based on explicit travel language |
| Related Searches | 35% | Validation or contradiction of travel intent |
| Autocomplete Suggestions | 25% | Pattern reinforcement from query variants |

The combination of all three sources is more reliable than any single source. A question with weak text signals but strong travel-related searches and autocomplete can still receive a high travel_intent_score.

## Score Categories

In addition to the numeric score, each PAA is assigned to one of four categories:

| Category | Score Range | Description |
|----------|-------------|-------------|
| definite_travel | 0.80 - 1.00 | Questions clearly asked by people planning or researching travel. Explicit travel language, logistics, safety for tourists. |
| probable_travel | 0.50 - 0.79 | Questions commonly asked by travelers but without explicit travel language. Cultural context, general safety, heritage topics. Related searches validate travel intent. |
| unlikely_travel | 0.20 - 0.49 | Questions that might occasionally be asked by travelers but are more likely academic or general interest. Weather patterns, historical facts without travel context. |
| not_travel | 0.00 - 0.19 | Questions clearly not travel-related. GDP, population statistics, immigration for residency, political analysis, business/economic questions. |

## Scoring Examples

**Definite Travel (0.80-1.00):**
- "Is South Africa safe to visit?" → 0.95
- "What vaccinations do I need for Tanzania?" → 0.98
- "Best time to visit Kruger National Park" → 0.92
- "What if I don't feel African enough to go to Ghana?" → 0.90 (diaspora heritage concern)

**Probable Travel (0.50-0.79):**
- "What languages are spoken in South Africa?" → 0.72 (if related searches show travel context)
- "What is apartheid?" → 0.68 (heritage travelers research history)
- "South African rand exchange rate" → 0.65 (travelers check currency)

**Unlikely Travel (0.20-0.49):**
- "South Africa climate zones" → 0.35 (likely academic unless related searches show travel)
- "History of Johannesburg" → 0.40 (context-dependent)

**Not Travel (0.00-0.19):**
- "South Africa GDP 2024" → 0.10
- "How to immigrate to South Africa" → 0.15 (residency, not tourism)
- "South Africa unemployment rate" → 0.05

---

# SOURCE COUNTRY VS. DESTINATION COUNTRY

**Critical: The PAA database contains two country dimensions that must not be confused.**

## Definitions

**Destination Country** is where the traveler wants to go. This is the country the question is ABOUT. Example: "Is Cape Town safe?" is about South Africa as a destination.

**Source Country** is where the searcher was physically located when they searched. This is where the question CAME FROM. The same "Is Cape Town safe?" question might be asked by searchers in the US, UK, Nigeria, Canada, Australia, and 33 other countries.

## Why Both Matter

The PAA database contains questions from 38 different source countries. For a given destination like South Africa, there are PAAs sourced from Americans, Brits, Nigerians, Canadians, Australians, and others. Different source countries may reveal different customer segments and concerns. A Nigerian searching "Is South Africa safe?" might have different underlying concerns than an American asking the same question.

## Processing Logic

All PAAs are grouped by DESTINATION country for processing (all South Africa questions together, regardless of where the searcher was located). The SOURCE country metadata is preserved so it flows back into the database. All 38 source countries are included in each destination file.

## Calibration Approach

For the initial calibration of travel intent scoring (South Africa), focus review on US-sourced PAAs since Michael understands the American market best. For the 100 pilot PAAs through EvaluationAgent, include a mix: approximately 60 US, 15 UK, 15 Canada, 10 other sources. This ensures the few-shot library contains examples from multiple source contexts while maintaining calibration confidence.

---

# DATABASE SCHEMA CHANGES

## PostgreSQL (RDS) - REQUIRED

Add the following columns to the heritage_africa.paa_questions table:

```sql
-- File: migrations/xxx_add_travel_intent_score.sql
-- Owner: Silah
-- Execute on: Staging first, then Production

BEGIN;

-- Primary score field (0.00 to 1.00)
ALTER TABLE heritage_africa.paa_questions
ADD COLUMN IF NOT EXISTS travel_intent_score DECIMAL(3,2);

-- Category classification
ALTER TABLE heritage_africa.paa_questions
ADD COLUMN IF NOT EXISTS travel_intent_category VARCHAR(50);
-- Values: 'definite_travel', 'probable_travel', 'unlikely_travel', 'not_travel'

-- Confidence in the score assignment
ALTER TABLE heritage_africa.paa_questions
ADD COLUMN IF NOT EXISTS travel_intent_confidence VARCHAR(20);
-- Values: 'high', 'medium', 'low'

-- Reasoning for audit trail (for edge cases)
ALTER TABLE heritage_africa.paa_questions
ADD COLUMN IF NOT EXISTS travel_intent_reasoning TEXT;

-- Signal from related searches specifically
ALTER TABLE heritage_africa.paa_questions
ADD COLUMN IF NOT EXISTS related_searches_travel_signal DECIMAL(3,2);

-- Index for filtering by score
CREATE INDEX IF NOT EXISTS idx_paa_travel_intent
ON heritage_africa.paa_questions(travel_intent_score)
WHERE travel_intent_score IS NOT NULL;

-- Index for filtering by category
CREATE INDEX IF NOT EXISTS idx_paa_travel_category
ON heritage_africa.paa_questions(travel_intent_category)
WHERE travel_intent_category IS NOT NULL;

COMMIT;
```

**Verification Query (run after migration):**

```sql
SELECT column_name, data_type, is_nullable
FROM information_schema.columns
WHERE table_schema = 'heritage_africa'
  AND table_name = 'paa_questions'
  AND column_name LIKE 'travel_intent%'
ORDER BY ordinal_position;
```

Expected result: Five rows showing travel_intent_score, travel_intent_category, travel_intent_confidence, travel_intent_reasoning, and related_searches_travel_signal columns.

## Weaviate - REQUIRED

Add filtering properties to the PAA_Question class. These enable filtering during semantic search so the EvaluationAgent can retrieve only travel-relevant examples for few-shot learning.

```python
new_properties = [
    {
        "name": "travel_intent_score",
        "dataType": ["number"],
        "description": "Score 0.0-1.0 indicating travel relevance",
        "moduleConfig": {"text2vec-openai": {"skip": true}}
    },
    {
        "name": "travel_intent_category",
        "dataType": ["text"],
        "description": "Category: definite_travel, probable_travel, unlikely_travel, not_travel",
        "moduleConfig": {"text2vec-openai": {"skip": true}}
    }
]
```

Note: Set "skip": true for these properties since they are filtering fields, not content to be vectorized.

## DynamoDB and Redis - NOT REQUIRED

DynamoDB stores customer bookings (heritage_africa_bookings table), not PAA data. Redis is used for session state, caching, and rate limiting. No schema changes needed to either database.

---

# DATA PREPARATION FOR PROCESSING

## Current Data Location

PAAs are stored in PostgreSQL. The database contains both destination_country and source_country fields. Related searches and autocomplete suggestions are linked by foreign key to their parent PAA questions.

## Extraction Query

Eric should use this query to extract denormalized data for each destination country:

```sql
SELECT
    pq.question_id,
    pq.question_text AS paa_question,
    pq.destination_country,
    pq.source_country,
    json_agg(DISTINCT rs.search_text)
        FILTER (WHERE rs.search_text IS NOT NULL) AS related_searches,
    json_agg(DISTINCT ac.suggestion_text)
        FILTER (WHERE ac.suggestion_text IS NOT NULL) AS autocomplete
FROM heritage_africa.paa_questions pq
LEFT JOIN heritage_africa.related_searches rs
    ON pq.question_id = rs.parent_paa_id
LEFT JOIN heritage_africa.autocomplete_suggestions ac
    ON pq.question_id = ac.parent_paa_id
WHERE pq.destination_country = 'ZAF'  -- Change ISO code per destination
GROUP BY pq.question_id, pq.question_text,
    pq.destination_country, pq.source_country
ORDER BY pq.source_country, pq.question_text;
```

## File Organization

Create one CSV file per destination country, containing PAAs from ALL source countries:

- south_africa_paas_all_sources.csv
- ghana_paas_all_sources.csv
- kenya_paas_all_sources.csv
- tanzania_paas_all_sources.csv (includes Zanzibar)
- botswana_paas_all_sources.csv
- rwanda_paas_all_sources.csv
- zimbabwe_paas_all_sources.csv
- zambia_paas_all_sources.csv

Also create files for non-operational destinations (nigeria_paas_all_sources.csv, etc.) for market intelligence processing, though this content will not be surfaced to the community.

## Record Count Verification

Before processing, verify the total record count across all destination files equals approximately 119,234. Run:

```sql
SELECT COUNT(*) FROM heritage_africa.paa_questions;
```

---

# PROCESSING SEQUENCE

## Phase 1: Travel Intent Scoring (This Document)

1. Ambrose uploads South Africa PAAs (all source countries) with related searches and autocomplete to Claude for scoring
2. Claude (Opus 4.5) scores all South Africa PAAs for travel_intent
3. Michael reviews 100-200 scores (focusing on US-sourced) to calibrate scoring criteria
4. Claude adjusts criteria based on any disagreements identified in review
5. Eric imports South Africa scores into PostgreSQL and Weaviate
6. Repeat steps 1-5 for remaining destinations in priority order

## Phase 2: 100 PAA Pilot (Document 25A)

1. From high travel_intent_score PAAs (>0.80), select 100 pilot candidates
2. Include mix of source countries: approximately 60 US, 15 UK, 15 Canada, 10 other
3. Run pilot through full EvaluationAgent analysis (Document 04)
4. Human review validates/corrects interpretations (Document 06)
5. Reviewed examples seed Weaviate few-shot library (Document 25A)

## Phase 3: Full Processing (Documents 04, 14)

1. Process remaining high-scoring PAAs through EvaluationAgent
2. Use Batch API for cost efficiency (Document 14)
3. Human review queue for low-confidence cases (Document 06)
4. Surface content ONLY for operational destinations

---

# TEAM ASSIGNMENTS

## Silah - Infrastructure

1. Execute PostgreSQL migration script on staging database first
2. Run verification query to confirm columns were added correctly
3. If staging succeeds, execute migration on production database
4. Confirm Weaviate access for Eric, or execute Weaviate property additions directly
5. Report completion status to Ambrose

**Deadline: Complete before Ambrose uploads South Africa data for scoring**

## Eric - Agents & Backend

1. Add Weaviate properties (travel_intent_score, travel_intent_category) to PAA_Question class
2. Create data extraction script using the query provided above
3. Create bulk import script that updates both PostgreSQL and Weaviate from CSV
4. Test import script with 10 sample records before full import
5. Update EvaluationAgent to optionally filter by travel_intent_score (backlog item for later)

**Import Script Requirements:**
- Input: CSV with columns question_id, travel_intent_score, travel_intent_category, travel_intent_confidence, travel_intent_reasoning, related_searches_travel_signal
- Update PostgreSQL paa_questions table by question_id
- Update Weaviate PAA_Question objects by postgres_id
- Commit in batches of 1000 records for performance

## Robert - N8N & API

No immediate action required. Future FAQ generation workflows may filter by travel_intent_score to ensure only high-scoring questions become published FAQ content.

## Kefar - UI

No immediate action required. Consider adding travel_intent_score as a filterable column in the Review Interface in future iterations so reviewers can focus on high-value questions.

## Ambrose - Technical Lead

1. Verify Silah completes PostgreSQL migration before data upload
2. Verify Eric's extraction and import scripts are tested and ready
3. Coordinate sequence: Schema changes → Data extraction → Upload to Claude → Scoring → Import
4. Upload South Africa PAA file to Claude for travel intent scoring
5. Escalate any blockers to Michael immediately

---

# SUCCESS CRITERIA

## Schema Migration Complete

- PostgreSQL verification query returns 5 new columns
- Indexes are created and visible in schema inspection
- Weaviate PAA_Question class has travel_intent_score and travel_intent_category properties

## Data Preparation Complete

- Extraction script produces valid CSV with all required columns
- Total records across all destination files approximately equals 119,234
- Related searches and autocomplete properly joined to parent PAAs

## South Africa Calibration Complete

- All South Africa PAAs have travel_intent_score assigned
- Michael has reviewed 100-200 scores and confirmed criteria accuracy
- Any criteria adjustments are documented
- Scores are imported into PostgreSQL and Weaviate

## Ready for Phase 2 Pilot

- 100 highest-value PAAs selected (score > 0.80, mixed source countries)
- Pilot candidates cover key question categories (safety, heritage, logistics, pricing, family)
- EvaluationAgent is ready to process pilot PAAs

---

# DATA FLOW DIAGRAM

```
┌─────────────────────────────────────────────────────────────────────┐
│                     PAA ENRICHMENT DATA FLOW                        │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  1. Eric extracts PAAs from PostgreSQL (denormalized with          │
│     related searches and autocomplete)                              │
│                              │                                      │
│                              ▼                                      │
│  2. Ambrose uploads destination file to Claude                      │
│                              │                                      │
│                              ▼                                      │
│  3. Claude (Opus 4.5) analyzes each PAA                            │
│     - Reviews question text (40% weight)                            │
│     - Reviews related searches (35% weight)                         │
│     - Reviews autocomplete suggestions (25% weight)                 │
│     - Assigns travel_intent_score (0.0-1.0)                         │
│     - Assigns category and provides reasoning                       │
│                              │                                      │
│                              ▼                                      │
│  4. Claude outputs enriched CSV                                     │
│     question_id | score | category | confidence | reasoning         │
│                              │                                      │
│                              ▼                                      │
│  5. Michael reviews sample scores to calibrate                      │
│                              │                                      │
│                              ▼                                      │
│  6. Eric's import script updates databases                          │
│     - PostgreSQL: UPDATE paa_questions SET travel_intent_score...   │
│     - Weaviate: Update PAA_Question objects                         │
│                              │                                      │
│                              ▼                                      │
│  7. High-scoring PAAs (>0.80) become pilot candidates               │
│     - Select top 100 for full EvaluationAgent processing            │
│     - Human review validates interpretations                        │
│     - Reviewed examples seed Weaviate few-shot library              │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

# HISTORICAL NOTE

This document emerged from a strategic conversation on December 27, 2025, when Michael identified that many PAA questions in the database appeared irrelevant to travel. Rather than processing all 119,234 questions equally through the expensive EvaluationAgent pipeline, this preprocessing step filters and scores questions first, ensuring resources are focused on travel-relevant content.

The travel_intent_score approach was chosen over binary filtering to preserve flexibility—different use cases can apply different thresholds, and no data is permanently discarded.

---

*Document created: December 27, 2025*
*Version: 1.0*
*Originated by: Michael (identified need for travel intent preprocessing)*
*Systematized by: Claude (Opus 4.5)*
*Status: Ready for Team Implementation*
