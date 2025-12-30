# Heritage Africa Content Intelligence System
# 06: HUMAN REVIEW SYSTEM
## Version 6.1 | December 7, 2025
## **POST AC CORRECT: Enhanced Review Interface with Learning Loop Improvements**

---

# DOCUMENT CONTROL

| Field | Value |
|-------|-------|
| Version | 6.1 |
| Updated | December 7, 2025 |
| Status | **PRE-LAUNCH REQUIREMENT** |
| Depends On | 04_EVALUATION_AGENT, 05_TRAVEL_ADVISOR_AGENT, 07A_LEARNING_LOOP_ENHANCEMENTS |
| Assigned To | Kefar (Primary - UI), Robert (Backend Support) |

---

# DECEMBER 7 CRITICAL UPDATE

The Human Review System now includes **Learning Loop Enhancements**:

1. **Response Quality Rating** -- Rate the TravelAdvisorAgent response separately from interpretation
2. **Teaching Value Rating** -- Rate how instructive this example is for future learning
3. **Misinterpretation Pattern Flagging** -- Tag recurring error patterns
4. **Cluster Context Display** -- Show Autocomplete cluster information (when available)
5. **Journey Context Display** -- Show Related Searches journey stage

These enhancements ensure Michael's 100 PAA review produces maximum value for system calibration.

---

# DOCUMENT PURPOSE

This document specifies the complete human review interface that enables:

- Selection of correct interpretations
- Capture of contrastive reasoning
- Rating of response quality
- Rating of teaching value
- Pattern identification for systematic improvement
- Few-shot example creation for learning loop

---

# REVIEW QUEUE SOURCES

Questions enter the review queue from:

| Source | Trigger | Priority |
|--------|---------|----------|
| Low confidence | `primary_confidence < 0.80` | High |
| Low gap | `confidence_gap < 0.30` | Medium |
| Manual flag | Reviewer or system flag | High |
| Random sample | 5% of auto-processed | Low |
| Customer correction | Correction phrase detected (post-launch, feature flagged OFF) | Highest |

**Note:** Customer correction detection is documented in 07A_LEARNING_LOOP_ENHANCEMENTS. Feature is disabled at launch and will be enabled approximately January 15, 2026.

---

# REVIEWER ASSIGNMENT WORKFLOW

## Queue Assignment Logic

```python
# services/reviewer_assignment.py

from typing import List, Dict, Optional
from dataclasses import dataclass
from enum import Enum

class ReviewerRole(Enum):
    OWNER = "owner"           # Michael - all review types
    SPECIALIST = "specialist"  # Domain experts (future)
    SUPPORT = "support"        # General support staff (future)

@dataclass
class Reviewer:
    id: str
    name: str
    role: ReviewerRole
    market_expertise: List[str]  # ["heritage", "safari", "both"]
    max_daily_reviews: int
    current_daily_count: int = 0

class ReviewerAssignmentService:
    """Assign reviews to appropriate reviewers."""
    
    # Phase 1: All reviews go to Michael
    # Phase 2: Specialist routing based on market segment
    
    ASSIGNMENT_RULES = {
        "phase_1": {
            "description": "Pre-launch and early operation - owner reviews all",
            "default_reviewer": "michael",
            "active": True
        },
        "phase_2": {
            "description": "Post-launch scaling - specialist routing",
            "active": False,
            "routing": {
                "heritage": ["michael", "heritage_specialist"],
                "safari": ["michael", "safari_specialist"],
                "escalation": ["michael"]
            }
        }
    }
    
    async def assign_review(
        self,
        question_id: str,
        market_segment: str,
        priority: str
    ) -> str:
        """
        Assign a review to the appropriate reviewer.
        
        Phase 1: All to Michael
        Phase 2: Route by market segment and availability
        """
        
        if self.ASSIGNMENT_RULES["phase_1"]["active"]:
            return self.ASSIGNMENT_RULES["phase_1"]["default_reviewer"]
        
        # Phase 2 logic (future)
        eligible_reviewers = self.ASSIGNMENT_RULES["phase_2"]["routing"].get(
            market_segment, ["michael"]
        )
        
        # Find available reviewer with capacity
        for reviewer_id in eligible_reviewers:
            reviewer = await self._get_reviewer(reviewer_id)
            if reviewer.current_daily_count < reviewer.max_daily_reviews:
                return reviewer_id
        
        # Fallback to owner
        return "michael"
    
    async def get_my_queue(self, reviewer_id: str) -> List[Dict]:
        """Get pending reviews assigned to a specific reviewer."""
        
        return await self.db.fetch("""
            SELECT 
                pq.id,
                pq.question_text,
                pq.market_segment,
                rq.priority,
                rq.assigned_at
            FROM heritage_africa.review_queue rq
            JOIN heritage_africa.paa_questions pq ON pq.id = rq.paa_question_id
            WHERE rq.assigned_to = $1
              AND rq.status = 'pending'
            ORDER BY 
                CASE rq.priority 
                    WHEN 'highest' THEN 1
                    WHEN 'high' THEN 2
                    WHEN 'medium' THEN 3
                    WHEN 'low' THEN 4
                END,
                rq.assigned_at ASC
        """, reviewer_id)
```

## Review Queue Schema Addition

```sql
CREATE TABLE heritage_africa.review_queue (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    paa_question_id UUID NOT NULL REFERENCES heritage_africa.paa_questions(id),
    assigned_to VARCHAR(100) NOT NULL DEFAULT 'michael',
    priority VARCHAR(20) NOT NULL DEFAULT 'medium',
    status VARCHAR(20) NOT NULL DEFAULT 'pending',  -- pending, in_progress, completed, skipped
    source VARCHAR(50) NOT NULL,  -- low_confidence, low_gap, manual_flag, random_sample, customer_correction
    assigned_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    
    CONSTRAINT valid_priority CHECK (priority IN ('highest', 'high', 'medium', 'low')),
    CONSTRAINT valid_status CHECK (status IN ('pending', 'in_progress', 'completed', 'skipped'))
);

CREATE INDEX idx_review_queue_assigned ON heritage_africa.review_queue(assigned_to, status);
CREATE INDEX idx_review_queue_priority ON heritage_africa.review_queue(priority, assigned_at);
```

---

# RESPONSE QUALITY RATING SCALE

## Scale Definitions

| Rating | Label | Definition | Action Triggered |
|--------|-------|------------|------------------|
| 1 | Poor | Response is confusing, wrong tone, missing critical information, or could harm customer relationship | Flag for TravelAdvisorAgent prompt review |
| 2 | Below Average | Response has noticeable issues but is understandable; customer might be frustrated | Note specific issues for pattern analysis |
| 3 | Acceptable | Response is adequate and professional; meets minimum bar | No action needed |
| 4 | Good | Response is clear, helpful, and uses appropriate tone for market segment | Use as positive example |
| 5 | Excellent | Response could be sent to customer as-is; demonstrates ideal brand voice | Use as gold standard anchor |

## Rating Guidelines

**Heritage (Motherland Discovery) responses should demonstrate:**
- Emotional warmth and acknowledgment of journey significance
- Understanding of diaspora-specific concerns
- Welcoming, family-reunion tone

**Safari (Majestic Africa) responses should demonstrate:**
- Professional, adventure-focused enthusiasm
- Practical expertise and confidence
- Aspirational but accessible tone

---

# ENHANCED REVIEW INTERFACE

## Complete Screen Layout

```
+-----------------------------------------------------------------------+
|  REVIEW #47 of 100                                    [Skip] [Save Draft]|
+-----------------------------------------------------------------------+
|                                                                         |
|  QUESTION                                                               |
|  +-------------------------------------------------------------------+  |
|  | "Is Ghana safe for a Black American woman traveling alone?"       |  |
|  +-------------------------------------------------------------------+  |
|                                                                         |
+-----------------------------------------------------------------------+
|  CONTEXT PANEL                                                          |
|  +--------------------------+  +----------------------------------+     |
|  | AUTOCOMPLETE CLUSTER     |  | JOURNEY CONTEXT                  |     |
|  | ghana_diaspora_safety    |  | Stage: Consideration             |     |
|  | 47 variants              |  | Likely next:                     |     |
|  |                          |  | - Ghana visa requirements        |     |
|  | Related phrasings:       |  | - Best time to visit Ghana       |     |
|  | - Ghana travel African   |  | - Ghana travel cost              |     |
|  |   American               |  |                                  |     |
|  | - Africa safe Black      |  | Market: Motherland Discovery     |     |
|  |   tourists               |  |                                  |     |
|  +--------------------------+  +----------------------------------+     |
|                                                                         |
+-----------------------------------------------------------------------+
|  SYSTEM INTERPRETATIONS                                                 |
|                                                                         |
|  ( ) diaspora_anxiety (0.45)                                            |
|      Seeking reassurance about belonging and acceptance as a person     |
|      of African descent returning to ancestral homeland                 |
|                                                                         |
|  ( ) safety_concern (0.35)                                              |
|      Genuine question about physical safety, crime, health risks        |
|                                                                         |
|  ( ) solo_female_travel (0.20)                                          |
|      Gender-specific safety considerations for woman traveling alone    |
|                                                                         |
|  YOUR SELECTION                                                         |
|  +-------------------------------------------------------------------+  |
|  | [Dropdown: Select correct interpretation]                         |  |
|  | Options:                                                          |  |
|  |   - diaspora_anxiety <- Primary                                   |  |
|  |   - safety_concern                                                |  |
|  |   - solo_female_travel                                            |  |
|  |   - MULTIPLE (select below)                                       |  |
|  |   - OTHER (specify below)                                         |  |
|  +-------------------------------------------------------------------+  |
|                                                                         |
|  If MULTIPLE selected:                                                  |
|  [x] diaspora_anxiety   [x] solo_female_travel   [ ] safety_concern     |
|                                                                         |
|  If OTHER selected:                                                     |
|  Custom interpretation: [________________________________]              |
|                                                                         |
+-----------------------------------------------------------------------+
|  RESPONSE PREVIEW                                                       |
|  +-------------------------------------------------------------------+  |
|  | [TravelAdvisorAgent response displayed here]                      |  |
|  |                                                                   |  |
|  | "Ghana is remarkably welcoming to visitors from the African       |  |
|  | diaspora, especially women. Many solo female travelers from       |  |
|  | the US describe feeling an unexpected sense of homecoming..."     |  |
|  |                                                                   |  |
|  | [Full response expandable]                                        |  |
|  +-------------------------------------------------------------------+  |
|                                                                         |
|  RESPONSE QUALITY                                                       |
|  How well does this response serve the customer?                        |
|                                                                         |
|  ( ) 1 (Poor)  ( ) 2  ( ) 3 (Acceptable)  ( ) 4  ( ) 5 (Excellent)      |
|                                                                         |
|  Response notes (required if rating 1-2): [________________________]    |
|                                                                         |
+-----------------------------------------------------------------------+
|  CONTRASTIVE REASONING                                                  |
|  Explain why the selected interpretation is correct and others aren't.  |
|  This reasoning becomes part of the few-shot example.                   |
|                                                                         |
|  +-------------------------------------------------------------------+  |
|  | The combination of "Black American woman" with "alone" signals    |  |
|  | intersecting concerns about race AND gender. While safety is      |  |
|  | mentioned, the phrasing "Black American" (rather than just        |  |
|  | "American") reveals this is primarily about identity and          |  |
|  | belonging. A pure safety question would ask about crime rates     |  |
|  | or health advisories. The solo female aspect adds complexity      |  |
|  | but the core concern is diaspora-specific acceptance.             |  |
|  +-------------------------------------------------------------------+  |
|                                                                         |
|  [Min 50 characters, aim for 100-200]                                   |
|                                                                         |
+-----------------------------------------------------------------------+
|  REVIEW METADATA                                                        |
|                                                                         |
|  TEACHING VALUE                                                         |
|  How instructive is this example for the system to learn from?          |
|                                                                         |
|  ( ) 1 (Obvious case)                                                   |
|  ( ) 2 (Routine)                                                        |
|  ( ) 3 (Standard) <- default                                            |
|  ( ) 4 (Instructive -- shows important pattern)                         |
|  ( ) 5 (Exceptional -- anchor example)                                  |
|                                                                         |
|  Tip: Rate 4-5 for nuanced cases, emotional complexity, or unusual      |
|  phrasings that demonstrate valuable reasoning patterns.                |
|                                                                         |
|  ---------------------------------------------------------------------  |
|                                                                         |
|  MISINTERPRETATION PATTERN (if marking system wrong)                    |
|  Is this a recurring pattern you've noticed?                            |
|                                                                         |
|  [Dropdown]                                                             |
|  - Not a pattern / First time                                           |
|  - Safety vs Belonging confusion                                        |
|  - Price vs Value confusion                                             |
|  - Logistics vs Emotion                                                 |
|  - Individual vs Family dynamics                                        |
|  - Heritage vs Safari routing                                           |
|  - Too literal interpretation                                           |
|  - Over-disambiguation                                                  |
|  - Other (describe below)                                               |
|                                                                         |
|  Pattern notes: [________________________________]                      |
|                                                                         |
+-----------------------------------------------------------------------+
|                                                                         |
|  [Submit & Next]                              [Save Draft] [Skip]        |
|                                                                         |
+-----------------------------------------------------------------------+
```

---

# SAFARI MARKET REVIEW EXAMPLE

## Example: Luxury Safari Budget Concern

```
+-----------------------------------------------------------------------+
|  REVIEW #73 of 100                                    [Skip] [Save Draft]|
+-----------------------------------------------------------------------+
|                                                                         |
|  QUESTION                                                               |
|  +-------------------------------------------------------------------+  |
|  | "Is a safari in Tanzania worth the money or is it overpriced?"    |  |
|  +-------------------------------------------------------------------+  |
|                                                                         |
+-----------------------------------------------------------------------+
|  CONTEXT PANEL                                                          |
|  +--------------------------+  +----------------------------------+     |
|  | AUTOCOMPLETE CLUSTER     |  | JOURNEY CONTEXT                  |     |
|  | safari_cost_value        |  | Stage: Evaluation                |     |
|  | 89 variants              |  | Likely next:                     |     |
|  |                          |  | - Tanzania safari packages       |     |
|  | Related phrasings:       |  | - Best time for Tanzania safari  |     |
|  | - African safari cost    |  | - Tanzania vs Kenya safari       |     |
|  | - Is safari expensive    |  |                                  |     |
|  | - Safari worth it        |  | Market: Majestic Africa          |     |
|  +--------------------------+  +----------------------------------+     |
|                                                                         |
+-----------------------------------------------------------------------+
|  SYSTEM INTERPRETATIONS                                                 |
|                                                                         |
|  ( ) budget_concern (0.55)                                              |
|      Worried about overall cost, seeking price justification            |
|                                                                         |
|  ( ) value_seeking (0.30)                                               |
|      Wants to understand what makes safari worthwhile                   |
|                                                                         |
|  ( ) luxury_comparison (0.15)                                           |
|      Comparing safari to other luxury travel options                    |
|                                                                         |
|  YOUR SELECTION                                                         |
|  +-------------------------------------------------------------------+  |
|  | [Dropdown: Select correct interpretation]                         |  |
|  | Selected: value_seeking                                           |  |
|  +-------------------------------------------------------------------+  |
|                                                                         |
+-----------------------------------------------------------------------+
|  RESPONSE PREVIEW                                                       |
|  +-------------------------------------------------------------------+  |
|  | [TravelAdvisorAgent response - Majestic Africa voice]             |  |
|  |                                                                   |  |
|  | "A Tanzania safari is one of the few travel experiences that      |  |
|  | genuinely delivers more than promised. The Serengeti migration    |  |
|  | isn't just wildlife viewing -- it's witnessing one of Earth's     |  |
|  | great natural spectacles. What makes safari 'worth it' isn't      |  |
|  | the cost per day, but what you carry home: the sound of lions     |  |
|  | at dawn, the scale of the African sky, moments that become        |  |
|  | reference points in your life..."                                 |  |
|  +-------------------------------------------------------------------+  |
|                                                                         |
|  RESPONSE QUALITY                                                       |
|  ( ) 1  ( ) 2  ( ) 3  (x) 4  ( ) 5                                      |
|                                                                         |
+-----------------------------------------------------------------------+
|  CONTRASTIVE REASONING                                                  |
|  +-------------------------------------------------------------------+  |
|  | The word "worth" is key here -- "is it worth the money" is        |  |
|  | different from "how much does it cost." Budget_concern would      |  |
|  | be triggered by "can I afford" or "cheaper options" language.     |  |
|  | This question is really asking "will I get value for my           |  |
|  | investment" which is value_seeking. The "overpriced" framing      |  |
|  | suggests they've seen prices and are seeking justification,       |  |
|  | not negotiation. Response should focus on unique value            |  |
|  | proposition, not price reduction options.                         |  |
|  +-------------------------------------------------------------------+  |
|                                                                         |
+-----------------------------------------------------------------------+
|  REVIEW METADATA                                                        |
|                                                                         |
|  TEACHING VALUE: (x) 4 (Instructive)                                    |
|  Reason: Shows important budget_concern vs value_seeking distinction    |
|                                                                         |
|  MISINTERPRETATION PATTERN: Price vs Value confusion                    |
|  Pattern notes: System defaulted to budget when "worth" = value seeking |
|                                                                         |
+-----------------------------------------------------------------------+
```

---

# FIELD SPECIFICATIONS

## Required Fields

| Field | Type | Required | Validation |
|-------|------|----------|------------|
| Selected interpretation | Dropdown | YES | Must select one |
| Contrastive reasoning | Text | YES | Min 50 characters |
| Response quality | Radio 1-5 | YES | Must select |
| Teaching value | Radio 1-5 | YES | Default 3 |

## Conditional Fields

| Field | Condition | Type |
|-------|-----------|------|
| Response notes | If response_quality <= 2 | Text (required) |
| Multiple selections | If "MULTIPLE" chosen | Checkboxes |
| Custom interpretation | If "OTHER" chosen | Text (required) |
| Misinterpretation pattern | If system was wrong | Dropdown |
| Pattern notes | If pattern selected | Text (optional) |

---

# DATA MODEL

## Review Record

```python
@dataclass
class HumanReview:
    # Identification
    review_id: str
    paa_question_id: str
    reviewer_id: str  # "michael" for your reviews
    
    # Core review
    original_interpretations: List[Dict]  # What system produced
    selected_interpretation: str  # Single code or "MULTIPLE" or "OTHER"
    selected_codes: List[str]  # If MULTIPLE
    custom_interpretation: Optional[str]  # If OTHER
    contrastive_reasoning: str
    
    # Quality ratings
    response_quality_rating: int  # 1-5
    response_quality_notes: Optional[str]
    teaching_value: int  # 1-5, default 3
    
    # Pattern tracking
    misinterpretation_pattern: Optional[str]
    pattern_notes: Optional[str]
    
    # Metadata
    review_started_at: datetime
    review_completed_at: datetime
    review_duration_seconds: int
    
    # Context captured at review time
    autocomplete_cluster: Optional[str]
    journey_stage: Optional[str]
    market_segment: str  # "heritage" or "safari"
```

## Database Schema

```sql
CREATE TABLE heritage_africa.human_reviews (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    paa_question_id UUID NOT NULL,
    reviewer_id VARCHAR(100) NOT NULL,
    
    -- Core review data
    original_interpretations JSONB NOT NULL,
    selected_interpretation VARCHAR(100) NOT NULL,
    selected_codes TEXT[],
    custom_interpretation TEXT,
    contrastive_reasoning TEXT NOT NULL,
    
    -- Quality ratings
    response_quality_rating INTEGER NOT NULL CHECK (response_quality_rating BETWEEN 1 AND 5),
    response_quality_notes TEXT,
    teaching_value INTEGER NOT NULL DEFAULT 3 CHECK (teaching_value BETWEEN 1 AND 5),
    
    -- Pattern tracking
    misinterpretation_pattern_id UUID REFERENCES heritage_africa.misinterpretation_patterns(id),
    pattern_notes TEXT,
    
    -- Context captured
    autocomplete_cluster VARCHAR(255),
    journey_stage VARCHAR(50),
    market_segment VARCHAR(20) NOT NULL,  -- 'heritage' or 'safari'
    
    -- Timestamps
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    review_started_at TIMESTAMP WITH TIME ZONE,
    review_completed_at TIMESTAMP WITH TIME ZONE,
    review_duration_seconds INTEGER,
    
    -- Indexing
    CONSTRAINT unique_review UNIQUE(paa_question_id, reviewer_id)
);

-- Indexes
CREATE INDEX idx_reviews_teaching ON heritage_africa.human_reviews(teaching_value DESC);
CREATE INDEX idx_reviews_response_quality ON heritage_africa.human_reviews(response_quality_rating);
CREATE INDEX idx_reviews_pattern ON heritage_africa.human_reviews(misinterpretation_pattern_id);
CREATE INDEX idx_reviews_reviewer ON heritage_africa.human_reviews(reviewer_id);
CREATE INDEX idx_reviews_market ON heritage_africa.human_reviews(market_segment);
```

---

# FLASK IMPLEMENTATION

## Routes

```python
# routes/review.py

from flask import Blueprint, render_template, request, redirect, url_for
from services.review_service import ReviewService
from services.reviewer_assignment import ReviewerAssignmentService

review_bp = Blueprint('review', __name__)

@review_bp.route('/review/queue')
def review_queue():
    """Display review queue with pending items."""
    service = ReviewService()
    assignment_service = ReviewerAssignmentService()
    
    # Get current reviewer (from session in production)
    reviewer_id = 'michael'
    
    # Get this reviewer's queue
    pending = assignment_service.get_my_queue(reviewer_id)
    stats = service.get_review_stats(reviewer_id)
    
    return render_template('review/queue.html', 
        pending=pending, 
        stats=stats,
        reviewer_id=reviewer_id
    )

@review_bp.route('/review/<question_id>')
def review_question(question_id: str):
    """Display single question for review."""
    service = ReviewService()
    
    # Get question with all context
    question = service.get_question_for_review(question_id)
    
    # Get interpretations from EvaluationAgent
    interpretations = service.get_interpretations(question_id)
    
    # Get response preview from TravelAdvisorAgent
    response_preview = service.get_response_preview(question_id, interpretations)
    
    # Get context (Autocomplete cluster, Related Searches)
    context = service.get_question_context(question_id)
    
    # Get misinterpretation patterns for dropdown
    patterns = service.get_misinterpretation_patterns()
    
    return render_template('review/question.html',
        question=question,
        interpretations=interpretations,
        response_preview=response_preview,
        context=context,
        patterns=patterns
    )

@review_bp.route('/review/<question_id>/submit', methods=['POST'])
def submit_review(question_id: str):
    """Submit completed review."""
    service = ReviewService()
    
    review_data = {
        'paa_question_id': question_id,
        'reviewer_id': 'michael',  # Or from session
        'selected_interpretation': request.form['selected_interpretation'],
        'selected_codes': request.form.getlist('selected_codes'),
        'custom_interpretation': request.form.get('custom_interpretation'),
        'contrastive_reasoning': request.form['contrastive_reasoning'],
        'response_quality_rating': int(request.form['response_quality_rating']),
        'response_quality_notes': request.form.get('response_quality_notes'),
        'teaching_value': int(request.form.get('teaching_value', 3)),
        'misinterpretation_pattern_id': request.form.get('misinterpretation_pattern'),
        'pattern_notes': request.form.get('pattern_notes'),
        'market_segment': request.form.get('market_segment', 'heritage'),
        'review_started_at': request.form['review_started_at'],
    }
    
    result = service.submit_review(review_data)
    
    if result['success']:
        # Get next question
        next_question = service.get_next_pending()
        if next_question:
            return redirect(url_for('review.review_question', question_id=next_question.id))
        else:
            return redirect(url_for('review.review_complete'))
    else:
        return render_template('review/error.html', error=result['error'])
```

## Review Service

```python
# services/review_service.py

from typing import Dict, List, Any, Optional
from datetime import datetime
import asyncpg

class ReviewService:
    """Service for human review operations."""
    
    def __init__(self, db_pool: asyncpg.Pool, weaviate_client):
        self.db = db_pool
        self.weaviate = weaviate_client
    
    async def submit_review(self, review_data: Dict) -> Dict:
        """Submit review and update learning loop."""
        
        # Calculate duration
        started = datetime.fromisoformat(review_data['review_started_at'])
        completed = datetime.utcnow()
        duration = int((completed - started).total_seconds())
        
        review_data['review_completed_at'] = completed
        review_data['review_duration_seconds'] = duration
        
        # Save to database
        review_id = await self._save_review(review_data)
        
        # Update Weaviate with new few-shot example
        await self._update_weaviate_example(review_data)
        
        # Flag for agent review if response quality low
        if review_data['response_quality_rating'] <= 2:
            await self._flag_for_agent_review(review_data)
        
        # Update pattern statistics
        if review_data.get('misinterpretation_pattern_id'):
            await self._update_pattern_stats(review_data['misinterpretation_pattern_id'])
        
        # Update review queue status
        await self._update_queue_status(review_data['paa_question_id'], 'completed')
        
        return {'success': True, 'review_id': review_id}
    
    async def _update_weaviate_example(self, review_data: Dict):
        """Add reviewed example to Weaviate with teaching value."""
        
        example = {
            'question_text': review_data['question_text'],
            'correct_interpretation': review_data['selected_interpretation'],
            'contrastive_reasoning': review_data['contrastive_reasoning'],
            'teaching_value': review_data['teaching_value'],
            'market_segment': review_data['market_segment'],
            'human_reviewed': True,
            'reviewed_at': review_data['review_completed_at'].isoformat()
        }
        
        await self.weaviate.add_example(example)
    
    async def _flag_for_agent_review(self, review_data: Dict):
        """Flag low-quality responses for TravelAdvisorAgent prompt review."""
        
        await self.db.execute("""
            INSERT INTO heritage_africa.agent_review_flags
            (review_id, agent_type, reason, notes, created_at)
            VALUES ($1, 'travel_advisor', 'low_response_quality', $2, NOW())
        """, review_data['review_id'], review_data.get('response_quality_notes'))
    
    async def get_review_stats(self, reviewer_id: str) -> Dict:
        """Get review statistics for a reviewer."""
        
        stats = await self.db.fetchrow("""
            SELECT 
                COUNT(*) FILTER (WHERE review_completed_at IS NOT NULL) as completed,
                COUNT(*) FILTER (WHERE review_completed_at IS NULL) as pending,
                ROUND(AVG(review_duration_seconds)) as avg_duration_seconds,
                COUNT(*) FILTER (WHERE market_segment = 'heritage') as heritage_count,
                COUNT(*) FILTER (WHERE market_segment = 'safari') as safari_count
            FROM heritage_africa.human_reviews
            WHERE reviewer_id = $1
        """, reviewer_id)
        
        return dict(stats)
```

---

# REVIEW ANALYTICS DASHBOARD

## Key Metrics

```sql
-- Review progress by market segment
SELECT 
    market_segment,
    COUNT(*) FILTER (WHERE review_completed_at IS NOT NULL) as completed,
    COUNT(*) FILTER (WHERE review_completed_at IS NULL) as pending,
    ROUND(AVG(review_duration_seconds)) as avg_duration_seconds
FROM heritage_africa.human_reviews
WHERE reviewer_id = 'michael'
GROUP BY market_segment;

-- Teaching value distribution
SELECT 
    teaching_value,
    COUNT(*) as count,
    ROUND(100.0 * COUNT(*) / SUM(COUNT(*)) OVER (), 1) as percentage
FROM heritage_africa.human_reviews
GROUP BY teaching_value
ORDER BY teaching_value;

-- Response quality distribution by market
SELECT 
    market_segment,
    response_quality_rating,
    COUNT(*) as count
FROM heritage_africa.human_reviews
GROUP BY market_segment, response_quality_rating
ORDER BY market_segment, response_quality_rating;

-- Top misinterpretation patterns
SELECT 
    mp.pattern_name,
    COUNT(hr.id) as occurrences,
    hr.market_segment
FROM heritage_africa.misinterpretation_patterns mp
LEFT JOIN heritage_africa.human_reviews hr ON hr.misinterpretation_pattern_id = mp.id
GROUP BY mp.id, mp.pattern_name, hr.market_segment
HAVING COUNT(hr.id) > 0
ORDER BY occurrences DESC;
```

---

# CORRECTION DETECTION CROSS-REFERENCE

Customer correction detection is fully specified in **07A_LEARNING_LOOP_ENHANCEMENTS**, Enhancement 5.

**Key details:**

Detection phrases (feature flagged OFF at launch):
- "not what i meant"
- "not what i asked"
- "that's not what"
- "you misunderstood"
- "i meant"
- "no, i was asking"
- "that's not right"
- "let me clarify"
- "i didn't ask about"
- "wrong question"

**Feature flag:** `enable_correction_detection: bool = False`

**Activation:** Approximately January 15, 2026 (after launch stabilizes)

When enabled, detected corrections trigger "Highest" priority reviews in the queue.

---

# VERIFICATION CHECKLIST

## Before Human Review Begins

- [ ] Review queue displays pending PAA questions
- [ ] Queue shows both heritage AND safari questions
- [ ] Reviewer assignment working (Phase 1: all to Michael)
- [ ] Context panel shows Autocomplete cluster (when available)
- [ ] Context panel shows journey stage (when available)
- [ ] Interpretation selection dropdown works
- [ ] MULTIPLE selection mode works
- [ ] OTHER custom interpretation mode works
- [ ] Response preview displays correctly
- [ ] Response quality rating saves (scale 1-5 with definitions visible)
- [ ] Response notes required when rating <= 2
- [ ] Teaching value rating saves (default 3)
- [ ] Misinterpretation pattern dropdown populated (8 patterns)
- [ ] Submit & Next flow works
- [ ] Skip and Save Draft work
- [ ] Review duration tracked
- [ ] Market segment captured on each review

## After 100 PAA Review Complete

- [ ] 100 reviews recorded in database
- [ ] Balanced coverage: ~50 heritage, ~50 safari questions
- [ ] Teaching value distribution reasonable (15-25 rated 4-5)
- [ ] Response quality issues logged (expect 10-20 rated 1-2)
- [ ] Misinterpretation patterns analyzed
- [ ] All reviews synced to Weaviate
- [ ] High teaching-value retrieval verified
- [ ] Pattern trends identified for prompt improvements

---

# NEXT DOCUMENT

Proceed to **07_LEARNING_LOOP.md** for the complete learning loop architecture.

See **07A_LEARNING_LOOP_ENHANCEMENTS.md** for detailed enhancement specifications including correction detection.
