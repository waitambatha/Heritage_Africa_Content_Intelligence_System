# Heritage Africa Content Intelligence System
# 04C: AUTOCOMPLETE (GOOGLE SUGGEST) INTEGRATION
## Version 2.0 | December 6, 2025
## **POST AC: PRE-LAUNCH REQUIREMENT | System Quality 8.5**

---

# DOCUMENT CONTROL

| Field | Value |
|-------|-------|
| Version | 2.0 |
| Previous | 1.0 |
| Updated | December 6, 2025 |
| Status | **PRE-LAUNCH REQUIREMENT** |
| Timeline | December 12-14, 2025 |
| Depends On | 04_EVALUATION_AGENT, 04B_RELATED_SEARCHES_INTEGRATION |

**This document specifies Autocomplete integration as a PRE-LAUNCH requirement, enabling cluster-aware human review and achieving 8.5 system quality at launch.**

---

# WHY PRE-LAUNCH?

## The Human Review Loop Benefit

When you review PAA questions WITH Autocomplete clusters, you see the full variant landscape:

**Without Autocomplete (reviewing in isolation):**
```
Question: "Is Ghana safe for Black Americans?"
You review this ONE phrasing.
Your contrastive reasoning addresses this specific question.
```

**With Autocomplete (cluster-aware review):**
```
Question: "Is Ghana safe for Black Americans?"
Cluster: ghana_diaspora_safety (47 variants)
Related phrasings:
- "Ghana travel for African Americans"
- "is Africa safe for Black tourists"
- "Ghana safety diaspora visitors"

Your contrastive reasoning addresses the PATTERN.
Few-shot example anchors all 47 variants, not just one.
```

**Permanent Impact:** Better few-shot examples benefit every future customer interaction.

---

# IMPLEMENTATION TIMELINE

| Date | Time | Task | Owner |
|------|------|------|-------|
| Dec 12 | Afternoon | Set up harvesting script | Robert |
| Dec 12 | 6PM-11PM | **Harvesting runs overnight (~5 hours)** | Automated |
| Dec 13 | Morning | Review harvest quality | Robert |
| Dec 13 | 10AM-1PM | Run analysis batch | Robert |
| Dec 13 | 2PM-4PM | Build intent clusters | Robert |
| Dec 13 | EOD | **HANDOFF TO ERIC** | Robert |
| Dec 14 | All day | Integrate with EvaluationAgent | Eric |
| Dec 15 | All day | Test full 3-step pipeline | Eric |

**Total Robert Time:** ~8-10 hours (mostly automated)
**Total Eric Time:** ~8 hours

---

# VALUE PROPOSITION

When someone types "Ghana travel" into Google, Autocomplete suggests completions:
- "Ghana travel for African Americans"
- "Ghana travel advisory"
- "Ghana travel visa"
- "Ghana travel cost"

These reveal how people actually phrase their searches.

**Impact on EvaluationAgent:**

| Scenario | Clarification Needed |
|----------|---------------------|
| Without Autocomplete | 15-20% of queries |
| With Autocomplete | 5-10% of queries |

Autocomplete maps unusual phrasings to known intent clusters, reducing unnecessary disambiguation.

---

# 36-COUNTRY DESTINATION COVERAGE

Heritage Africa operates across 36 African countries.

**West Africa Heritage:** Ghana, Senegal, Benin, Nigeria, Gambia, Togo, Sierra Leone, Liberia, Guinea, Ivory Coast

**East Africa Safari:** Kenya, Tanzania, Uganda, Rwanda, Ethiopia

**Southern Africa Safari:** South Africa, Botswana, Zimbabwe, Zambia, Namibia, Mozambique, Malawi, Lesotho, Eswatini

**North Africa:** Morocco, Egypt, Tunisia

**Island Nations:** Madagascar, Mauritius, Seychelles, Cape Verde

**Central Africa:** Republic of Congo, Gabon, Cameroon

---

# SEED TERM CONFIGURATION

## Base Patterns (All Countries)

```python
BASE_PATTERNS = [
    "{country} travel", "{country} safari", "{country} tour",
    "visit {country}", "is {country} safe", "{country} vacation"
]
```

## Heritage-Specific Patterns

```python
HERITAGE_PATTERNS = [
    "{country} roots", "{country} ancestry", "{country} heritage",
    "{country} African American", "{country} diaspora", "{country} Year of Return"
]
```

## Safari-Specific Patterns

```python
SAFARI_PATTERNS = [
    "{country} wildlife", "{country} Big Five", "{country} luxury safari",
    "{country} gorilla trekking", "{country} Great Migration", "{country} safari cost"
]
```

**Total Scale:** ~1,200 seed terms Ã— 7 source countries = 8,400 API calls
**Rate:** 0.5 requests/second = ~5 hours overnight
**Expected Output:** 5,000-10,000 unique suggestions

---

# DATABASE SCHEMA

```sql
CREATE TABLE heritage_africa.autocomplete_suggestions (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    seed_term VARCHAR(255) NOT NULL,
    suggestion_text VARCHAR(500) NOT NULL,
    suggestion_position INTEGER,
    market_segment VARCHAR(50),  -- 'diaspora_heritage', 'luxury_safari', 'both', 'other'
    destination_country VARCHAR(100),
    destination_region VARCHAR(100),
    interpretation_signals JSONB,
    journey_stage VARCHAR(50),
    intent_cluster_id UUID,
    canonical_phrase VARCHAR(500),
    source_country VARCHAR(10),
    harvested_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    analyzed_at TIMESTAMP WITH TIME ZONE,
    suggestion_hash VARCHAR(64) NOT NULL,
    CONSTRAINT unique_suggestion UNIQUE(suggestion_hash, seed_term)
);

CREATE TABLE heritage_africa.intent_clusters (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cluster_name VARCHAR(255) NOT NULL,
    canonical_phrase VARCHAR(500) NOT NULL,
    market_segment VARCHAR(50) NOT NULL,
    primary_interpretation VARCHAR(100),
    secondary_interpretations JSONB,
    typical_journey_stage VARCHAR(50),
    variant_count INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    CONSTRAINT unique_cluster UNIQUE(canonical_phrase, market_segment)
);

-- Indexes
CREATE INDEX idx_ac_suggestion_hash ON heritage_africa.autocomplete_suggestions(suggestion_hash);
CREATE INDEX idx_ac_market_segment ON heritage_africa.autocomplete_suggestions(market_segment);
CREATE INDEX idx_ac_cluster ON heritage_africa.autocomplete_suggestions(intent_cluster_id);
CREATE INDEX idx_clusters_market ON heritage_africa.intent_clusters(market_segment);
```

---

# IMPLEMENTATION COMPONENTS

## GoogleSuggestHarvester

```python
# services/autocomplete/harvester.py

import asyncio
import aiohttp
import hashlib
from typing import List, Dict

class GoogleSuggestHarvester:
    """Harvest autocomplete suggestions from Google Suggest (free API)."""
    
    SUGGEST_URL = "http://suggestqueries.google.com/complete/search"
    RATE_LIMIT_DELAY = 2.0  # 0.5 requests/second
    
    def __init__(self, db_pool):
        self.db = db_pool
    
    async def harvest_seed_term(self, seed_term: str, source_country: str = "US") -> List[Dict]:
        params = {
            "client": "firefox",
            "q": seed_term,
            "hl": "en",
            "gl": source_country
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.get(self.SUGGEST_URL, params=params) as resp:
                data = await resp.json()
        
        suggestions = data[1] if len(data) > 1 else []
        
        results = []
        for position, suggestion in enumerate(suggestions, 1):
            suggestion_hash = hashlib.sha256(suggestion.lower().strip().encode()).hexdigest()
            results.append({
                "seed_term": seed_term,
                "suggestion_text": suggestion,
                "suggestion_position": position,
                "source_country": source_country,
                "suggestion_hash": suggestion_hash
            })
        
        await asyncio.sleep(self.RATE_LIMIT_DELAY)
        return results
```

## AutocompleteAnalyzer

```python
# services/autocomplete/analyzer.py

class AutocompleteAnalyzer:
    """Analyze suggestions using Claude Opus MEDIUM effort."""
    
    async def analyze_batch(self, suggestions: List[Dict], batch_size: int = 100) -> List[Dict]:
        system_prompt = """Analyze Google autocomplete suggestions for Heritage Africa.

TWO MARKETS:
1. DIASPORA HERITAGE: African Americans, Caribbean diaspora seeking ancestral connection
   Destinations: Ghana, Senegal, Benin, Nigeria
   Themes: belonging, roots, identity, homecoming

2. LUXURY SAFARI: Adventure travelers seeking wildlife experiences
   Destinations: Kenya, Tanzania, South Africa, Botswana, Rwanda
   Themes: adventure, wonder, bucket list, natural world

For each suggestion, determine:
- market_segment: "diaspora_heritage", "luxury_safari", "both", "other"
- interpretation_signals: Key intents (e.g., {"safety_concern": 0.8, "diaspora_anxiety": 0.6})
- journey_stage: "awareness", "consideration", "decision", "logistics"
- canonical_concept: The underlying need

Output JSON array."""

        # Call Claude with batch of suggestions
        # [Implementation details]
```

## AutocompleteMatcher

```python
# services/autocomplete/matcher.py

from dataclasses import dataclass
from typing import Dict, Optional

@dataclass
class AutocompleteMatch:
    matched: bool
    cluster_id: Optional[str]
    cluster_name: Optional[str]
    confidence_boost: float
    interpretation_signals: Dict[str, float]
    market_segment: Optional[str]

class AutocompleteMatcher:
    """Match queries against known Autocomplete patterns."""
    
    async def match(self, query_text: str) -> AutocompleteMatch:
        normalized = query_text.lower().strip()
        
        async with self.db.acquire() as conn:
            result = await conn.fetchrow("""
                SELECT 
                    ac.intent_cluster_id,
                    ic.cluster_name,
                    ic.market_segment,
                    ic.primary_interpretation,
                    ic.secondary_interpretations,
                    ac.interpretation_signals
                FROM heritage_africa.autocomplete_suggestions ac
                JOIN heritage_africa.intent_clusters ic 
                    ON ac.intent_cluster_id = ic.id
                WHERE LOWER(ac.suggestion_text) = $1
                   OR $1 LIKE '%' || LOWER(ac.suggestion_text) || '%'
                ORDER BY LENGTH(ac.suggestion_text) DESC
                LIMIT 1
            """, normalized)
        
        if not result:
            return AutocompleteMatch(matched=False, cluster_id=None, 
                cluster_name=None, confidence_boost=0.0, 
                interpretation_signals={}, market_segment=None)
        
        # Build signals with boost
        signals = result["interpretation_signals"] or {}
        if result["primary_interpretation"]:
            signals[result["primary_interpretation"]] = 0.15
        
        return AutocompleteMatch(
            matched=True,
            cluster_id=str(result["intent_cluster_id"]),
            cluster_name=result["cluster_name"],
            confidence_boost=0.15,
            interpretation_signals=signals,
            market_segment=result["market_segment"]
        )
```

---

# EVALUATIONAGENT INTEGRATION

Autocomplete is **Step 3** of the 3-step interpretation pipeline:

```python
# In EvaluationAgent.analyze()

# Step 1: Weaviate retrieval (enriched few-shots)
# Step 2: Claude analysis (interpretation weights)

# Step 3: Autocomplete boost
autocomplete_match = await self.autocomplete_matcher.match(question_text)
if autocomplete_match.matched:
    for code, boost in autocomplete_match.interpretation_signals.items():
        if code in interpretation_weights:
            interpretation_weights[code] = min(1.0, interpretation_weights[code] + boost)
    
    # Re-normalize
    total = sum(interpretation_weights.values())
    interpretation_weights = {k: v/total for k, v in interpretation_weights.items()}
```

---

# COST PROJECTIONS

| Component | Cost |
|-----------|------|
| Harvesting | $0 (Google Suggest is free) |
| Analysis (~10,000 suggestions) | $50-100 |
| Clustering | $15-25 |
| **Total One-Time** | **$65-125** |
| Monthly maintenance | $10-20 |

---

# VERIFICATION

## Data Verification

```sql
-- Check harvest completeness
SELECT market_segment, COUNT(*) 
FROM heritage_africa.autocomplete_suggestions 
GROUP BY market_segment;

-- Expected:
-- diaspora_heritage: 1,500-3,000
-- luxury_safari: 2,000-4,000
-- both: 500-1,000
-- other: 500-1,500

-- Check cluster quality
SELECT cluster_name, variant_count 
FROM heritage_africa.intent_clusters 
ORDER BY variant_count DESC 
LIMIT 10;

-- Expected: Clusters with 10-100+ variants
```

## Integration Verification

```
Test 1: "Ghana travel for African Americans"
- Should match heritage cluster
- Boost applied to diaspora interpretations

Test 2: "Kenya safari cost"
- Should match safari cluster
- Boost applied to budget interpretations

Test 3: "Can I bring my service dog to Rwanda?"
- Should NOT match (novel query)
- No boost applied
```

---

# HANDOFF CHECKLIST

## Robert â†’ Eric (December 13 EOD)

**Robert Delivers:**
- [ ] ~5,000-10,000 suggestions in `autocomplete_suggestions` table
- [ ] Market segments assigned
- [ ] Intent clusters built in `intent_clusters` table
- [ ] Sample cluster verification (10+ variants per major cluster)
- [ ] Documentation of data distribution

**Eric Verifies:**
- [ ] AutocompleteMatcher returns matches for test queries
- [ ] Heritage patterns present
- [ ] Safari patterns present
- [ ] No errors on edge cases

---

# ESCALATION TRIGGERS

| Trigger | When | Action |
|---------|------|--------|
| Harvesting not started | Dec 12 6PM | Escalate to Ambrose |
| Harvesting failed | Dec 13 morning | Robert troubleshoots, re-run |
| Analysis not complete | Dec 13 EOD | Escalate to Ambrose |
| Integration not working | Dec 14 EOD | Decision point: launch at 8.0 or delay |
