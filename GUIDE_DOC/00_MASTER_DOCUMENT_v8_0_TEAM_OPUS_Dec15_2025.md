# Heritage Africa Content Intelligence System
# MASTER DOCUMENT - TEAM VERSION
## Version 8.0 **OPUS** | December 15, 2025
## **COMPLETE: Customer Context System + Insight Extraction | Code Freeze Dec 24 | Launch Jan 6**

---

**NOTE TO DEVELOPMENT TEAM:** This is the authoritative master document reflecting all decisions through December 15:
- Autocomplete pre-launch (8.5 system quality)
- Learning Loop Enhancements (maximizes human review value)
- Customer Context System (Documents 27, 28) - personalized concierge experience
- Insight Extraction - automatic profile enrichment from conversations
- Code freeze December 24
- Launch January 6, 2026

---

# DOCUMENT CONTROL

| Field | Value |
|-------|-------|
| Version | 8.0 |
| Previous | 7.0 |
| Updated | December 15, 2025 |
| Status | Production Ready |
| Key Changes | Customer Context System (27, 28), Insight Extraction added |

---

# DECEMBER 15 CRITICAL UPDATES

## 1. Autocomplete Pre-Launch (Confirmed from Dec 6)

Autocomplete integration enables cluster-aware human review, achieving 8.5 system quality at launch.

## 2. Learning Loop Enhancements (From Dec 7)

The human review interface includes response quality rating, teaching value rating, misinterpretation pattern flagging, and engagement signal tracking.

## 3. Customer Context System (NEW - Dec 13-15)

The system now includes complete customer personalization:

**CustomerProfileService (Document 27)** assembles unified 360° customer views by combining PostgreSQL profiles (interactions, preferences, persona) with DynamoDB booking history. When a customer messages, the system knows their complete history before generating any response.

**Data Ingest Layer (Document 28)** provides webhooks from GoHighLevel and Typeform that automatically populate customer profiles. When a contact is created or updated in GHL, or when someone completes a quiz, their profile is immediately enriched.

**Insight Extraction (NEW - Dec 15)** automatically extracts profile-worthy information from conversations. When Angela mentions "we're celebrating my mother's 70th birthday and she uses a wheelchair," the system extracts: occasion = "mother's 70th birthday," companions = "traveling with mother," special_requirements = ["wheelchair accessibility"]. This happens after every interaction.

**Why This Matters:** Angela contacts you in October about Ghana trips with family, mentions her budget. Two months later she returns. The system recognizes her immediately, knows her interests, concerns, and travel context, and picks up exactly where you left off. This is the "human advisor with memory" experience.

## 4. Timeline Confirmation

| Event | Date |
|-------|------|
| Implementation start | December 8 (Monday) |
| DynamoDB operational | December 15 (Monday noon) |
| CustomerProfileService complete | December 15 (Monday EOD) |
| GHL webhook operational | December 16 (Tuesday EOD) |
| Insight Extraction complete | December 17 (Wednesday EOD) |
| Code freeze | December 24 (Tuesday) |
| Launch | January 6, 2026 (Monday) |

---

# SYSTEM QUALITY RATINGS

| Configuration | Rating | Status |
|--------------|--------|--------|
| PAA Only | 6.5 | Not acceptable |
| PAA + Related Searches | 8.0 | Minimum acceptable |
| PAA + Related Searches + Autocomplete | 8.5 | Launch target |
| + Learning Loop Enhancements | 8.5+ | Long-term improvement |
| + Customer Context System | 9.0 | Personalized concierge |

---

# EXECUTIVE SUMMARY

## What We're Building

Heritage Africa's Content Intelligence System is an AI-powered platform that transforms how we understand and serve travelers interested in African experiences. The system analyzes customer inquiries with sophisticated multi-interpretation reasoning, generates responses that serve multiple possible situations simultaneously, learns from human review to continuously improve, and remembers each customer's complete history to provide truly personalized service.

## Scale

The system processes **119,234 People Also Ask (PAA) questions** extracted from **36 countries**, representing the actual questions real people ask about African travel.

## Dual Brand Architecture

**Motherland Discovery** — Heritage tourism for African diaspora. Ghana, Senegal, Benin, Nigeria, South Africa, Tanzania. Emotional core: belonging, roots, identity, homecoming.

**Majestic Africa** — Wildlife safari and luxury travel. Kenya, Tanzania, South Africa, Botswana, Rwanda, Uganda. Emotional core: adventure, wonder, bucket list, natural world.

**Critical principle:** Both brands can include both wildlife AND heritage experiences.

---

# CUSTOMER CONTEXT ARCHITECTURE

```
Customer Interaction Arrives
        │
        ▼
┌───────────────────────────────────────────────────────────┐
│  STEP 0: Customer Identification & Context Assembly       │
│  - Lookup by phone/email in PostgreSQL                    │
│  - Retrieve profile (persona, interests, concerns)        │
│  - Retrieve booking history from DynamoDB                 │
│  - Assemble unified context for agents                    │
│  Reference: Document 27 (CustomerProfileService)          │
└───────────────────────────────────────────────────────────┘
        │
        ▼
┌───────────────────────────────────────────────────────────┐
│  STEPS 1-3: Interpretation Pipeline                       │
│  (Weaviate → Claude → Autocomplete)                       │
│  Customer context informs interpretation                  │
│  Reference: Documents 04, 04B, 04C                        │
└───────────────────────────────────────────────────────────┘
        │
        ▼
┌───────────────────────────────────────────────────────────┐
│  STEP 4: Response Generation                              │
│  TravelAdvisorAgent receives full customer context        │
│  Response personalized to customer history and preferences│
│  Reference: Document 05                                   │
└───────────────────────────────────────────────────────────┘
        │
        ▼
┌───────────────────────────────────────────────────────────┐
│  STEP 5: Insight Extraction (NEW)                         │
│  - Analyze conversation for profile-worthy information    │
│  - Extract interests, concerns, travel dates, companions  │
│  - Update customer_profiles with new insights             │
│  - Invalidate cache for fresh data on next request        │
│  Reference: Document 28A (Insight Extraction)             │
└───────────────────────────────────────────────────────────┘
        │
        ▼
┌───────────────────────────────────────────────────────────┐
│  STEP 6: Interaction Storage                              │
│  - Store message and response in customer_interactions    │
│  - Track engagement signals for learning                  │
│  - Update interaction count and timestamps                │
│  Reference: Documents 02, 07                              │
└───────────────────────────────────────────────────────────┘
```

---

# DATA INGEST ARCHITECTURE

```
┌─────────────────────────────────────────────────────────────┐
│                    EXTERNAL DATA SOURCES                     │
│                                                              │
│  ┌─────────────┐   ┌─────────────┐   ┌─────────────────────┐│
│  │ GoHighLevel │   │  Typeform   │   │  Conversations      ││
│  │   (CRM)     │   │  (Quizzes)  │   │  (Every message)    ││
│  └──────┬──────┘   └──────┬──────┘   └──────────┬──────────┘│
│         │                 │                      │           │
└─────────┼─────────────────┼──────────────────────┼───────────┘
          │                 │                      │
          │ Webhook         │ Webhook              │ After each
          │                 │                      │ interaction
          ▼                 ▼                      ▼
┌─────────────────────────────────────────────────────────────┐
│                     DATA INGEST LAYER                        │
│                                                              │
│  ┌─────────────┐   ┌─────────────┐   ┌─────────────────────┐│
│  │ GHL Webhook │   │Quiz Webhook │   │ Insight Extractor   ││
│  │ Processor   │   │ Processor   │   │                     ││
│  └──────┬──────┘   └──────┬──────┘   └──────────┬──────────┘│
│         │                 │                      │           │
│         └────────────┬────┴──────────────────────┘           │
│                      │                                       │
│                      ▼                                       │
│              ┌───────────────┐                               │
│              │ProfileBuilder │                               │
│              │   Service     │                               │
│              └───────┬───────┘                               │
│                      │                                       │
└──────────────────────┼───────────────────────────────────────┘
                       │
                       ▼
            ┌─────────────────────┐
            │  customer_profiles  │
            │    (PostgreSQL)     │
            └─────────────────────┘
```

Reference: Document 28 (Data Ingest Layer)

---

# 3-STEP INTERPRETATION ARCHITECTURE

```
Customer Question
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 1: Weaviate Retrieval                                 │
│  - Retrieve similar PAAs with Related Searches data         │
│  - High teaching_value examples prioritized                 │
│  - Few-shot examples contain enrichment                     │
└─────────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 2: Claude Analysis                                    │
│  - Multi-interpretation reasoning                           │
│  - Enriched few-shot examples guide analysis                │
│  - Customer context informs interpretation                  │
│  - Produces interpretation weights                          │
└─────────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│  STEP 3: Autocomplete Boost                                 │
│  - Check query against known variant clusters               │
│  - Apply confidence boost for matched patterns              │
│  - Reduce unnecessary disambiguation                        │
└─────────────────────────────────────────────────────────────┘
        │
        ▼
   Final Interpretation Output
   (to TravelAdvisorAgent with customer context)
```

---

# LEARNING LOOP ARCHITECTURE

## Human Review Flow (Enhanced)

```
PAA Question for Review
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│  CONTEXT DISPLAY                                            │
│  - Autocomplete cluster (if matched)                        │
│  - Related Searches journey stage                           │
│  - Similar variant phrasings                                │
└─────────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│  INTERPRETATION REVIEW                                      │
│  - System interpretations displayed                         │
│  - Reviewer selects correct interpretation                  │
│  - Contrastive reasoning captured                           │
└─────────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│  RESPONSE QUALITY                                           │
│  - TravelAdvisorAgent response displayed                    │
│  - Rating 1-5 for response quality                          │
│  - Notes required if rating ≤ 2                             │
└─────────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│  TEACHING VALUE                                             │
│  - Rating 1-5 for instructional value                       │
│  - High-value examples (4-5) become anchor few-shots        │
│  - Retrieved preferentially for future similar queries      │
└─────────────────────────────────────────────────────────────┘
        │
        ▼
┌─────────────────────────────────────────────────────────────┐
│  PATTERN TRACKING (if marking wrong)                        │
│  - Identify recurring misinterpretation patterns            │
│  - Safety vs Belonging, Price vs Value, etc.                │
│  - Enables systematic improvement                           │
└─────────────────────────────────────────────────────────────┘
        │
        ▼
   Review Saved → Weaviate Updated → Future Queries Improved
```

---

# TIMELINE OVERVIEW

| Date | Day | Event |
|------|-----|-------|
| December 8 | Monday | Implementation begins |
| December 10 | Wednesday | Redis operational |
| December 11 | Thursday | RelatedSearchAnalyzer complete, EvaluationAgent core |
| December 12 | Friday AM | Database enrichment verified |
| December 12 | Friday PM | Autocomplete harvesting starts (overnight) |
| December 13 | Saturday | Autocomplete analysis + clusters complete |
| December 14 | Sunday | Autocomplete integration complete, DynamoDB setup begins |
| December 15 | Monday AM | **DynamoDB operational** |
| December 15 | Monday PM | **CustomerProfileService complete** |
| December 16 | Tuesday | SQS operational, **GHL webhook operational** |
| December 17 | Wednesday | Weaviate operational, Learning Loop complete, **Insight Extraction complete** |
| December 19 | Friday | Integration testing complete |
| December 21 | Sunday | **GO/NO-GO DECISION** |
| December 24 | Tuesday | **CODE FREEZE** |
| January 6 | Monday | **LAUNCH at 8.5+** |

---

# TEAM ASSIGNMENTS

| Developer | Primary Focus | Week 1 | Week 2 |
|-----------|--------------|--------|--------|
| **Silah** | Infrastructure | Redis + SQS setup | SQS completion, **DynamoDB setup** |
| **Robert** | API & Analysis | Claude + RelatedSearches + Autocomplete | Learning Loop backend + Weaviate, **N8N updates** |
| **Eric** | Agents | EvaluationAgent + TravelAdvisorAgent + Autocomplete | Full pipeline, **CustomerProfileService, Data Ingest, Insight Extraction** |
| **Milla** | OCR | PaddleOCR migration | Complete |
| **Kefar** | UI | Basic review interface | Learning Loop UI enhancements |

---

# DOCUMENT HIERARCHY

| Document | Purpose | Status |
|----------|---------|--------|
| **00_MASTER_DOCUMENT** (this file) | Executive summary | v8.0 Dec 15 |
| **01_SYSTEM_PHILOSOPHY** | Design principles | v2.0 Dec 15 |
| **02_DATABASE_SCHEMA** | Data structures | v2.0 Dec 15 |
| **03_MODEL_ALLOCATION** | Claude model usage | v2.0 Dec 15 |
| **04_EVALUATION_AGENT** | 3-step interpretation | v2.0 Dec 15 |
| **04B_RELATED_SEARCHES** | Batch analysis | v2.0 Dec 15 |
| **04C_AUTOCOMPLETE** | Pre-launch variant recognition | v2.0 Dec 15 |
| **05_TRAVEL_ADVISOR_AGENT** | Anticipatory responses | v2.0 Dec 15 |
| **06_HUMAN_REVIEW_SYSTEM** | Enhanced review interface | v2.0 Dec 15 |
| **07_LEARNING_LOOP** | Core learning loop | v2.0 Dec 15 |
| **07A_LEARNING_LOOP_ENHANCEMENTS** | Quality ratings, teaching value | v2.0 Dec 15 |
| **08-10** | Content, Platforms, N8N | v2.0 Dec 15 |
| **11_IMPLEMENTATION_SEQUENCE** | Day-by-day timeline | v8.0 Dec 15 |
| **12-16** | Testing, Caching, Batch, Fallback, Cost | v2.0 Dec 15 |
| **17_DEVELOPER_COORDINATION** | Team assignments | v8.0 Dec 15 |
| **18-25** | Tools, Memory, Anticipatory, Photo, Redis, SQS, OCR, Test Data, Weaviate | v2.0 Dec 15 |
| **26_PRE_LAUNCH_CHECKLIST** | Go/No-Go criteria | v8.0 Dec 15 |
| **27_CUSTOMER_PROFILE_SERVICE** | Unified customer profiles | v2.0 Dec 15 |
| **28_DATA_INGEST_LAYER** | GHL/Typeform webhooks | v2.0 Dec 15 |
| **28A_INSIGHT_EXTRACTION** | Profile enrichment from conversations | v1.0 Dec 15 (NEW) |
| **AMBROSE_START_HERE** | Technical lead guide | v8.0 Dec 15 |
| **CUSTOMER_CONTEXT_INTEGRATION_GUIDE** | System integration | v2.0 Dec 15 |

---

# VERIFICATION SUMMARY

Before Go/No-Go (December 21):

**Infrastructure:** Redis ✓, SQS ✓, Weaviate ✓, **DynamoDB ✓**

**Related Searches:** Analyzer ✓, Enrichment ✓

**Autocomplete:** Harvest ✓, Analysis ✓, Integration ✓

**Agents:** EvaluationAgent 3-step ✓, TravelAdvisorAgent ✓

**Learning Loop Enhancements:** UI ✓, Backend ✓, Retrieval boost ✓

**Customer Context System:** CustomerProfileService ✓, GHL webhook ✓, Insight Extraction ✓

**Testing:** Integration ✓, Load test ✓

---

# POST-LAUNCH ROADMAP

## Q1 2026: Refinement
- Learning loop calibration from live data
- Enable correction detection
- Interpretation weight tuning
- Content gap identification
- Quiz webhook activation (when Typeform quiz ready)

## Q2 2026: Expansion
- Photo Personalization (Document 21)
- Voice message transcription (when volume justifies)
- Booking feedback loop (outcome → interpretation correlation)

## Q3-Q4 2026: Advanced Features
- Google Trends (seasonality)
- A/B testing infrastructure
- Response caching for common queries

---

*Document updated: December 15, 2025*
*Version: 8.0*
*Author: Team OPUS*
*Purpose: Authoritative master reference for Heritage Africa Content Intelligence System*
