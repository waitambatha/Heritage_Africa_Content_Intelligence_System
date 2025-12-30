# Heritage Africa Content Intelligence System
# 07A: LEARNING LOOP ENHANCEMENTS
## Version 1.1 | December 7, 2025
## **POST AC: Pre-Launch Requirement**

---

# DOCUMENT CONTROL

| Field | Value |
|-------|-------|
| Version | 1.1 |
| Created | December 7, 2025 |
| Status | **PRE-LAUNCH REQUIREMENT** |
| Depends On | 07_LEARNING_LOOP, 06_HUMAN_REVIEW_SYSTEM |
| Assigned To | Kefar (UI), Robert (Backend) |
| **Deadline** | **December 17, 2025** |

---

# DOCUMENT PURPOSE

This document specifies enhancements to the Learning Loop that maximize the value of human review. These enhancements ensure that:

1. **Response quality** is tracked separately from interpretation accuracy
2. **High-value reviews** are prioritized in retrieval
3. **Engagement signals** provide feedback before conversion outcomes
4. **Misinterpretation patterns** are captured for system improvement
5. **Post-launch correction detection** is ready to activate

These enhancements are **critical for the 100 PAA human review** that calibrates the system before launch.

---

# WHY THIS MATTERS FOR HUMAN REVIEW

## Without Enhancements

You review 100 PAAs: mark interpretation correct/incorrect, write contrastive reasoning. All reviews have equal weight with no response quality feedback and no way to flag recurring patterns.

**Result:** 100 reviews of equal quality, no prioritization, response issues invisible.

## With Enhancements

You review 100 PAAs: mark interpretation correct/incorrect, **rate response quality (1-5)**, write contrastive reasoning, **rate teaching value of this example (1-5)**, **flag misinterpretation pattern type (optional)**, submit.

**Result:** 20 anchor examples retrieved first (teaching_value >= 4), response issues visible and trackable, pattern analysis shows where system struggles most, post-launch ready to detect customer corrections.

---

# ENHANCEMENT 1: RESPONSE QUALITY RATING

## Purpose

Separate interpretation accuracy from response quality. The interpretation might be correct, but the response might be too long or too short, wrong tone for the market, missing key information, or confusingly structured.

## Schema Addition

```sql
ALTER TABLE heritage_africa.human_reviews
ADD COLUMN response_quality_rating INTEGER CHECK (response_quality_rating BETWEEN 1 AND 5),
ADD COLUMN response_quality_notes TEXT;

COMMENT ON COLUMN heritage_africa.human_reviews.response_quality_rating IS 
'1=Poor response, 5=Excellent response. Separate from interpretation accuracy.';
```

## Rating Scale

| Rating | Meaning | Action |
|--------|---------|--------|
| 1 | Poor -- confusing, wrong tone, missing critical info | Flag for TravelAdvisorAgent prompt review |
| 2 | Below average -- some issues but understandable | Note specific issues |
| 3 | Acceptable -- adequate but not impressive | No action needed |
| 4 | Good -- clear, helpful, appropriate tone | Use as positive example |
| 5 | Excellent -- could be sent to customer as-is | Use as gold standard |

## UI Addition (Kefar)

After displaying the TravelAdvisorAgent response, add:

```
Response Quality: ( ) 1  ( ) 2  ( ) 3  ( ) 4  ( ) 5

Notes (optional): [________________]
```

## Integration Point

When `response_quality_rating <= 2`, automatically flag for TravelAdvisorAgent review:

```python
if review.response_quality_rating <= 2:
    await flag_for_agent_review(
        review_id=review.id,
        agent="travel_advisor",
        reason="low_response_quality",
        notes=review.response_quality_notes
    )
```

---

# ENHANCEMENT 2: TEACHING VALUE RATING

## Purpose

Not all reviews are equally instructive. A review of an obvious question ("What's the weather in Kenya?") teaches less than a review of a nuanced question ("Will I feel accepted in Ghana as someone who was adopted?").

High teaching-value reviews should be retrieved preferentially for few-shot examples.

## Schema Addition

```sql
ALTER TABLE heritage_africa.human_reviews
ADD COLUMN teaching_value INTEGER CHECK (teaching_value BETWEEN 1 AND 5) DEFAULT 3;

COMMENT ON COLUMN heritage_africa.human_reviews.teaching_value IS 
'1=Obvious case, low instructional value. 5=Highly instructive, nuanced example.';

-- Index for retrieval boost
CREATE INDEX idx_reviews_teaching_value ON heritage_africa.human_reviews(teaching_value DESC);
```

## Rating Scale

| Rating | Meaning | Retrieval Priority |
|--------|---------|-------------------|
| 1 | Obvious case, adds little | Lowest |
| 2 | Routine case, some value | Low |
| 3 | Standard case (default) | Normal |
| 4 | Instructive, shows important pattern | High |
| 5 | Exceptional, anchor example | Highest |

## UI Addition (Kefar)

After contrastive reasoning input:

```
Teaching Value: How instructive is this example for the system?
( ) 1 (Obvious)  ( ) 2  ( ) 3 (Standard)  ( ) 4  ( ) 5 (Exceptional)

Tip: Rate 4-5 for examples that show nuanced reasoning, emotional complexity,
or unusual phrasings that the system should learn from.
```

## Weaviate Retrieval Boost (Robert)

Modify retrieval to boost by teaching_value:

```python
# In services/weaviate_client.py

async def retrieve_similar_with_boost(
    self,
    text: str,
    limit: int = 5,
    min_similarity: float = 0.75,
    market_segment: Optional[str] = None
) -> List[Dict]:
    """
    Retrieve similar examples with teaching_value boost.
    
    High teaching_value examples are prioritized even if 
    slightly less similar, because they're more instructive.
    """
    
    # Get more candidates than needed
    candidates = await self.retrieve_similar(
        text=text,
        limit=limit * 3,  # Over-fetch
        min_similarity=min_similarity,
        market_segment=market_segment
    )
    
    # Score with teaching_value boost
    for candidate in candidates:
        similarity = candidate.get("_additional", {}).get("distance", 0.5)
        teaching_value = candidate.get("teaching_value", 3)
        
        # Boost formula: similarity + (teaching_value - 3) * 0.05
        # teaching_value 5 adds +0.10, teaching_value 1 subtracts -0.10
        candidate["boosted_score"] = (1 - similarity) + (teaching_value - 3) * 0.05
    
    # Sort by boosted score and return top N
    candidates.sort(key=lambda x: x["boosted_score"], reverse=True)
    return candidates[:limit]
```

---

# ENHANCEMENT 3: MISINTERPRETATION PATTERN FLAGGING

## Purpose

During review, you may notice recurring patterns of misinterpretation such as "System keeps confusing safety concerns with belonging anxiety," "System misses family dynamic signals," or "System over-indexes on price when emotion is primary."

Capturing these patterns helps identify systematic improvements.

## Schema Addition

```sql
CREATE TABLE heritage_africa.misinterpretation_patterns (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    pattern_name VARCHAR(255) NOT NULL,
    description TEXT,
    market_segment VARCHAR(20),  -- 'heritage', 'safari', 'both'
    example_count INTEGER DEFAULT 0,
    first_flagged_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    last_flagged_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    status VARCHAR(50) DEFAULT 'active',  -- 'active', 'addressed', 'monitoring'
    resolution_notes TEXT
);

ALTER TABLE heritage_africa.human_reviews
ADD COLUMN misinterpretation_pattern_id UUID REFERENCES heritage_africa.misinterpretation_patterns(id);
```

## Pre-Populated Patterns

```sql
INSERT INTO heritage_africa.misinterpretation_patterns (pattern_name, description, market_segment) VALUES
('safety_vs_belonging', 'System confuses safety concerns with belonging/acceptance anxiety', 'heritage'),
('price_vs_value', 'System focuses on price when customer is really asking about value/worth', 'both'),
('logistics_vs_emotion', 'System gives logistics when customer needs emotional reassurance', 'both'),
('individual_vs_family', 'System misses family dynamic signals in individual-framed questions', 'both'),
('heritage_vs_safari', 'System routes to wrong market segment', 'both'),
('too_literal', 'System interprets question too literally, misses subtext', 'both'),
('over_disambiguation', 'System asks for clarification when intent is clear', 'both'),
('budget_vs_value_safari', 'System treats value questions as budget constraints', 'safari'),
('other', 'Other pattern - describe in notes', 'both');
```

## UI Addition (Kefar)

When marking an interpretation as INCORRECT:

```
Was this a recurring pattern you've noticed?

[Dropdown: Select pattern or "Not a pattern"]
- Safety vs Belonging confusion
- Price vs Value confusion  
- Logistics vs Emotion
- Individual vs Family dynamics
- Heritage vs Safari routing
- Too literal interpretation
- Over-disambiguation
- Other (describe below)
- Not a pattern / First time seeing this

Pattern notes (optional): [________________]
```

## Analysis Query

```sql
-- See which patterns are most common by market
SELECT 
    mp.pattern_name,
    mp.description,
    mp.market_segment,
    COUNT(hr.id) as occurrence_count,
    mp.status
FROM heritage_africa.misinterpretation_patterns mp
LEFT JOIN heritage_africa.human_reviews hr ON hr.misinterpretation_pattern_id = mp.id
GROUP BY mp.id
ORDER BY occurrence_count DESC;
```

---

# ENHANCEMENT 4: INTERMEDIATE ENGAGEMENT SIGNALS

## Purpose

Booking conversions can take weeks or months. Intermediate signals provide faster feedback: Did customer engage further? (positive signal), Did customer ask for pricing? (intent signal), Did conversation go deep? (quality signal), Did customer disengage? (problem signal).

## Schema Addition

```sql
ALTER TABLE heritage_africa.conversations
ADD COLUMN engagement_signals JSONB DEFAULT '{}';

-- Example structure:
-- {
--   "message_count": 5,
--   "customer_messages": 3,
--   "asked_pricing": true,
--   "asked_availability": false,
--   "provided_contact": true,
--   "session_duration_seconds": 340,
--   "last_customer_message_at": "2025-01-10T14:30:00Z",
--   "apparent_satisfaction": "positive"  -- "positive", "neutral", "negative", "unclear"
-- }
```

## Signal Tracking (Robert)

```python
# services/engagement_tracker.py

from typing import Dict, Any, Optional
import re
from datetime import datetime

class EngagementTracker:
    """Track intermediate engagement signals for conversations."""
    
    PRICING_KEYWORDS = ["cost", "price", "how much", "budget", "expensive", "afford"]
    AVAILABILITY_KEYWORDS = ["available", "book", "reserve", "dates", "when can"]
    CONTACT_PATTERNS = [r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', r'\b\d{10,}\b']
    
    async def update_signals(
        self,
        conversation_id: str,
        message: str,
        is_customer_message: bool
    ) -> Dict[str, Any]:
        """Update engagement signals based on new message."""
        
        # Get current signals
        current = await self._get_current_signals(conversation_id)
        
        # Update counts
        current["message_count"] = current.get("message_count", 0) + 1
        if is_customer_message:
            current["customer_messages"] = current.get("customer_messages", 0) + 1
            current["last_customer_message_at"] = datetime.utcnow().isoformat()
        
        # Check for pricing interest
        if any(kw in message.lower() for kw in self.PRICING_KEYWORDS):
            current["asked_pricing"] = True
        
        # Check for availability interest
        if any(kw in message.lower() for kw in self.AVAILABILITY_KEYWORDS):
            current["asked_availability"] = True
        
        # Check for contact info provided
        for pattern in self.CONTACT_PATTERNS:
            if re.search(pattern, message):
                current["provided_contact"] = True
                break
        
        # Save updated signals
        await self._save_signals(conversation_id, current)
        
        return current
    
    async def finalize_conversation(
        self,
        conversation_id: str,
        final_message: str
    ) -> Dict[str, Any]:
        """Finalize signals when conversation ends."""
        
        current = await self._get_current_signals(conversation_id)
        
        # Assess apparent satisfaction
        current["apparent_satisfaction"] = self._assess_satisfaction(final_message)
        
        await self._save_signals(conversation_id, current)
        
        return current
    
    def _assess_satisfaction(
        self,
        final_message: str
    ) -> str:
        """Assess apparent satisfaction from conversation end."""
        
        positive_signals = ["thank", "great", "helpful", "perfect", "excited", "can't wait"]
        negative_signals = ["not what", "confused", "frustrated", "don't understand", "wrong"]
        
        message_lower = final_message.lower()
        
        if any(sig in message_lower for sig in positive_signals):
            return "positive"
        elif any(sig in message_lower for sig in negative_signals):
            return "negative"
        else:
            return "neutral"
    
    async def _get_current_signals(self, conversation_id: str) -> Dict[str, Any]:
        """Get current engagement signals for conversation."""
        
        result = await self.db.fetchval("""
            SELECT engagement_signals 
            FROM heritage_africa.conversations 
            WHERE id = $1
        """, conversation_id)
        
        return result or {}
    
    async def _save_signals(self, conversation_id: str, signals: Dict[str, Any]):
        """Save engagement signals."""
        
        await self.db.execute("""
            UPDATE heritage_africa.conversations
            SET engagement_signals = $2
            WHERE id = $1
        """, conversation_id, signals)
```

## Dashboard Query

```sql
-- Engagement funnel for conversations this week
SELECT 
    COUNT(*) as total_conversations,
    SUM(CASE WHEN (engagement_signals->>'customer_messages')::int >= 2 THEN 1 ELSE 0 END) as engaged,
    SUM(CASE WHEN engagement_signals->>'asked_pricing' = 'true' THEN 1 ELSE 0 END) as pricing_interest,
    SUM(CASE WHEN engagement_signals->>'provided_contact' = 'true' THEN 1 ELSE 0 END) as contact_provided,
    SUM(CASE WHEN engagement_signals->>'apparent_satisfaction' = 'positive' THEN 1 ELSE 0 END) as positive_outcome
FROM heritage_africa.conversations
WHERE created_at > NOW() - INTERVAL '7 days';
```

---

# ENHANCEMENT 5: CUSTOMER CORRECTION DETECTION (Post-Launch Ready)

## Purpose

After launch, detect when customers indicate the system misunderstood them. Flag those conversations for priority review.

## Detection Patterns

```python
# services/correction_detector.py

from typing import List

CORRECTION_PHRASES = [
    "not what i meant",
    "not what i asked",
    "that's not what",
    "you misunderstood",
    "i meant",
    "no, i was asking",
    "that's not right",
    "let me clarify",
    "i didn't ask about",
    "wrong question"
]

class CorrectionDetector:
    """Detect customer corrections in live conversations."""
    
    def __init__(self, db, enabled: bool = False):
        self.db = db
        self.enabled = enabled  # Start disabled, enable post-launch
    
    def check_message(self, message: str) -> bool:
        """Check if message contains correction signal."""
        if not self.enabled:
            return False
        
        message_lower = message.lower()
        return any(phrase in message_lower for phrase in CORRECTION_PHRASES)
    
    async def flag_for_review(self, conversation_id: str, message: str):
        """Flag conversation for priority review."""
        await self.db.execute("""
            INSERT INTO heritage_africa.priority_reviews 
            (conversation_id, reason, flagged_message, created_at)
            VALUES ($1, 'customer_correction', $2, NOW())
        """, conversation_id, message)
```

## Schema for Priority Reviews

```sql
CREATE TABLE heritage_africa.priority_reviews (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    conversation_id UUID NOT NULL REFERENCES heritage_africa.conversations(id),
    reason VARCHAR(100) NOT NULL,  -- 'customer_correction', 'low_confidence', 'escalation'
    flagged_message TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    reviewed_at TIMESTAMP WITH TIME ZONE,
    reviewed_by VARCHAR(255),
    review_notes TEXT
);

CREATE INDEX idx_priority_reviews_pending 
ON heritage_africa.priority_reviews(created_at) 
WHERE reviewed_at IS NULL;
```

## Feature Flag

```python
# config/settings.py

class FeatureFlags:
    enable_correction_detection: bool = False  # Enable after launch stabilizes
```

---

# IMPLEMENTATION ASSIGNMENTS

## Deadline: December 17, 2025

All enhancements must be implemented and tested by December 17 to support the 100 PAA human review before code freeze.

## Kefar (UI) -- 6-8 hours

| Task | Hours | Deliverable |
|------|-------|-------------|
| Response quality rating UI | 1.5-2 | Rating widget + notes field |
| Teaching value rating UI | 1.5-2 | Rating widget + tooltip |
| Misinterpretation pattern dropdown | 2-2.5 | Dropdown + notes field |
| Integration with submit flow | 1-1.5 | All fields saved correctly |

## Robert (Backend) -- 8 hours

| Task | Hours | Deliverable |
|------|-------|-------------|
| Schema additions | 1 | All tables and fields created |
| Weaviate retrieval boost | 2 | teaching_value boost working |
| Engagement signal tracking | 3 | Signals updated on each message |
| Correction detection (disabled) | 1 | Ready to enable post-launch |
| Priority review queue | 1 | Table and basic queries |

---

# UPDATED HUMAN REVIEW INTERFACE

## Complete Review Flow

```
+-----------------------------------------------------------------+
|  QUESTION                                                       |
|  "Is Ghana safe for a Black American woman traveling alone?"    |
+-----------------------------------------------------------------+
|  CLUSTER CONTEXT (from Autocomplete)                            |
|  Cluster: ghana_diaspora_safety (47 variants)                   |
|  Related: "Ghana travel African American", "Africa safe Black"  |
+-----------------------------------------------------------------+
|  JOURNEY CONTEXT (from Related Searches)                        |
|  Stage: Consideration                                           |
|  Next questions: Visa requirements, Best time to visit          |
+-----------------------------------------------------------------+
|  INTERPRETATIONS                                                |
|                                                                 |
|  ( ) diaspora_anxiety (0.45) -- Seeking belonging reassurance   |
|  ( ) safety_concern (0.35) -- Genuine safety question           |
|  ( ) solo_female_travel (0.20) -- Gender-specific safety        |
|                                                                 |
|  Select correct interpretation: [Dropdown]                      |
+-----------------------------------------------------------------+
|  RESPONSE PREVIEW                                               |
|  [TravelAdvisorAgent response displayed here]                   |
|                                                                 |
|  Response Quality: ( ) 1  ( ) 2  ( ) 3  ( ) 4  ( ) 5            |
|  Response Notes: [________________________________]              |
+-----------------------------------------------------------------+
|  CONTRASTIVE REASONING                                          |
|  Why is [selected] correct and not [others]?                    |
|  [                                                              |
|   The phrase "Black American woman" combined with "alone"       |
|   signals intersecting concerns about race AND gender...        |
|  ]                                                              |
+-----------------------------------------------------------------+
|  REVIEW METADATA                                                |
|                                                                 |
|  Teaching Value: ( ) 1  ( ) 2  ( ) 3  ( ) 4  ( ) 5              |
|  (How instructive is this example?)                             |
|                                                                 |
|  Misinterpretation Pattern: [Dropdown - if marking incorrect]   |
|  Pattern Notes: [________________________________]              |
+-----------------------------------------------------------------+
|  [Submit & Next]                                                |
+-----------------------------------------------------------------+
```

---

# VERIFICATION CHECKLIST

## Before Human Review Begins (by December 17)

- [ ] Response quality rating field exists and saves
- [ ] Teaching value rating field exists and saves (default 3)
- [ ] Misinterpretation pattern dropdown populated (8 patterns)
- [ ] Weaviate retrieval boost by teaching_value working
- [ ] Engagement signal tracking active
- [ ] Priority review table exists
- [ ] Correction detection ready (disabled by feature flag)

## After 100 PAA Review Complete

- [ ] Teaching value distribution reviewed (expect 15-25 rated 4-5)
- [ ] Response quality issues logged (expect 10-20 rated 1-2)
- [ ] Misinterpretation patterns analyzed
- [ ] High teaching-value examples verify retrieval priority

---

# POST-LAUNCH ACTIVATION

After launch stabilizes (approximately January 15, 2026):

1. Enable correction detection: `enable_correction_detection = True`
2. Monitor priority review queue daily
3. Review flagged conversations within 24 hours
4. Track pattern trends weekly

---

# NEXT DOCUMENT

Return to **06_HUMAN_REVIEW_SYSTEM.md** for the complete review interface specification.

Proceed to **08_CONTENT_PRODUCTION.md** for the WriterAgent and content generation system.
