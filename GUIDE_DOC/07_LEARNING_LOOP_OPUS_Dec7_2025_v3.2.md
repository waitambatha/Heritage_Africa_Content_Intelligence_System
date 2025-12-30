# Heritage Africa Content Intelligence System
# 07: LEARNING LOOP
## Version 3.2 | December 7, 2025

---

# DOCUMENT CONTROL

| Field | Value |
|-------|-------|
| Version | 3.2 |
| Updated | December 7, 2025 |
| Status | **PRE-LAUNCH REQUIREMENT** |
| Depends On | 04_EVALUATION_AGENT, 06_HUMAN_REVIEW_SYSTEM |
| Related | 07A_LEARNING_LOOP_ENHANCEMENTS (retrieval boost, teaching value) |

---

# DOCUMENT PURPOSE

This document explains the learning loop -- the mechanism by which the system improves over time through human review. This is arguably the most valuable aspect of the architecture because it creates **compound returns** on human effort.

Every review does not just help one question -- it helps an entire class of similar questions forever.

---

# THE COMPOUND LEARNING PRINCIPLE

## Traditional AI System Learning

In traditional systems, human reviews question A, system learns about question A, similar question B arrives, and system has no memory of question A. Each review is isolated, and learning does not compound.

## Heritage Africa Learning Loop

In our system, human reviews question A and provides contrastive reasoning, question A becomes a few-shot example in Weaviate, similar question B arrives, system retrieves question A as context, Claude sees the reviewed example with reasoning, Claude produces better analysis for question B, and if question B is reviewed, it ALSO becomes an example. Future questions C, D, E benefit from BOTH A and B. Each review improves ALL future similar questions.

---

# SYSTEM ARCHITECTURE

```
+-------------------------------------------------------------------------+
|                         LEARNING LOOP ARCHITECTURE                       |
+-------------------------------------------------------------------------+
|                                                                          |
|   +----------------+         +----------------+         +----------------+
|   |   New          |         |  Weaviate      |         |  Few-Shot      |
|   |   Question     |-------->|  Retrieval     |-------->|  Examples      |
|   +----------------+         +----------------+         +-------+--------+
|                                                                 |
|                                                                 v
|   +----------------+         +----------------+         +----------------+
|   |   Reviewed     |<--------|  EvaluationAgent         |  Enhanced      |
|   |   Question     |         |  (with examples)|------->|  Analysis      |
|   +-------+--------+         +----------------+         +----------------+
|           |
|           |  Human Review
|           |  + Contrastive Reasoning
|           v
|   +----------------+         +----------------+
|   |  PostgreSQL    |-------->|  Weaviate      |  (New example embedded)
|   |  Few-Shot Lib  |         |  Vector Store  |
|   +-------+--------+         +----------------+
|           |
|           +----------------------------------------------------------+
|                           (Available for next similar question)      |
|                                                                      |
+----------------------------------------------------------------------+
```

---

# HOW DYNAMIC FEW-SHOT RETRIEVAL WORKS

## Step 1: New Question Arrives

A new question enters the system:

> "Can I bring my white husband on the Ghana trip?"

## Step 2: Semantic Search in Weaviate

The question is embedded and compared against all reviewed questions in Weaviate:

```python
# Weaviate finds the most similar reviewed questions
similar_examples = weaviate.retrieve_similar_few_shots(
    query_text="Can I bring my white husband on the Ghana trip?",
    limit=5,
    min_teaching_value=0.5
)
```

Weaviate returns questions like:

- "What if I don't feel African enough to go to Ghana?" (discussed biracial/white partner)
- "My partner is white - will they feel out of place?" (directly relevant)
- "Can my non-Black family members join the heritage tour?" (similar situation)

## Step 3: Examples Formatted for Claude

The retrieved examples are formatted with their contrastive reasoning:

```
### Example 1
**Question**: "What if I don't feel African enough to go to Ghana?"
**Claude initially thought**: heritage_seeker_diaspora_anxiety (45%)
**Correct interpretation**: biracial_appearance_concern (25%)
**Why this was correct**: The 'enough' phrasing signals biracial identity 
measurement rather than standard diaspora anxiety...

### Example 2
**Question**: "My partner is white - will they feel out of place?"
**Claude initially thought**: white_partner_accompanying (70%)
**Correct interpretation**: white_partner_accompanying (70%)
**Was Claude correct**: Yes
**Key learning**: White partner questions are usually straightforward, 
but always check for hidden concern about partner's comfort vs. 
partner's impact on the person's own heritage experience...
```

## Step 4: Claude Analyzes with Context

The EvaluationAgent prompt now includes these relevant examples. Claude sees what similar questions looked like, what Claude initially thought, what the correct answer was, and WHY it was correct (the contrastive reasoning).

This dramatically improves Claude's analysis of the new question.

## Step 5: If Reviewed, Cycle Continues

If this question is also reviewed, it joins the few-shot library, future similar questions benefit from it, and the knowledge compounds.

---

# RETRIEVAL BOOST BY TEACHING VALUE

**Note:** The teaching_value retrieval boost formula is fully specified in **07A_LEARNING_LOOP_ENHANCEMENTS**.

High teaching-value examples (rated 4-5 by human reviewers) are retrieved preferentially, even if slightly less similar. This ensures the most instructive examples influence future analyses.

**Boost Formula (from 07A):**

```python
boosted_score = (1 - similarity_distance) + (teaching_value - 3) * 0.05
# teaching_value 5 adds +0.10
# teaching_value 1 subtracts -0.10
```

---

# IMPLEMENTING THE LEARNING LOOP

## Few-Shot Library Service

```python
# services/few_shot_library.py

from typing import List, Dict, Any, Optional
from datetime import datetime
import asyncpg
from services.weaviate_client import WeaviateClient
import json

class FewShotLibraryService:
    """
    Manages the few-shot learning library.
    Handles adding examples, retrieval, and quality management.
    """
    
    def __init__(
        self,
        pg_pool: asyncpg.Pool,
        weaviate_client: WeaviateClient
    ):
        self.pg_pool = pg_pool
        self.weaviate = weaviate_client
    
    async def add_example(
        self,
        source_type: str,
        source_id: str,
        question_text: str,
        original_interpretations: List[Dict],
        original_primary: str,
        original_confidence: float,
        original_reasoning_chain: str,
        selected_interpretation: str,
        contrastive_reasoning: str,
        reviewer: str,
        teaching_value: int = 3,  # From human review (1-5)
        market_segment: str = "heritage"
    ) -> str:
        """
        Add a new example to the few-shot library.
        
        This is called when a reviewer submits a completed review.
        teaching_value comes from the human reviewer's rating (1-5).
        """
        
        was_primary_correct = original_primary == selected_interpretation
        
        # Normalize teaching_value to 0-1 score for compatibility
        teaching_value_score = teaching_value / 5.0
        
        # Determine interpretation category
        interpretation_category = self._extract_category(selected_interpretation)
        
        # Extract signal types from contrastive reasoning
        signal_types = self._extract_signal_types(contrastive_reasoning)
        
        async with self.pg_pool.acquire() as conn:
            # Insert into PostgreSQL
            few_shot_id = await conn.fetchval("""
                INSERT INTO heritage_africa.few_shot_library (
                    source_type,
                    source_id,
                    question_text,
                    question_text_normalized,
                    original_interpretations,
                    original_primary_interpretation,
                    original_primary_confidence,
                    original_reasoning_chain,
                    selected_interpretation,
                    was_primary_correct,
                    contrastive_reasoning,
                    teaching_value_score,
                    teaching_value_rating,
                    interpretation_category,
                    market_segment,
                    signal_types,
                    reviewed_by,
                    reviewed_at
                ) VALUES (
                    $1, $2, $3, LOWER(TRIM($3)), $4, $5, $6, $7, $8, $9, 
                    $10, $11, $12, $13, $14, $15, $16, NOW()
                )
                RETURNING few_shot_id
            """,
                source_type,
                source_id,
                question_text,
                json.dumps(original_interpretations),
                original_primary,
                original_confidence,
                original_reasoning_chain,
                selected_interpretation,
                was_primary_correct,
                contrastive_reasoning,
                teaching_value_score,
                teaching_value,
                interpretation_category,
                market_segment,
                signal_types,
                reviewer
            )
        
        # Add to Weaviate for semantic search
        weaviate_id = self.weaviate.add_few_shot_example(
            question_text=question_text,
            postgresql_id=str(few_shot_id),
            original_primary_interpretation=original_primary,
            selected_interpretation=selected_interpretation,
            was_primary_correct=was_primary_correct,
            interpretation_category=interpretation_category,
            market_segment=market_segment,
            contrastive_reasoning=contrastive_reasoning,
            teaching_value_score=teaching_value_score,
            teaching_value_rating=teaching_value,
            signal_types=signal_types
        )
        
        # Update PostgreSQL with Weaviate reference
        async with self.pg_pool.acquire() as conn:
            await conn.execute("""
                UPDATE heritage_africa.few_shot_library
                SET weaviate_id = $2, embedded_at = NOW()
                WHERE few_shot_id = $1
            """, few_shot_id, weaviate_id)
        
        return str(few_shot_id)
    
    def _extract_category(self, interpretation: str) -> str:
        """
        Extract broad category from interpretation type.
        
        Categories align with Document 04 interpretation taxonomy:
        - Heritage market: heritage, identity, partner_family
        - Safari market: wildlife, adventure, photography
        - Cross-market: price, safety, logistics, experience
        """
        
        categories = {
            # Heritage market categories
            'heritage': ['heritage', 'diaspora', 'ancestral', 'roots', 'motherland', 
                        'cultural_preparation', 'family_reconnection', 'spiritual_journey',
                        'historical_trauma', 'dna_discovery'],
            'identity': ['biracial', 'adoption', 'dna', 'identity', 'first_generation',
                        'diaspora_anxiety', 'biracial_appearance', 'language_barrier'],
            'partner_family': ['partner', 'spouse', 'family', 'parent', 'elderly',
                              'white_partner', 'group_dynamics'],
            
            # Safari market categories
            'wildlife': ['wildlife', 'safari', 'photographer', 'animal', 'migration',
                        'photography_focus', 'wildlife_expectation', 'conservation_ethics'],
            'adventure': ['adventure', 'adventure_validation', 'physical_capability',
                         'timing_optimization', 'solo_travel'],
            
            # Cross-market categories
            'price': ['price', 'cost', 'value', 'worth', 'budget', 'budget_concern',
                     'value_seeking', 'luxury_comparison'],
            'safety': ['safety', 'security', 'health', 'risk', 'safety_concern'],
            'logistics': ['logistics', 'visa', 'timing', 'schedule', 'physical'],
            'experience': ['bucket_list', 'honeymoon', 'anniversary', 'solo', 'experience']
        }
        
        interpretation_lower = interpretation.lower()
        
        for category, keywords in categories.items():
            if any(kw in interpretation_lower for kw in keywords):
                return category
        
        return 'general'
    
    def _extract_signal_types(self, contrastive_reasoning: str) -> List[str]:
        """Extract signal types mentioned in contrastive reasoning."""
        
        signal_patterns = [
            ('phrasing_signal', ['phrasing', 'word choice', 'language']),
            ('emotional_signal', ['emotion', 'feeling', 'anxiety', 'fear', 'excitement']),
            ('context_signal', ['context', 'background', 'situation']),
            ('pattern_signal', ['pattern', 'typical', 'common']),
            ('destination_signal', ['ghana', 'botswana', 'kenya', 'tanzania', 'safari', 'heritage']),
            ('demographic_signal', ['age', 'gender', 'family', 'solo'])
        ]
        
        reasoning_lower = contrastive_reasoning.lower()
        found_signals = []
        
        for signal_type, keywords in signal_patterns:
            if any(kw in reasoning_lower for kw in keywords):
                found_signals.append(signal_type)
        
        return found_signals
    
    async def retrieve_examples(
        self,
        question_text: str,
        limit: int = 5,
        min_teaching_value: float = 0.5,
        market_segment: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Retrieve relevant few-shot examples for a question.
        
        This is the core of dynamic few-shot retrieval.
        Uses Weaviate semantic search with optional market segment filtering.
        """
        
        # Use Weaviate for semantic search with teaching_value boost
        # (boost implementation in 07A_LEARNING_LOOP_ENHANCEMENTS)
        examples = self.weaviate.retrieve_similar_with_boost(
            text=question_text,
            limit=limit,
            min_similarity=0.75,
            market_segment=market_segment
        )
        
        # Track retrieval for analytics
        if examples:
            await self._log_retrieval(
                question_text=question_text,
                retrieved_ids=[ex.get('postgresql_id') for ex in examples]
            )
        
        return examples
    
    async def _log_retrieval(
        self,
        question_text: str,
        retrieved_ids: List[str]
    ) -> None:
        """Log retrieval for analytics."""
        
        async with self.pg_pool.acquire() as conn:
            # Update retrieval count for each example
            for ex_id in retrieved_ids:
                if ex_id:
                    await conn.execute("""
                        UPDATE heritage_africa.few_shot_library
                        SET 
                            retrieval_count = retrieval_count + 1,
                            last_retrieved_at = NOW()
                        WHERE few_shot_id = $1
                    """, ex_id)
    
    async def get_library_stats(self) -> Dict[str, Any]:
        """Get statistics about the few-shot library."""
        
        async with self.pg_pool.acquire() as conn:
            stats = await conn.fetchrow("""
                SELECT 
                    COUNT(*) as total_examples,
                    COUNT(CASE WHEN was_primary_correct THEN 1 END) as claude_correct,
                    COUNT(CASE WHEN NOT was_primary_correct THEN 1 END) as claude_wrong,
                    AVG(teaching_value_score) as avg_teaching_value,
                    SUM(retrieval_count) as total_retrievals,
                    COUNT(DISTINCT interpretation_category) as categories_covered,
                    COUNT(CASE WHEN market_segment = 'heritage' THEN 1 END) as heritage_examples,
                    COUNT(CASE WHEN market_segment = 'safari' THEN 1 END) as safari_examples
                FROM heritage_africa.few_shot_library
                WHERE is_active = TRUE
            """)
            
            by_category = await conn.fetch("""
                SELECT 
                    interpretation_category,
                    market_segment,
                    COUNT(*) as count
                FROM heritage_africa.few_shot_library
                WHERE is_active = TRUE
                GROUP BY interpretation_category, market_segment
                ORDER BY count DESC
            """)
            
            return {
                'total_examples': stats['total_examples'],
                'heritage_examples': stats['heritage_examples'],
                'safari_examples': stats['safari_examples'],
                'claude_initially_correct_rate': (
                    stats['claude_correct'] / stats['total_examples'] 
                    if stats['total_examples'] > 0 else 0
                ),
                'avg_teaching_value': float(stats['avg_teaching_value'] or 0),
                'total_retrievals': stats['total_retrievals'] or 0,
                'categories_covered': stats['categories_covered'],
                'by_category': [dict(row) for row in by_category]
            }
    
    async def deactivate_example(
        self,
        few_shot_id: str,
        reason: str
    ) -> None:
        """Deactivate an example (e.g., if found to be incorrect)."""
        
        async with self.pg_pool.acquire() as conn:
            await conn.execute("""
                UPDATE heritage_africa.few_shot_library
                SET 
                    is_active = FALSE,
                    deactivated_reason = $2,
                    deactivated_at = NOW()
                WHERE few_shot_id = $1
            """, few_shot_id, reason)
        
        # Note: The Weaviate entry remains but won't be retrieved
        # due to the is_active filter in PostgreSQL
```

## Format Examples for Prompt

```python
# services/prompt_builder.py

from typing import List, Dict, Any

def format_few_shot_examples(examples: List[Dict[str, Any]]) -> str:
    """
    Format retrieved few-shot examples for inclusion in the EvaluationAgent prompt.
    """
    
    if not examples:
        return """No similar reviewed examples available yet. Use your best judgment 
based on the interpretation taxonomy and general principles."""
    
    formatted_parts = []
    
    for i, ex in enumerate(examples, 1):
        was_correct = ex.get('was_correct', ex.get('was_primary_correct', False))
        market = ex.get('market_segment', 'unknown')
        
        formatted = f"""
### Example {i} ({market.title()} Market)

**Question**: "{ex['question_text']}"

**Claude's Initial Analysis**:
- Primary interpretation: {ex.get('original_primary', ex.get('original_primary_interpretation', 'unknown'))}
- Confidence: {ex.get('original_confidence', 0):.0%}

**Correct Interpretation**: {ex.get('selected', ex.get('selected_interpretation', 'unknown'))}

**Was Claude Correct**: {"Yes" if was_correct else "No"}

**Why This Interpretation Is Correct**:
{ex.get('contrastive_reasoning', 'No reasoning provided.')}

**Key Learning**: {_extract_key_learning(ex)}
"""
        formatted_parts.append(formatted)
    
    header = f"""
## Similar Reviewed Examples

The following {len(examples)} examples are similar to the current question and have been 
reviewed by humans. Pay close attention to the contrastive reasoning -- it explains 
what signals distinguish different interpretations.

"""
    
    return header + "\n---\n".join(formatted_parts)


def _extract_key_learning(example: Dict[str, Any]) -> str:
    """Extract a concise key learning from the example."""
    
    reasoning = example.get('contrastive_reasoning', '')
    
    if not reasoning:
        return "Consider the specific context and signals carefully."
    
    # Look for sentences with learning indicators
    learning_indicators = ['should', 'indicates', 'signals', 'means', 'suggests', 'learn', 'note that']
    
    sentences = reasoning.split('.')
    for sentence in sentences:
        if any(indicator in sentence.lower() for indicator in learning_indicators):
            return sentence.strip() + "."
    
    # Fallback: first sentence
    if sentences:
        return sentences[0].strip()[:200] + "..."
    
    return "Apply the contrastive reasoning to similar questions."
```

---

# CALIBRATION TRACKING

## Recording Predictions and Outcomes

```python
# services/calibration.py

from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import asyncpg

class CalibrationTracker:
    """
    Tracks prediction accuracy to monitor and improve calibration.
    """
    
    def __init__(self, pg_pool: asyncpg.Pool):
        self.pg_pool = pg_pool
    
    async def record_prediction(
        self,
        source_type: str,
        source_id: str,
        predicted_interpretation: str,
        predicted_confidence: float,
        market_segment: str,
        prompt_version: str,
        model_version: str
    ) -> str:
        """Record a prediction for later calibration analysis."""
        
        async with self.pg_pool.acquire() as conn:
            tracking_id = await conn.fetchval("""
                INSERT INTO heritage_africa.calibration_tracking (
                    source_type,
                    source_id,
                    predicted_interpretation,
                    predicted_confidence,
                    confidence_bucket,
                    market_segment,
                    prompt_version,
                    model_version
                ) VALUES (
                    $1, $2, $3, $4,
                    heritage_africa.get_confidence_bucket($4),
                    $5, $6, $7
                )
                RETURNING tracking_id
            """,
                source_type,
                source_id,
                predicted_interpretation,
                predicted_confidence,
                market_segment,
                prompt_version,
                model_version
            )
            
            return str(tracking_id)
    
    async def record_outcome(
        self,
        source_type: str,
        source_id: str,
        actual_interpretation: str,
        determined_by: str  # 'human_review', 'customer_revelation', 'inferred'
    ) -> None:
        """Record the actual outcome for a prediction."""
        
        async with self.pg_pool.acquire() as conn:
            await conn.execute("""
                UPDATE heritage_africa.calibration_tracking
                SET 
                    actual_interpretation = $3,
                    was_correct = (predicted_interpretation = $3),
                    outcome_determined_by = $4,
                    outcome_recorded_at = NOW()
                WHERE source_type = $1 AND source_id = $2
            """,
                source_type,
                source_id,
                actual_interpretation,
                determined_by
            )
    
    async def get_calibration_report(self, days: int = 30) -> Dict[str, Any]:
        """
        Get calibration report showing accuracy vs confidence.
        
        Perfect calibration: 80% confident predictions are correct 80% of time
        """
        
        async with self.pg_pool.acquire() as conn:
            by_bucket = await conn.fetch("""
                SELECT 
                    confidence_bucket,
                    COUNT(*) as total,
                    SUM(CASE WHEN was_correct THEN 1 ELSE 0 END) as correct,
                    ROUND(100.0 * SUM(CASE WHEN was_correct THEN 1 ELSE 0 END) / COUNT(*), 1) as accuracy
                FROM heritage_africa.calibration_tracking
                WHERE was_correct IS NOT NULL
                  AND created_at > NOW() - INTERVAL '%s days'
                GROUP BY confidence_bucket
                ORDER BY confidence_bucket
            """ % days)
            
            by_market = await conn.fetch("""
                SELECT 
                    market_segment,
                    COUNT(*) as total,
                    SUM(CASE WHEN was_correct THEN 1 ELSE 0 END) as correct,
                    ROUND(100.0 * SUM(CASE WHEN was_correct THEN 1 ELSE 0 END) / COUNT(*), 1) as accuracy
                FROM heritage_africa.calibration_tracking
                WHERE was_correct IS NOT NULL
                  AND created_at > NOW() - INTERVAL '%s days'
                GROUP BY market_segment
            """ % days)
            
            return {
                'by_confidence_bucket': [dict(row) for row in by_bucket],
                'by_market_segment': [dict(row) for row in by_market],
                'calibration_analysis': self._analyze_calibration(by_bucket)
            }
    
    def _analyze_calibration(self, buckets) -> Dict[str, Any]:
        """Analyze calibration quality."""
        
        over_confident = []
        under_confident = []
        well_calibrated = []
        
        for bucket in buckets:
            expected = float(bucket['confidence_bucket'].rstrip('%')) / 100
            actual = bucket['accuracy'] / 100
            
            if actual < expected - 0.1:
                over_confident.append(bucket['confidence_bucket'])
            elif actual > expected + 0.1:
                under_confident.append(bucket['confidence_bucket'])
            else:
                well_calibrated.append(bucket['confidence_bucket'])
        
        return {
            'over_confident_buckets': over_confident,
            'under_confident_buckets': under_confident,
            'well_calibrated_buckets': well_calibrated
        }
```

---

# METRICS TO TRACK

## Learning Impact Metrics

The learning loop's effectiveness should be measured across:

1. **Accuracy by library size**: Does accuracy improve as library grows?
2. **Retrieval relevance**: Are retrieved examples actually relevant?
3. **Category coverage**: Do we have examples for all interpretation types (both markets)?
4. **Teaching value distribution**: Are we adding high-value examples?

```python
# services/learning_metrics.py

from typing import Dict, Any, List
from datetime import datetime, timedelta
import asyncpg

class LearningMetrics:
    """Measure the impact of the learning loop."""
    
    def __init__(self, pg_pool: asyncpg.Pool):
        self.pg_pool = pg_pool
    
    async def get_learning_impact_report(self) -> Dict[str, Any]:
        """Generate a comprehensive learning impact report."""
        
        async with self.pg_pool.acquire() as conn:
            # Library growth over time
            growth = await conn.fetch("""
                SELECT 
                    DATE_TRUNC('week', reviewed_at) as week,
                    market_segment,
                    COUNT(*) as examples_added
                FROM heritage_africa.few_shot_library
                WHERE is_active = TRUE
                GROUP BY DATE_TRUNC('week', reviewed_at), market_segment
                ORDER BY week
            """)
            
            # Accuracy over time by market
            accuracy_trend = await conn.fetch("""
                SELECT 
                    DATE_TRUNC('week', created_at) as week,
                    market_segment,
                    AVG(CASE WHEN was_correct THEN 1.0 ELSE 0.0 END) as accuracy,
                    COUNT(*) as predictions
                FROM heritage_africa.calibration_tracking
                WHERE was_correct IS NOT NULL
                GROUP BY DATE_TRUNC('week', created_at), market_segment
                ORDER BY week
            """)
            
            # Most valuable examples (by retrieval count)
            top_examples = await conn.fetch("""
                SELECT 
                    question_text,
                    selected_interpretation,
                    market_segment,
                    retrieval_count,
                    teaching_value_score
                FROM heritage_africa.few_shot_library
                WHERE is_active = TRUE
                ORDER BY retrieval_count DESC
                LIMIT 10
            """)
            
            # Categories needing more examples (by market)
            category_coverage = await conn.fetch("""
                SELECT 
                    interpretation_category,
                    market_segment,
                    COUNT(*) as example_count,
                    AVG(teaching_value_score) as avg_teaching_value
                FROM heritage_africa.few_shot_library
                WHERE is_active = TRUE
                GROUP BY interpretation_category, market_segment
                ORDER BY example_count ASC
            """)
            
            return {
                'library_growth': [dict(row) for row in growth],
                'accuracy_trend': [dict(row) for row in accuracy_trend],
                'top_examples': [dict(row) for row in top_examples],
                'category_coverage': [dict(row) for row in category_coverage],
                'recommendations': self._generate_learning_recommendations(
                    category_coverage,
                    accuracy_trend
                )
            }
    
    def _generate_learning_recommendations(
        self,
        category_coverage,
        accuracy_trend
    ) -> List[str]:
        """Generate recommendations for improving the learning loop."""
        
        recommendations = []
        
        # Check for underrepresented categories
        for cat in category_coverage:
            if cat['example_count'] < 5:
                recommendations.append(
                    f"Category '{cat['interpretation_category']}' ({cat['market_segment']}) "
                    f"has only {cat['example_count']} examples. Prioritize reviewing "
                    f"questions in this category."
                )
        
        # Check if accuracy is improving
        if len(accuracy_trend) >= 4:
            recent_accuracy = sum(r['accuracy'] for r in accuracy_trend[-2:]) / 2
            early_accuracy = sum(r['accuracy'] for r in accuracy_trend[:2]) / 2
            
            if recent_accuracy > early_accuracy + 0.05:
                recommendations.append(
                    f"Accuracy has improved from {early_accuracy:.0%} to "
                    f"{recent_accuracy:.0%}. Learning loop is working!"
                )
            elif recent_accuracy < early_accuracy - 0.05:
                recommendations.append(
                    f"Accuracy has decreased from {early_accuracy:.0%} to "
                    f"{recent_accuracy:.0%}. Review recent few-shot additions "
                    f"for quality."
                )
        
        return recommendations
```

---

# FIRST 100 INTERACTIONS PROTOCOL

## Why the First 100 Matter

The first 100 reviewed interactions establish the foundation of the few-shot library. These examples will be retrieved thousands of times for future questions.

**Protocol:**

1. **Review everything** -- Even high-confidence auto-process items should be spot-checked
2. **Write detailed contrastive reasoning** -- Future Claude instances will learn from this
3. **Prioritize diverse examples** -- Cover as many interpretation categories as possible
4. **Balance both markets** -- Aim for approximately 50 heritage and 50 safari examples
5. **Flag patterns** -- Note where Claude consistently makes the same mistake

## Target Category Coverage

Ensure the first 100 include examples from these categories (aligned with Document 04 taxonomy):

**Heritage Market:**
- heritage (diaspora_anxiety, cultural_preparation, family_reconnection, spiritual_journey)
- identity (biracial_appearance, first_generation, language_barrier, dna_discovery)
- partner_family (white_partner, group_dynamics)

**Safari Market:**
- wildlife (wildlife_expectation, photography_focus, conservation_ethics)
- adventure (adventure_validation, physical_capability, timing_optimization, solo_travel)

**Cross-Market:**
- price (budget_concern, value_seeking, luxury_comparison)
- safety (safety_concern)
- logistics (timing, physical requirements)

## Tracking First-100 Progress

```python
# services/first_100_tracker.py

from typing import Dict, Any, List
import asyncpg

class First100Tracker:
    """Track progress on the critical first 100 reviewed interactions."""
    
    def __init__(self, pg_pool: asyncpg.Pool):
        self.pg_pool = pg_pool
    
    async def get_progress(self) -> Dict[str, Any]:
        """Get current progress on first 100."""
        
        async with self.pg_pool.acquire() as conn:
            few_shot_count = await conn.fetchval("""
                SELECT COUNT(*) FROM heritage_africa.few_shot_library
                WHERE is_active = TRUE
            """)
            
            by_market = await conn.fetch("""
                SELECT 
                    market_segment,
                    COUNT(*) as count
                FROM heritage_africa.few_shot_library
                WHERE is_active = TRUE
                GROUP BY market_segment
            """)
            
            by_category = await conn.fetch("""
                SELECT 
                    interpretation_category,
                    market_segment,
                    COUNT(*) as count
                FROM heritage_africa.few_shot_library
                WHERE is_active = TRUE
                GROUP BY interpretation_category, market_segment
            """)
            
            # Target categories for both markets
            target_categories = {
                'heritage': ['heritage', 'identity', 'partner_family', 'price', 'safety', 'logistics'],
                'safari': ['wildlife', 'adventure', 'price', 'safety', 'logistics', 'experience']
            }
            
            covered = {}
            for row in by_category:
                market = row['market_segment']
                cat = row['interpretation_category']
                if market not in covered:
                    covered[market] = set()
                covered[market].add(cat)
            
            missing = {}
            for market, cats in target_categories.items():
                covered_cats = covered.get(market, set())
                missing[market] = [cat for cat in cats if cat not in covered_cats]
            
            return {
                'total_examples': few_shot_count,
                'target': 100,
                'progress_percent': min(100, (few_shot_count / 100) * 100),
                'by_market': {row['market_segment']: row['count'] for row in by_market},
                'categories_covered': {k: list(v) for k, v in covered.items()},
                'categories_missing': missing,
                'category_distribution': [dict(row) for row in by_category],
                'recommendation': self._get_recommendation(few_shot_count, missing)
            }
    
    def _get_recommendation(self, count: int, missing: Dict[str, List[str]]) -> str:
        """Get recommendation for what to focus on."""
        
        if count < 20:
            return "Focus on adding diverse examples across both markets."
        elif count < 50:
            all_missing = []
            for market, cats in missing.items():
                all_missing.extend([f"{cat} ({market})" for cat in cats])
            if all_missing:
                return f"Good progress! Prioritize examples for: {', '.join(all_missing[:3])}"
            return "Good progress! Continue adding quality examples with detailed reasoning."
        elif count < 100:
            return "Almost there! Focus on quality over quantity for remaining examples."
        else:
            return "First 100 complete! Continue adding examples for edge cases."
```

---

# HERITAGE AND SAFARI EXAMPLE PATTERNS

## Heritage Market Pattern Examples

**Question:** "What if I don't look African enough when I visit Ghana?"

**Pattern:** Biracial/mixed heritage identity concern disguised as appearance question

**Contrastive Reasoning:** The "enough" phrasing is diagnostic -- it signals internal identity measurement rather than external judgment concern. Pure appearance questions ask "will I stand out" while identity questions ask "will I belong." The underlying concern is acceptance despite mixed heritage.

---

**Question:** "Can my white wife come on the ancestry tour?"

**Pattern:** Partner inclusion question with potential underlying concern about experience impact

**Contrastive Reasoning:** Could be simple logistics OR deeper concern about how partner's presence affects the heritage experience. Check for follow-up signals. Direct "can they come" is usually logistics; "would it be weird" or "will it change the experience" suggests emotional complexity.

---

## Safari Market Pattern Examples

**Question:** "Is a Botswana safari worth the money compared to Kenya?"

**Pattern:** Value comparison, not budget constraint

**Contrastive Reasoning:** "Worth the money" asks about value proposition, not affordability. Budget_concern would use phrases like "can I afford" or "cheaper options." This customer has budget capacity and wants justification for premium pricing. Response should focus on unique Botswana experiences, not price reduction options.

---

**Question:** "I'm 68 and worried about keeping up on safari drives"

**Pattern:** Physical capability concern with potential underlying anxiety about belonging

**Contrastive Reasoning:** Age-related questions often mask deeper concerns about being "too old" for adventure experiences. Response should address practical accommodations (vehicle comfort, pace flexibility) while affirming that safari is designed for all ages and physical capabilities.

---

# INTEGRATION WITH HUMAN REVIEW SYSTEM

The Learning Loop receives inputs from the Human Review System (Document 06):

1. **Review submission** triggers `add_example()` with teaching_value from reviewer
2. **Teaching value rating** (1-5) is captured and stored for retrieval boost
3. **Contrastive reasoning** becomes the core learning content
4. **Market segment** is captured to enable market-specific retrieval
5. **Misinterpretation patterns** feed into system improvement recommendations

See **07A_LEARNING_LOOP_ENHANCEMENTS** for detailed specifications on:
- Teaching value retrieval boost implementation
- Engagement signal tracking
- Correction detection (post-launch)

---

# VERIFICATION CHECKLIST

Before relying on the learning loop:

- [ ] Weaviate schema created with FewShotExample collection
- [ ] PostgreSQL few_shot_library table has all required fields including market_segment
- [ ] Add_example function creates both PostgreSQL and Weaviate records
- [ ] Retrieve_examples successfully finds similar questions
- [ ] Teaching value boost working (07A implementation)
- [ ] Examples are properly formatted for prompt inclusion
- [ ] Calibration tracking recording predictions and outcomes
- [ ] First-100 progress tracking implemented
- [ ] Learning impact metrics collecting data
- [ ] Contrastive reasoning is being captured in reviews
- [ ] Teaching value scoring working correctly
- [ ] Category coverage is monitored (both markets)
- [ ] High-value examples are being prioritized for retrieval
- [ ] Heritage and safari examples balanced

---

# NEXT DOCUMENT

Proceed to **07A_LEARNING_LOOP_ENHANCEMENTS.md** for detailed enhancement specifications.

Proceed to **08_CONTENT_PRODUCTION.md** for the WriterAgent and content generation system.
