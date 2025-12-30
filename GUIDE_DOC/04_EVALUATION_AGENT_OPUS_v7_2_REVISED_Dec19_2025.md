# Heritage Africa Content Intelligence System
# 04: EVALUATION AGENT
## Version 7.2 **OPUS** | December 19, 2025
## **UPDATED: Added Redis Dependency Declaration**

---

# DOCUMENT CONTROL

| Field | Value |
|-------|-------|
| Version | 7.2 |
| Previous | 7.1 (December 19, 2025) |
| Updated | December 19, 2025 |
| Status | Production Ready |
| Changes | Added Document 22 (Redis) to dependency declarations |

---

# DECEMBER 18 UPDATE: CUSTOMER-AWARE COMPLEXITY ASSESSMENT

## What Changed

The `_assess_complexity()` method now accepts and uses `customer_context` to make smarter decisions about effort level. This aligns with Document 03 v5.0.

**Key Changes:**

1. **Method signature updated:**
   ```python
   # Before (v6.0)
   def _assess_complexity(self, question_text, conversation_history) -> float:
   
   # After (v7.0)
   def _assess_complexity(self, question_text, customer_context, conversation_history) -> float:
   ```

2. **`analyze()` method now passes customer_context:**
   ```python
   complexity_score = self._assess_complexity(
       question_text, 
       customer_context,  # NEW
       conversation_history
   )
   ```

3. **New customer-based complexity factors:**
   - High-value customer (LTV > $10K): +0.1
   - Past anxiety/concerns documented: +0.15
   - Special requirements: +0.1
   - First-time Africa traveler: +0.1

---

# DOCUMENT PURPOSE

This document provides the complete specification and implementation for the EvaluationAgent--the component responsible for analyzing incoming questions and customer messages to produce weighted interpretation distributions.

The EvaluationAgent is the analytical foundation of the entire system. It determines how we understand what customers actually mean, which directly influences every downstream component.

This document includes:
- Complete system prompt with all improvements
- Full Python implementation
- **Customer-Aware Complexity Assessment Algorithm** (determines effort escalation)
- Few-Shot Retrieval with Quality Thresholds (ensures example quality)
- Related Searches data extraction from Weaviate results
- Output parsing and validation
- Testing procedures

---

# ARCHITECTURE: ENRICHED RETRIEVAL

## How Related Searches Data Flows

```
                    BATCH PROCESS (Before Launch)
                    =============================
                    
DataForSEO Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢--Âº Database Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢--Âº RelatedSearchAnalyzer Ã¢â€â‚¬Ã¢â€â‚¬Ã¢â€â‚¬Ã¢--Âº Enriched Database
              (raw PAAs    (Robert processes        (analysis results
               + Related    existing Related         stored with
               Searches)    Searches)                each PAA)
                                    Ã¢â€â€š
                                    Ã¢--Â¼
                              Weaviate Index
                              (PAA embeddings +
                               Related Searches
                               enrichment)

                    LIVE PROCESS (Customer Interaction)
                    ====================================

Customer Question
        Ã¢â€â€š
        Ã¢--Â¼
EvaluationAgent
        Ã¢â€â€š
        Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬Ã¢--Âº CustomerProfileService (Document 27)
        Ã¢â€â€š           Ã¢â€â€š
        Ã¢â€â€š           Ã¢--Â¼
        Ã¢â€â€š    customer_context (used for complexity assessment)
        Ã¢â€â€š
        Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬Ã¢--Âº Weaviate.retrieve_similar()
        Ã¢â€â€š           Ã¢â€â€š
        Ã¢â€â€š           Ã¢--Â¼
        Ã¢â€â€š    Similar PAAs with Related Searches data
        Ã¢â€â€š
        Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬Ã¢--Âº _assess_complexity(question, customer_context, history)
        Ã¢â€â€š           Ã¢â€â€š
        Ã¢â€â€š           Ã¢--Â¼
        Ã¢â€â€š    effort_level: "medium" or "high"
        Ã¢â€â€š
        Ã¢â€Å“Ã¢â€â‚¬Ã¢â€â‚¬Ã¢--Âº Claude Analysis (with effort level set appropriately)
        Ã¢â€â€š
        Ã¢--Â¼
Weighted Interpretation Distribution + Related Searches Data
```

---

# DATA STRUCTURES

```python
from dataclasses import dataclass
from typing import List, Dict, Any, Optional

@dataclass
class EvaluationResult:
    """Complete output from EvaluationAgent analysis."""
    question_text: str
    channel: Optional[str]
    interpretations: List[Dict[str, Any]]  # Weighted interpretations
    meta_analysis: Dict[str, Any]
    routing_decision: str
    complexity_score: float
    effort_level: str  # "medium" or "high"
    related_searches_data: Optional[Dict[str, Any]]  # From Weaviate enrichment
    customer_context_used: bool  # NEW: Whether customer context affected scoring
```

---

# COMPLETE IMPLEMENTATION

```python
# services/evaluation_agent.py

import json
import logging
from typing import Dict, Any, List, Optional
from dataclasses import asdict

from services.claude_client import ClaudeClient
from services.weaviate_client import WeaviateClient

logger = logging.getLogger(__name__)


class EvaluationAgent:
    """
    Analyzes customer questions to produce multi-interpretation distributions.
    
    Version 7.0 Updates:
    - Customer context now factors into complexity assessment
    - High-value customers and those with past concerns trigger higher effort
    - First-time Africa travelers get extra consideration
    
    Related Searches integration is via enriched Weaviate retrieval:
    - Similar PAAs retrieved from Weaviate already contain Related Searches enrichment
    - No real-time service calls to InterpretationFeedbackService
    - Analysis was done in batch by RelatedSearchAnalyzer
    """
    
    # Complexity threshold for effort escalation
    COMPLEXITY_THRESHOLD = 0.7
    
    # Customer-based thresholds
    HIGH_VALUE_THRESHOLD = 10000  # $10,000 lifetime value
    
    def __init__(
        self,
        claude_client: ClaudeClient,
        weaviate_client: WeaviateClient
    ):
        self.claude = claude_client
        self.weaviate = weaviate_client
    
    async def analyze(
        self,
        question_text: str,
        channel: Optional[str] = None,
        customer_context: Optional[Dict[str, Any]] = None,
        conversation_history: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        Analyze a question and produce interpretation distribution.
        
        Args:
            question_text: The customer's question
            channel: Source channel (whatsapp, web, email, etc.)
            customer_context: UnifiedCustomerProfile dict from CustomerProfileService (Document 27)
                              N8N passes: $node['Get Customer Profile'].json.data.profile
                              Contains fields: total_lifetime_value, identified_concerns,
                              special_requirements, destinations_visited, etc.
            conversation_history: Previous messages in this conversation
        
        Returns:
            Complete analysis with interpretations, routing, and Related Searches data
        """
        
        # Step 1: Assess complexity for effort level
        # NOW INCLUDES CUSTOMER CONTEXT (v7.0 change)
        complexity_score = self._assess_complexity(
            question_text, 
            customer_context,  # NEW in v7.0
            conversation_history
        )
        effort_level = "high" if complexity_score > self.COMPLEXITY_THRESHOLD else "medium"
        
        logger.info(
            f"Complexity assessment: score={complexity_score:.2f}, effort={effort_level}",
            extra={
                "has_customer_context": customer_context is not None,
                "customer_ltv": customer_context.get('total_lifetime_value', 0) if customer_context else 0
            }
        )
        
        # Step 2: Retrieve few-shot examples WITH Related Searches enrichment
        few_shot_results = await self._retrieve_enriched_examples(question_text)
        few_shot_examples = few_shot_results["examples"]
        related_searches_data = few_shot_results["related_searches_data"]
        
        # Step 3: Build prompt and call Claude
        system_prompt = self._build_system_prompt(few_shot_examples)
        user_message = self._build_user_message(
            question_text, channel, customer_context, conversation_history
        )
        
        response = self.claude.call(
            agent_name="evaluation_agent",
            system_prompt=system_prompt,
            user_message=user_message,
            effort=effort_level,
            temperature=0.3
        )
        
        if not response["success"]:
            return self._handle_error(response)
        
        # Step 4: Parse analysis
        analysis = json.loads(response["response_text"])
        
        # Step 5: Include Related Searches data in output
        if related_searches_data:
            analysis["related_searches_data"] = asdict(related_searches_data)
        
        # Step 6: Add metadata and determine routing
        analysis["complexity_score"] = complexity_score
        analysis["effort_level"] = effort_level
        analysis["customer_context_used"] = customer_context is not None
        analysis["routing_decision"] = self._determine_routing(analysis)
        
        return analysis
    
    # =========================================================================
    # COMPLEXITY ASSESSMENT - UPDATED v7.0
    # =========================================================================
    
    def _assess_complexity(
        self,
        question_text: str,
        customer_context: Optional[Dict[str, Any]],  # NEW in v7.0
        conversation_history: Optional[List[Dict[str, str]]]
    ) -> float:
        """
        Assess question complexity for effort level determination.
        
        Combines question-based factors with customer-based factors (v7.0)
        for smarter effort allocation.
        
        Returns:
            Score 0.0-1.0. Scores > 0.7 trigger high effort.
        """
        score = 0.3  # Base score for any question
        text_lower = question_text.lower()
        
        # =========================================
        # QUESTION-BASED FACTORS
        # =========================================
        
        # Multiple questions or compound queries
        if question_text.count('?') > 1 or ' and ' in text_lower:
            score += 0.2
        
        # Identity/belonging signals (deep psychological complexity)
        identity_signals = [
            'enough', 'belong', 'accept', 'identity', 'who i am', 
            'real african', 'african enough', 'fit in'
        ]
        if any(signal in text_lower for signal in identity_signals):
            score += 0.3
        
        # Family/relationship dynamics
        family_signals = [
            'husband', 'wife', 'partner', 'spouse', 'family', 
            'parents', 'kids', 'children', 'mother', 'father'
        ]
        if any(signal in text_lower for signal in family_signals):
            score += 0.15
        
        # Safety with emotional undertones
        if 'safe' in text_lower:
            emotional_modifiers = ['feel', 'really', 'actually', 'worried', 'concerned']
            if any(modifier in text_lower for modifier in emotional_modifiers):
                score += 0.2
        
        # Price with justification signals
        price_signals = ['worth', 'justify', 'expensive', 'afford', 'spend']
        if any(signal in text_lower for signal in price_signals):
            score += 0.15
        
        # Vague or open-ended
        vague_signals = ['what should', 'how do i', 'is it okay', 'would you recommend']
        if any(signal in text_lower for signal in vague_signals):
            score += 0.1
        
        # Emotional complexity markers
        emotional_markers = [
            'feel', 'worried', 'afraid', 'nervous', 'excited',
            'judge', 'welcome', 'ready'
        ]
        for marker in emotional_markers:
            if marker in text_lower:
                score += 0.05  # Small increment per marker
        
        # Conversation history adds complexity
        if conversation_history and len(conversation_history) > 3:
            score += 0.1
        
        # =========================================
        # CUSTOMER-BASED FACTORS (NEW in v7.0)
        # =========================================
        
        if customer_context:
            # High-value customer deserves extra care
            lifetime_value = customer_context.get('total_lifetime_value', 0)
            if lifetime_value > self.HIGH_VALUE_THRESHOLD:
                score += 0.1
                logger.debug(f"High-value customer (+0.1): LTV=${lifetime_value:,.0f}")
            
            # Customer has shown concerns/anxiety in past interactions
            identified_concerns = customer_context.get('identified_concerns', [])
            if identified_concerns:
                anxiety_indicators = [
                    'anxious', 'worried', 'nervous', 'concerned', 
                    'scared', 'uncertain', 'hesitant', 'afraid'
                ]
                concerns_text = ' '.join(str(c).lower() for c in identified_concerns)
                if any(indicator in concerns_text for indicator in anxiety_indicators):
                    score += 0.15
                    logger.debug(f"Past anxiety detected (+0.15): {identified_concerns}")
            
            # Special requirements add complexity to every interaction
            special_requirements = customer_context.get('special_requirements', [])
            if special_requirements:
                score += 0.1
                logger.debug(f"Special requirements (+0.1): {special_requirements}")
            
            # First-time Africa traveler may need more thorough interpretation
            destinations_visited = customer_context.get('destinations_visited', [])
            if not destinations_visited:
                score += 0.1
                logger.debug("First-time Africa traveler (+0.1)")
        
        final_score = min(score, 1.0)
        
        logger.debug(
            f"Complexity score breakdown: base=0.3, final={final_score:.2f}, "
            f"question_factors={score - 0.3:.2f}"
        )
        
        return final_score
    
    # =========================================================================
    # REMAINING METHODS (unchanged from v6.0)
    # =========================================================================
    
    async def _retrieve_enriched_examples(
        self,
        question_text: str,
        limit: int = 5
    ) -> Dict[str, Any]:
        """
        Retrieve similar PAAs from Weaviate WITH Related Searches enrichment.
        
        The Related Searches data was pre-computed by RelatedSearchAnalyzer
        and is already attached to each PAA in the Weaviate index.
        """
        results = await self.weaviate.retrieve_similar(
            query=question_text,
            limit=limit,
            include_enrichment=True
        )
        
        examples = []
        all_interpretation_signals = []
        all_journey_stages = []
        all_anticipated = []
        
        for result in results:
            examples.append({
                "question": result["question"],
                "answer": result.get("approved_answer"),
                "interpretations": result.get("interpretations", []),
                "similarity": result["similarity"]
            })
            
            # Collect Related Searches enrichment data
            if result.get("related_searches_enrichment"):
                enrichment = result["related_searches_enrichment"]
                all_interpretation_signals.extend(
                    enrichment.get("interpretation_signals", [])
                )
                all_journey_stages.extend(
                    enrichment.get("journey_stages", [])
                )
                all_anticipated.extend(
                    enrichment.get("anticipated_questions", [])
                )
        
        # Aggregate Related Searches data
        related_searches_data = None
        if all_interpretation_signals or all_journey_stages or all_anticipated:
            related_searches_data = self._aggregate_related_searches(
                all_interpretation_signals,
                all_journey_stages,
                all_anticipated
            )
        
        return {
            "examples": examples,
            "related_searches_data": related_searches_data
        }
    
    def _determine_routing(self, analysis: Dict[str, Any]) -> str:
        """Determine if question can be auto-processed or needs review."""
        primary_conf = analysis.get("meta_analysis", {}).get("primary_confidence", 0)
        conf_gap = analysis.get("meta_analysis", {}).get("confidence_gap", 0)
        
        if primary_conf >= 0.95:
            return "auto_process"
        elif primary_conf >= 0.80 and conf_gap >= 0.30:
            return "auto_process"
        else:
            return "needs_review"
    
    def _build_system_prompt(self, few_shot_examples: List[Dict]) -> str:
        """Build system prompt with few-shot examples."""
        # [Full system prompt implementation - see v6.0]
        pass
    
    def _build_user_message(
        self,
        question_text: str,
        channel: Optional[str],
        customer_context: Optional[Dict[str, Any]],
        conversation_history: Optional[List[Dict[str, str]]]
    ) -> str:
        """Build user message with context."""
        # [Full user message implementation - see v6.0]
        pass
    
    def _handle_error(self, response: Dict) -> Dict[str, Any]:
        """Handle API error with graceful fallback."""
        logger.error(f"EvaluationAgent API error: {response.get('error')}")
        return {
            "success": False,
            "error": response.get("error"),
            "routing_decision": "needs_review",
            "complexity_score": 0.5,
            "effort_level": "medium"
        }
```

---

# COMPLEXITY TEST CASES

Use these test cases to verify the complexity assessment works correctly:

```python
# tests/test_complexity_assessment.py

import pytest
from services.evaluation_agent import EvaluationAgent

COMPLEXITY_TEST_CASES = [
    # Question-only cases (no customer context)
    {
        "question": "What vaccinations do I need?",
        "customer_context": None,
        "expected_effort": "medium",
        "reason": "Simple factual question"
    },
    {
        "question": "Am I African enough to take this trip?",
        "customer_context": None,
        "expected_effort": "high",
        "reason": "Identity/belonging signal"
    },
    {
        "question": "Is it safe for my family?",
        "customer_context": None,
        "expected_effort": "medium",  # 0.3 + 0.2 + 0.15 = 0.65
        "reason": "Safety + family but no customer context"
    },
    
    # Customer context cases
    {
        "question": "Is it safe for my family?",
        "customer_context": {
            "total_lifetime_value": 15000,
            "identified_concerns": ["worried about elderly mother traveling"],
            "destinations_visited": []
        },
        "expected_effort": "high",  # 0.3 + 0.2 + 0.15 + 0.1 + 0.15 + 0.1 = 1.0
        "reason": "Safety + family + high-value + past concerns + first-timer"
    },
    {
        "question": "What should I pack?",
        "customer_context": {
            "total_lifetime_value": 2000,
            "identified_concerns": [],
            "destinations_visited": ["Ghana", "Kenya"]
        },
        "expected_effort": "medium",  # 0.3 + 0.1 = 0.4
        "reason": "Simple question, returning customer"
    },
    {
        "question": "What should I pack?",
        "customer_context": {
            "total_lifetime_value": 0,
            "identified_concerns": ["nervous about first international trip"],
            "destinations_visited": []
        },
        "expected_effort": "medium",  # 0.3 + 0.1 + 0.15 + 0.1 = 0.65
        "reason": "Simple question but anxious first-timer (close to threshold)"
    },
    {
        "question": "How do I convince my husband this is worth it?",
        "customer_context": {
            "total_lifetime_value": 12000,
            "identified_concerns": [],
            "destinations_visited": ["Tanzania"]
        },
        "expected_effort": "high",  # 0.3 + 0.1 + 0.15 + 0.15 + 0.1 = 0.8
        "reason": "Vague + family + price justification + high-value"
    }
]

class TestComplexityAssessment:
    
    @pytest.fixture
    def agent(self, mock_claude_client, mock_weaviate_client):
        return EvaluationAgent(mock_claude_client, mock_weaviate_client)
    
    @pytest.mark.parametrize("test_case", COMPLEXITY_TEST_CASES)
    def test_complexity_assessment(self, agent, test_case):
        score = agent._assess_complexity(
            test_case["question"],
            test_case["customer_context"],
            None  # conversation_history
        )
        
        actual_effort = "high" if score > 0.7 else "medium"
        
        assert actual_effort == test_case["expected_effort"], (
            f"Failed: {test_case['question'][:40]}...\n"
            f"Score: {score:.2f}, Expected: {test_case['expected_effort']}, "
            f"Got: {actual_effort}\n"
            f"Reason: {test_case['reason']}"
        )
```

---

# VERIFICATION CHECKLIST

```
COMPLEXITY ASSESSMENT (v7.0)
[ ] _assess_complexity accepts customer_context parameter
[ ] High-value customer detection works (LTV > $10,000)
[ ] Past concerns/anxiety detection works
[ ] Special requirements detection works
[ ] First-time traveler detection works
[ ] All test cases pass
[ ] Logging shows complexity breakdown

INTEGRATION
[ ] analyze() passes customer_context to _assess_complexity
[ ] CustomerProfileService provides required fields
[ ] N8N workflow passes customer_context from profile service

FEW-SHOT RETRIEVAL
[ ] Weaviate client retrieves enriched examples
[ ] Quality threshold (0.75) filters low-quality matches
[ ] Fallback to static examples when needed

OUTPUT
[ ] JSON output includes complexity_score
[ ] JSON output includes effort_level
[ ] JSON output includes customer_context_used flag
[ ] routing_decision correctly set
```

---

# DEPENDENCIES

**This document requires:**
- Document 03 v5.0: Model allocation with customer-aware effort strategy
- Document 22 (Redis Setup): Conversation history retrieval via SessionManager
- Document 27: CustomerProfileService providing profile data
- Document 04B: Related Searches integration (enriched Weaviate)

**This document is required by:**
- Document 05: TravelAdvisorAgent (receives evaluation results)
- Document 10/10A: N8N workflows (orchestrates the flow)

---

*Document created: December 3, 2025*
*Document updated: December 19, 2025*
*Version: 7.2*
*Change: Added Document 22 (Redis) to dependency declarations*
