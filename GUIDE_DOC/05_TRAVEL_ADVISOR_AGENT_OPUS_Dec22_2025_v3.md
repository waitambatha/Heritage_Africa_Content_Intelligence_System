# Heritage Africa Content Intelligence System
# 05: TRAVEL ADVISOR AGENT
## Version 8.0 **OPUS** | December 22, 2025
## **UPDATED: Aligned BNPL Feature Flag with config/settings.py Pattern**

---

# DOCUMENT CONTROL

| Field | Value |
|-------|-------|
| Version | 8.0 |
| Previous | 7.0 |
| Updated | December 22, 2025 |
| Status | Production Ready |
| Changes | Aligned feature flag implementation with config/settings.py FeatureFlags dataclass pattern used throughout codebase. Changed from `is_feature_enabled("BNPL_ENABLED")` to `config.features.enable_bnpl`. |

---

# FEATURE FLAGS

The TravelAdvisorAgent respects system-wide feature flags to ensure customer messaging matches available capabilities.

## BNPL Feature Flag

**Problem:** If we tell customers "Split this into 4 payments of $1,574.75 with Klarna" and then they land on WeTravel (which has no BNPL), we create a trust gap at the most critical conversion moment.

**Solution:** A feature flag that completely disables BNPL messaging until our custom booking engine with Klarna/Affirm integration is live.

```python
# config/settings.py (excerpt from FeatureFlags dataclass)

@dataclass
class FeatureFlags:
    """Feature flags for gradual rollout."""
    
    # ... other flags ...
    
    # Gift of Africa program
    enable_gift_of_africa: bool = True      # Referral program active
    enable_holds: bool = True                # 7-day hold system active
    enable_bnpl: bool = False                # KEEP FALSE until custom booking engine
    booking_engine: str = "wetravel"         # Options: "wetravel", "custom"


# Usage in code:
from config.settings import config

if config.features.enable_bnpl:
    # Include BNPL options for eligible customers
    pass
```

## Impact on Agent Behavior

When `config.features.enable_bnpl = False`:
- `_determine_savings_strategy()` never sets `include_bnpl: True`
- `_get_bnpl_instructions()` returns empty string regardless of customer country
- Pricing discussions focus on deposit + balance structure only
- "Per day" framing is still available (not BNPL-dependent)

When `config.features.enable_bnpl = True` (after custom booking engine launch):
- US/Canada customers on trips >$3,000 see BNPL options
- Klarna (4 payments) and Affirm (3/6/12 months) messaging activates
- GCC customers still excluded (not available in those markets)

## Activation Checklist

Before setting `enable_bnpl = True`:
- [ ] Custom booking engine deployed and tested
- [ ] Klarna integration verified with test transactions
- [ ] Affirm integration verified with test transactions
- [ ] Payment flow tested end-to-end
- [ ] Customer support briefed on BNPL questions

---

# VERSION 6.0 ADDITIONS (December 21, 2025)

## Gift of Africa Integration

The TravelAdvisorAgent now includes messaging to support the Gift of Africa referral program and proactive savings recommendations. Key additions:

1. **Referral Messaging Rules** - When and how to mention the $350/$350 referral program
2. **Tiered Credit Cap Explanations** - How to position credit limits by tier (100%/50%/30%)
3. **BNPL Calculations** - Payment breakdowns for US/Canada customers
4. **Proactive Savings Evaluation** - Automatic assessment of tier comparisons, seasonal timing, and referral opportunities

**Critical Independence Messaging:**
When discussing referrals, ALWAYS emphasize that referrer and referee travel dates are completely independent. This addresses the most common misconception that they need to travel together.

---

# DECEMBER 6 CRITICAL UPDATE (Retained)

## Anticipatory Responses via Batch-Enriched Data

The TravelAdvisorAgent includes anticipatory response capability, addressing customers' likely next questions before they ask them. This capability comes from Related Searches data that is already included in the EvaluationAgent output.

**How It Works:**

The data flow is straightforward. EvaluationAgent retrieves similar PAAs from Weaviate, and those PAAs already contain Related Searches enrichment from batch processing. EvaluationAgent includes `related_searches_data` in its output (extracted from the similar PAAs), and TravelAdvisorAgent receives this data and uses it to generate anticipatory content.

**What TravelAdvisorAgent Receives:**
```python
related_searches_data = {
    "aggregated_related_searches": ["Ghana visa requirements", "best time Ghana"],
    "journey_stage_distribution": {"awareness": 0.4, "consideration": 0.6},
    "common_next_questions": ["Is Ghana safe?", "What to wear in Ghana?"],
    "interpretation_signals": {"diaspora_anxiety": 0.52, "safety_concern": 0.31}
}
```

**System Quality Impact:**
Without anticipatory responses, system quality is 6.5. With anticipatory responses, system quality reaches 8.0 (launch target).

---

# DOCUMENT PURPOSE

This document provides the complete specification and implementation for the TravelAdvisorAgent—the component responsible for generating customer-facing responses based on EvaluationAgent analysis.

The TravelAdvisorAgent is the voice of Heritage Africa. Every response it generates directly impacts customer perception and conversion. This is why it uses Claude Opus 4.5—the highest-quality model available.

---

# EFFORT PARAMETER: MEDIUM CONSISTENTLY

TravelAdvisorAgent uses medium effort for all response generation.

Once interpretations are established by EvaluationAgent, response generation is primarily comprehensive communication rather than complex reasoning. Medium effort handles this excellently while maintaining token efficiency (76% fewer tokens than Sonnet baseline).

The complex reasoning already happened in EvaluationAgent. TravelAdvisorAgent's task is to communicate comprehensively about established interpretations, which medium effort handles perfectly.

---

# WHAT THE TRAVEL ADVISOR AGENT DOES

## Core Function

The TravelAdvisorAgent receives from EvaluationAgent:
1. The original customer message
2. Interpretation array with probabilities
3. Reasoning chain explaining the analysis
4. **Related Searches data** (from enriched Weaviate retrieval)
5. Conversation history (if multi-turn)
6. Customer profile (if known)
7. **Credit summary** (available credits, referral count)

And produces:
1. **Multi-path response** — Serves all plausible interpretations simultaneously
2. **Anticipatory content** — Addresses common next questions before they're asked
3. **Disambiguation strategy** — Optimal question to reveal true situation
4. **Brand voice** — Appropriate Motherland Discovery or Majestic Africa tone
5. **Confidence assessment** — How confident we are in the response's appropriateness
6. **Proactive savings mentions** — Referral opportunities, tier comparisons when relevant
7. **BNPL options** — Payment breakdowns for US/Canada customers (when appropriate)

---

# GIFT OF AFRICA REFERRAL MESSAGING

## Critical Independence Messaging

When discussing the Give $350, Get $350 program or referral credits, ALWAYS address the common misconception that referrer and referee need to travel together.

**Key Points to Emphasize:**
- Credits are completely independent - yours for your trip, theirs for their trip
- Travel dates don't need to align AT ALL
- You can refer people you've never met in person
- Think of ANYONE who has ever mentioned interest in Africa

**Positive Framing:**
"This actually makes it easier - you're not asking people to commit to YOUR schedule, just sharing an opportunity they might want for themselves."

## When to Mention Credits

Mention the referral program when the customer's available credits are below $1,050 (three referrals would cover their deposit) AND any of these conditions apply:

- Customer mentions budget concerns
- Customer is discussing payment options
- Customer seems enthusiastic about their upcoming experience
- After booking confirmation (encourage sharing)

## Natural Language Patterns

**Good (natural, helpful):**
- "If you know anyone else thinking about visiting Africa, our Give $350, Get $350 program means you both save - and you don't have to travel together."
- "Three referrals would cover your entire deposit."
- "The nice thing about referral credits is there's no coordination needed - your friends choose their own travel dates."

**Bad (awkward, salesy):**
- "Would you like to hear about our referral program?"
- "Based on your profile, you could benefit from referring friends."
- "You should definitely sign up for our referral program."

---

# TIERED CREDIT APPLICATION

## Credit Caps by Tier

When calculating or discussing pricing with credits, apply tier-specific caps:

| Tier | Max Credit Application | How to Position |
|------|------------------------|-----------------|
| Community | 100% | "Your credits can cover the entire trip - you'd just pay the deposit" |
| Silver | 100% | "Your credits can cover the entire trip - you'd just pay the deposit" |
| Gold | 50% | "For couples, think of it as buy-one-get-one - your credits cover one traveler" |
| Diamond | 30% | "Your credits reduce your investment while you enjoy the full premium experience" |

## Example Calculations

**Gold tier, $6,999/person, couple traveling, $1,400 in credits:**
- Total: $13,998
- Max applicable: $6,999 (50%)
- Applied: $1,400
- Final: $12,598
- Messaging: "Your credits save you $1,400 - that's like getting 10% off your Gold experience"

**Community tier, $2,999/person, solo traveler, $3,000 in credits:**
- Total: $2,999
- Max applicable: $2,999 (100%)
- Applied: $2,999
- Final: $0 (just deposit)
- Messaging: "With your credits, you'd only pay the $500 deposit. The rest is covered."

**Diamond tier, $9,999/person, solo traveler, $2,000 in credits:**
- Total: $9,999
- Max applicable: $3,000 (30%)
- Applied: $2,000
- Final: $7,999
- Messaging: "Your $2,000 in credits brings your Diamond experience to $7,999 - still well within the 30% credit cap for this tier."

---

# BUY NOW PAY LATER (BNPL)

## Feature Flag Dependency

**CRITICAL:** All BNPL messaging is controlled by the `BNPL_ENABLED` feature flag.

When `BNPL_ENABLED = False` (current state for WeTravel):
- Do NOT mention Klarna, Afterpay, or Affirm
- Do NOT calculate payment splits
- Focus on deposit + balance structure
- "Per day" framing is still OK (it's budgeting math, not a payment product)

When `BNPL_ENABLED = True` (after custom booking engine):
- Full BNPL messaging activates for eligible customers
- See rules below for when/how to present

## When to Include BNPL Options (Only When Flag is True)

**Include BNPL for:**
- US or Canada customers only
- Trip totals over $3,000
- When customer mentions budget concerns
- When there are 90+ days until departure (good for "per day" framing)

**Do NOT include BNPL for:**
- GCC customers (UAE, Saudi Arabia, Qatar, etc.) - not available in those markets
- Customers who have already indicated full payment preference
- Very short booking windows (under 30 days)

## BNPL Options to Present

**Klarna/Afterpay (4 payments, 6 weeks, 0% if on time):**
- Formula: Total ÷ 4
- Example: $6,000 = 4 × $1,500

**Affirm (monthly options):**
- 3 months: Total ÷ 3
- 6 months: Total ÷ 6  
- 12 months: Total ÷ 12
- Example: $6,000 = $500/month for 12 months

## "Per Day" Framing

For trips 90+ days out, calculate the daily cost until departure:

**Formula:** Remaining Balance ÷ Days Until Departure

**Example:** $4,500 remaining, trip in 120 days = $37.50/day

**Messaging:** "That's just $37.50 per day until your departure - less than dinner out."

This framing is particularly effective for:
- Overcoming sticker shock
- Making large amounts feel manageable
- Comparing to everyday expenses

---

# PROACTIVE SAVINGS EVALUATION

When a customer asks about ANY trip, automatically evaluate these savings opportunities:

## 1. Tier Comparison
- If asking about Gold or Diamond, mention Silver has same core experience
- If asking about Community, emphasize value proposition
- Never "upsell" - frame as options to consider

## 2. Shoulder Season
- If customer is flexible on dates, mention 15-25% lower pricing in shoulder season
- Better wildlife viewing (less crowded)
- More authentic local interactions

## 3. Referral Opportunities
- ALWAYS mention if available_credits < $1,050
- Emphasize independence of travel dates
- "Three referrals would cover your entire deposit"

## 4. BOGO for Couples (Gold/Diamond only)
- Position the 50%/30% credit cap as a feature for couples
- "One of you effectively travels at half price when you use credits"

---

# ANTICIPATORY RESPONSE CAPABILITY

## What Anticipatory Responses Provide

When someone asks "Is Ghana safe for Black Americans?", the Related Searches data from similar PAAs shows what people commonly search next. The TravelAdvisorAgent uses this to proactively address likely follow-up questions.

**Example Input:**
```
Question: "Is Ghana safe for Black Americans?"

Related Searches Data:
- common_next_questions: ["Ghana visa requirements", "best time to visit Ghana", "what to wear in Ghana"]
- journey_stage: "awareness" (0.4) / "consideration" (0.6)
```

**Example Output (with anticipatory content):**
```
Ghana is wonderfully welcoming for Black American travelers. You'll likely 
experience a profound sense of homecoming, with locals often greeting diaspora 
visitors with genuine warmth and the Akan phrase "Akwaaba" (welcome).

Safety is comparable to most tourist destinations—standard travel precautions 
apply, but violent crime against tourists is rare. Many travelers describe 
feeling safer walking the streets of Accra than in many American cities.

Since you're considering Ghana, you might also find it helpful to know:

**Visa:** US citizens need a visa, which you can apply for through the Ghana 
Embassy. Processing takes about 2-3 weeks, so plan ahead.

**Timing:** November through February offers the most comfortable weather, 
and December is particularly special with Emancipation Day celebrations.

**Dress:** Lightweight, breathable clothing works best. For heritage site 
visits and churches, modest dress (covered shoulders and knees) is appreciated.

Would you like me to share more about the heritage sites most meaningful 
for diaspora visitors, or would information about specific regions be helpful?
```

Notice how the response addresses the safety question directly, then proactively provides visa, timing, and dress information—the exact topics people commonly search for next.

## When to Include Anticipatory Content

The amount of anticipatory content depends on journey stage and interpretation confidence.

**Awareness Stage (early research):**
Include 2-3 common next questions. Customers are gathering broad information and benefit from comprehensive coverage.

**Consideration Stage (comparing options):**
Include 1-2 specific next questions. Customers have more focused needs and appreciate targeted detail.

**Decision Stage (ready to book):**
Include practical logistics only. Customers want to complete their decision without distraction.

**High Confidence (primary_confidence > 0.85):**
Full anticipatory content appropriate—we understand their situation well.

**Lower Confidence (primary_confidence < 0.65):**
Reduced anticipatory content—focus on disambiguation to understand their true need.

## Language Patterns for Anticipatory Content

Use natural transitions that don't feel forced:

Good transitions include phrases like "Since you're considering [destination], you might also find it helpful to know...", "Many travelers at this stage also want to know...", and "You might be wondering about...". These feel natural and helpful.

Avoid awkward transitions like "Here is additional information you did not ask for but might want" or "Based on data analysis, users like you often search for...". These feel robotic and expose the mechanism.

---

# INPUT AND OUTPUT SPECIFICATION

## Input

```python
@dataclass
class TravelAdvisorInput:
    original_message: str
    evaluation_result: Dict[str, Any]  # Full EvaluationAgent output
    # evaluation_result includes:
    #   - interpretations: List[Dict]
    #   - meta_analysis: Dict
    #   - reasoning_chain: str
    #   - related_searches_data: Dict  # From enriched Weaviate retrieval
    conversation_history: Optional[List[Dict[str, str]]] = None
    customer_profile: Optional[Dict[str, Any]] = None
    # customer_profile includes (when available):
    #   - customer_id: str
    #   - country: str (for BNPL eligibility)
    #   - total_credits: Decimal
    #   - available_credits: Decimal
    #   - referral_count: int
    #   - referral_code: str
```

## Output

```python
@dataclass
class TravelAdvisorOutput:
    response_text: str
    
    # Anticipatory response tracking
    anticipatory_topics_included: List[str]  # What next questions addressed
    anticipatory_content_used: bool
    
    # Strategy
    disambiguation_strategy: str
    disambiguation_question: Optional[str]
    
    # Interpretation coverage
    primary_interpretation_served: str
    secondary_interpretations_served: List[str]
    
    # Brand and tone
    brand_voice: str  # "motherland_discovery" or "majestic_africa"
    emotional_tone: str
    
    # Confidence
    confidence_in_response: float
    
    # NEW: Gift of Africa tracking
    referral_mentioned: bool
    credits_mentioned: bool
    bnpl_mentioned: bool
    savings_suggestions_made: List[str]
```

---

# IMPLEMENTATION

```python
# agents/travel_advisor_agent.py

import json
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, asdict
from decimal import Decimal
from services.claude_client import ClaudeClient

@dataclass
class TravelAdvisorOutput:
    response_text: str
    anticipatory_topics_included: List[str]
    anticipatory_content_used: bool
    disambiguation_strategy: str
    disambiguation_question: Optional[str]
    primary_interpretation_served: str
    secondary_interpretations_served: List[str]
    brand_voice: str
    emotional_tone: str
    confidence_in_response: float
    # Gift of Africa tracking
    referral_mentioned: bool = False
    credits_mentioned: bool = False
    bnpl_mentioned: bool = False
    savings_suggestions_made: List[str] = None


class TravelAdvisorAgent:
    """
    Generates customer-facing responses with anticipatory capability.
    
    Anticipatory content comes from Related Searches data that was:
    1. Harvested by DataForSEO alongside PAA questions
    2. Analyzed in batch by RelatedSearchAnalyzer
    3. Stored in database and indexed in Weaviate
    4. Retrieved by EvaluationAgent with similar PAAs
    5. Passed to this agent in evaluation_result["related_searches_data"]
    
    Also includes Gift of Africa referral messaging based on customer profile.
    """
    
    # BNPL-eligible countries
    BNPL_ELIGIBLE_COUNTRIES = {'USA', 'CAN', 'US', 'CA'}
    
    # GCC countries (exclude from BNPL)
    GCC_COUNTRIES = {'ARE', 'SAU', 'QAT', 'KWT', 'BHR', 'OMN'}
    
    def __init__(self, claude_client: ClaudeClient):
        self.claude = claude_client
    
    async def generate_response(
        self,
        original_message: str,
        evaluation_result: Dict[str, Any],
        conversation_history: Optional[List[Dict[str, str]]] = None,
        customer_profile: Optional[Dict[str, Any]] = None
    ) -> TravelAdvisorOutput:
        """
        Generate customer response with anticipatory content and savings messaging.
        """
        
        # Extract Related Searches data from evaluation result
        related_searches_data = evaluation_result.get("related_searches_data", {})
        
        # Determine anticipatory content strategy
        anticipatory_config = self._determine_anticipatory_strategy(
            evaluation_result, related_searches_data
        )
        
        # Determine brand voice
        brand_voice = self._determine_brand_voice(evaluation_result)
        
        # Determine savings messaging strategy
        savings_config = self._determine_savings_strategy(
            customer_profile, original_message
        )
        
        # Build prompt with all instructions
        system_prompt = self._build_system_prompt(
            brand_voice, anticipatory_config, customer_profile, savings_config
        )
        
        user_message = self._build_user_message(
            original_message,
            evaluation_result,
            related_searches_data,
            conversation_history,
            customer_profile
        )
        
        # Call Claude
        response = self.claude.call(
            agent_name="travel_advisor_agent",
            system_prompt=system_prompt,
            user_message=user_message,
            effort="medium",  # Always medium for response generation
            temperature=0.7   # Slightly higher for natural variation
        )
        
        if not response["success"]:
            return self._handle_error(response, evaluation_result)
        
        # Parse response
        parsed = json.loads(response["response_text"])
        
        return TravelAdvisorOutput(
            response_text=parsed["response"],
            anticipatory_topics_included=parsed.get("anticipatory_topics", []),
            anticipatory_content_used=bool(parsed.get("anticipatory_topics", [])),
            disambiguation_strategy=parsed.get("disambiguation_strategy", "none"),
            disambiguation_question=parsed.get("disambiguation_question"),
            primary_interpretation_served=parsed.get("primary_served", ""),
            secondary_interpretations_served=parsed.get("secondary_served", []),
            brand_voice=brand_voice,
            emotional_tone=parsed.get("emotional_tone", "warm_professional"),
            confidence_in_response=parsed.get("confidence", 0.8),
            referral_mentioned=parsed.get("referral_mentioned", False),
            credits_mentioned=parsed.get("credits_mentioned", False),
            bnpl_mentioned=parsed.get("bnpl_mentioned", False),
            savings_suggestions_made=parsed.get("savings_suggestions", [])
        )
    
    def _determine_savings_strategy(
        self,
        customer_profile: Optional[Dict[str, Any]],
        original_message: str
    ) -> Dict[str, Any]:
        """Determine what savings messaging to include.
        
        CRITICAL: BNPL eligibility is gated by config.features.enable_bnpl.
        When False (WeTravel fallback), include_bnpl is never set to True.
        """
        
        from config.settings import config
        
        config_result = {
            "include_referral_mention": False,
            "include_bnpl": False,
            "include_tier_comparison": False,
            "customer_credits": Decimal("0"),
            "customer_country": None
        }
        
        if not customer_profile:
            return config_result
        
        # Extract credit info
        available_credits = Decimal(str(
            customer_profile.get("available_credits", 
            customer_profile.get("total_credits", 0))
        ))
        config_result["customer_credits"] = available_credits
        
        # Check if should mention referral (credits < $1,050)
        if available_credits < Decimal("1050"):
            config_result["include_referral_mention"] = True
        
        # Check BNPL eligibility - ONLY if feature flag is enabled
        country = customer_profile.get("country", "").upper()
        config_result["customer_country"] = country
        
        # Feature flag gate: if enable_bnpl is False, never set include_bnpl to True
        if config.features.enable_bnpl:
            if country in self.BNPL_ELIGIBLE_COUNTRIES and country not in self.GCC_COUNTRIES:
                config_result["include_bnpl"] = True
        # else: include_bnpl stays False regardless of customer eligibility
        
        # Check for budget-related keywords in message
        budget_keywords = ["cost", "price", "afford", "budget", "expensive", "cheap", "worth"]
        if any(kw in original_message.lower() for kw in budget_keywords):
            config_result["include_tier_comparison"] = True
            # BNPL stays as-is (only True if flag enabled AND customer eligible)
        
        return config_result
    
    def _determine_anticipatory_strategy(
        self,
        evaluation_result: Dict[str, Any],
        related_searches_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Determine how much anticipatory content to include.
        """
        
        meta = evaluation_result.get("meta_analysis", {})
        primary_confidence = meta.get("primary_confidence", 0.5)
        
        # Get journey stage distribution
        journey_dist = related_searches_data.get("journey_stage_distribution", {})
        primary_stage = max(journey_dist.items(), key=lambda x: x[1])[0] if journey_dist else "consideration"
        
        # Get common next questions
        next_questions = related_searches_data.get("common_next_questions", [])
        
        # Determine inclusion level
        if primary_confidence < 0.65:
            # Low confidence: focus on disambiguation, minimal anticipation
            return {
                "include_anticipatory": True,
                "max_topics": 1,
                "next_questions": next_questions[:1],
                "focus": "disambiguation_first"
            }
        elif primary_stage == "awareness":
            # Early research: comprehensive anticipation
            return {
                "include_anticipatory": True,
                "max_topics": 3,
                "next_questions": next_questions[:3],
                "focus": "comprehensive_coverage"
            }
        elif primary_stage == "consideration":
            # Comparing options: focused anticipation
            return {
                "include_anticipatory": True,
                "max_topics": 2,
                "next_questions": next_questions[:2],
                "focus": "targeted_detail"
            }
        else:
            # Decision/booking stage: logistics only
            return {
                "include_anticipatory": True,
                "max_topics": 1,
                "next_questions": [q for q in next_questions if self._is_logistics(q)][:1],
                "focus": "practical_completion"
            }
    
    def _is_logistics(self, question: str) -> bool:
        """Check if question is logistics-focused."""
        logistics_keywords = ["visa", "book", "cost", "price", "when", "how long", "pack"]
        return any(kw in question.lower() for kw in logistics_keywords)
    
    def _determine_brand_voice(
        self,
        evaluation_result: Dict[str, Any]
    ) -> str:
        """Determine appropriate brand voice from interpretations."""
        
        interpretations = evaluation_result.get("interpretations", [])
        
        heritage_signals = 0
        safari_signals = 0
        
        for interp in interpretations:
            brand = interp.get("brand_fit", "")
            prob = interp.get("probability", 0)
            
            if brand == "motherland_discovery":
                heritage_signals += prob
            elif brand == "majestic_africa":
                safari_signals += prob
        
        if heritage_signals > safari_signals:
            return "motherland_discovery"
        elif safari_signals > heritage_signals:
            return "majestic_africa"
        else:
            # Default to heritage for emotional/identity questions
            meta = evaluation_result.get("meta_analysis", {})
            emotional_core = meta.get("common_emotional_core", "")
            if "belonging" in emotional_core or "identity" in emotional_core:
                return "motherland_discovery"
            return "majestic_africa"
    
    def _build_system_prompt(
        self,
        brand_voice: str,
        anticipatory_config: Dict[str, Any],
        customer_profile: Optional[Dict[str, Any]] = None,
        savings_config: Optional[Dict[str, Any]] = None
    ) -> str:
        """Build system prompt with brand voice, anticipatory, and savings instructions."""
        
        brand_instructions = self._get_brand_instructions(brand_voice)
        anticipatory_instructions = self._get_anticipatory_instructions(anticipatory_config)
        referral_instructions = self._get_referral_instructions(savings_config)
        bnpl_instructions = self._get_bnpl_instructions(savings_config)
        credit_instructions = self._get_credit_instructions(customer_profile)
        
        return f"""You are the voice of Heritage Africa, a luxury travel company 
specializing in African experiences for discerning travelers.

{brand_instructions}

{anticipatory_instructions}

{referral_instructions}

{credit_instructions}

{bnpl_instructions}

Generate responses that:
1. Address the customer's question directly and completely
2. Serve multiple possible interpretations when appropriate
3. Include anticipatory content based on common next questions
4. Use natural transitions for anticipatory content
5. Mention referral opportunities naturally when appropriate
6. Include BNPL options for eligible customers when discussing pricing
7. End with an appropriate next step or gentle question

Output JSON with:
- response: The customer-facing response text
- anticipatory_topics: List of topics you proactively addressed
- disambiguation_strategy: "none", "embedded", or "direct_question"
- disambiguation_question: If using direct_question strategy
- primary_served: Primary interpretation addressed
- secondary_served: List of secondary interpretations addressed
- emotional_tone: The emotional tone used
- confidence: Your confidence in the response appropriateness (0-1)
- referral_mentioned: Boolean - did you mention the referral program?
- credits_mentioned: Boolean - did you mention customer's credits?
- bnpl_mentioned: Boolean - did you mention BNPL options?
- savings_suggestions: List of savings suggestions made
"""
    
    def _get_brand_instructions(self, brand_voice: str) -> str:
        """Get brand-specific voice instructions."""
        
        if brand_voice == "motherland_discovery":
            return """BRAND VOICE: Motherland Discovery
            
Tone: Warm, culturally affirming, emotionally supportive
Language: Use "homecoming" not "trip", "journey of discovery" not "vacation"
Emotional register: Acknowledge the profound significance of heritage travel
Pronouns: "We" as inclusive community when appropriate

This is about identity, belonging, roots, and emotional connection to Africa.
Travelers may carry generations of longing and complex feelings about "return."
Honor that weight while making the experience feel accessible and supported."""
        else:
            return """BRAND VOICE: Majestic Africa

Tone: Adventurous, wonder-filled, professionally knowledgeable
Language: Emphasize natural majesty, wildlife encounters, bucket-list experiences
Emotional register: Excitement, awe, the privilege of witnessing nature
Pronouns: Professional but warm

This is about adventure, transformation, and experiencing Africa's natural wonders.
Travelers seek once-in-a-lifetime experiences and expert guidance."""
    
    def _get_anticipatory_instructions(
        self,
        anticipatory_config: Dict[str, Any]
    ) -> str:
        """Get anticipatory content instructions."""
        
        if not anticipatory_config.get("include_anticipatory"):
            return "Do not include anticipatory content in this response."
        
        next_questions = anticipatory_config.get("next_questions", [])
        max_topics = anticipatory_config.get("max_topics", 2)
        focus = anticipatory_config.get("focus", "targeted_detail")
        
        questions_text = "\n".join(f"- {q}" for q in next_questions)
        
        return f"""ANTICIPATORY CONTENT INSTRUCTIONS

Based on patterns from similar customer journeys, people who ask this question
commonly want to know about these topics next:
{questions_text}

Include up to {max_topics} of these topics in your response, using natural
transitions like:
- "Since you're considering [destination], you might also find it helpful to know..."
- "Many travelers at this stage also want to know..."
- "You might be wondering about..."

Focus: {focus}

Do NOT:
- Force all topics if they don't fit naturally
- Use robotic transitions like "Here is additional information"
- Expose that you're using data analysis ("users like you typically search...")
- Let anticipatory content overshadow the direct answer"""
    
    def _get_referral_instructions(
        self,
        savings_config: Optional[Dict[str, Any]]
    ) -> str:
        """Get referral messaging instructions."""
        
        if not savings_config or not savings_config.get("include_referral_mention"):
            return ""
        
        return """REFERRAL MESSAGING INSTRUCTIONS

The customer has less than $1,050 in credits (three referrals would cover their deposit).
When naturally appropriate, mention the Give $350, Get $350 referral program.

CRITICAL - Always emphasize INDEPENDENCE:
- Credits are completely independent - theirs for their trip, referrer's for their trip
- Travel dates do NOT need to align
- They can refer people they've never met in person
- Think of ANYONE interested in Africa

Positive framing: "This makes it easier - you're not asking people to commit to YOUR 
schedule, just sharing an opportunity they might want for themselves."

Natural patterns:
- "By the way, if you know anyone else thinking about Africa..."
- "Three referrals would cover your entire deposit, and they don't have to travel with you"
- "The nice thing about referral credits is there's no coordination needed"

Do NOT:
- Sound salesy or pushy
- Ask if they want to hear about the program
- Make it the focus of the response"""
    
    def _get_credit_instructions(
        self,
        customer_profile: Optional[Dict[str, Any]]
    ) -> str:
        """Get credit application instructions based on customer profile."""
        
        if not customer_profile:
            return ""
        
        credits = customer_profile.get("available_credits", 
                  customer_profile.get("total_credits", 0))
        
        if credits <= 0:
            return ""
        
        return f"""CUSTOMER CREDIT INFORMATION

This customer has ${credits:.2f} in available credits.

When discussing pricing, apply tier-based credit caps:
- Community/Silver: 100% of trip can be covered by credits
- Gold: 50% max (position as BOGO for couples)
- Diamond: 30% max (maintains premium positioning)

Example calculations to use:
- Gold at $6,999/person, couple, $1,400 credits: Max $6,999 applicable, saves $1,400
- Diamond at $9,999/person, $2,000 credits: Max $3,000 applicable, saves $2,000

Position caps positively:
- Gold: "For couples, think of it as buy-one-get-one - your credits cover one traveler"
- Diamond: "Your credits reduce your investment while you enjoy the full premium experience"
"""
    
    def _get_bnpl_instructions(
        self,
        savings_config: Optional[Dict[str, Any]]
    ) -> str:
        """Get BNPL instructions for eligible customers.
        
        CRITICAL: This method checks config.features.enable_bnpl.
        When False (WeTravel fallback), returns empty string regardless of eligibility.
        """
        
        # Feature flag check - if enable_bnpl is False, never include instructions
        from config.settings import config
        if not config.features.enable_bnpl:
            return ""
        
        # Standard eligibility check
        if not savings_config or not savings_config.get("include_bnpl"):
            return ""
        
        return """BUY NOW PAY LATER OPTIONS (Customer is US/Canada - Eligible)

When discussing trips over $3,000, include BNPL options:

Klarna/Afterpay (4 payments, 6 weeks, 0% if on time):
- Formula: Total ÷ 4
- Example: $6,000 = 4 × $1,500

Affirm (monthly options):
- 3 months: Total ÷ 3
- 6 months: Total ÷ 6
- 12 months: Total ÷ 12
- Example: $6,000 = $500/month for 12 months

"Per Day" Framing (for trips 90+ days out):
- Formula: Remaining Balance ÷ Days Until Departure
- Example: $4,500 remaining, 120 days = $37.50/day
- "That's just $37.50 per day until your departure - less than dinner out."

Present BNPL naturally when discussing payment, not as a sales pitch."""
    
    def _build_user_message(
        self,
        original_message: str,
        evaluation_result: Dict[str, Any],
        related_searches_data: Dict[str, Any],
        conversation_history: Optional[List[Dict[str, str]]],
        customer_profile: Optional[Dict[str, Any]]
    ) -> str:
        """Build user message with all context."""
        
        # Build interpretation summary
        interps = evaluation_result.get("interpretations", [])
        interp_text = "\n".join([
            f"- {i['interpretation']} ({i['probability']:.0%})" 
            for i in interps[:3]
        ])
        
        # Build context sections
        sections = [
            f"CUSTOMER MESSAGE:\n{original_message}",
            f"\nINTERPRETATIONS:\n{interp_text}",
            f"\nREASONING:\n{evaluation_result.get('reasoning_chain', 'Not provided')}"
        ]
        
        # Add conversation history if present
        if conversation_history:
            history_text = "\n".join([
                f"{msg['role'].upper()}: {msg['content']}" 
                for msg in conversation_history[-5:]  # Last 5 messages
            ])
            sections.append(f"\nCONVERSATION HISTORY:\n{history_text}")
        
        # Add customer profile if present
        if customer_profile:
            profile_text = (
                f"Name: {customer_profile.get('first_name', 'Unknown')}\n"
                f"Country: {customer_profile.get('country', 'Unknown')}\n"
                f"Credits: ${customer_profile.get('available_credits', 0):.2f}\n"
                f"Referrals Made: {customer_profile.get('referral_count', 0)}"
            )
            sections.append(f"\nCUSTOMER PROFILE:\n{profile_text}")
        
        # Add related searches if present
        if related_searches_data:
            next_qs = related_searches_data.get("common_next_questions", [])
            if next_qs:
                sections.append(f"\nCOMMON NEXT QUESTIONS:\n" + 
                              "\n".join(f"- {q}" for q in next_qs))
        
        return "\n".join(sections)
    
    def _handle_error(
        self,
        response: Dict[str, Any],
        evaluation_result: Dict[str, Any]
    ) -> TravelAdvisorOutput:
        """Generate fallback response on error."""
        
        # Create a safe, generic response
        fallback_response = (
            "Thank you for reaching out about your African travel plans. "
            "I'd love to help you explore the perfect experience. Could you "
            "tell me a bit more about what kind of journey you're envisioning?"
        )
        
        return TravelAdvisorOutput(
            response_text=fallback_response,
            anticipatory_topics_included=[],
            anticipatory_content_used=False,
            disambiguation_strategy="direct_question",
            disambiguation_question=None,
            primary_interpretation_served="unknown",
            secondary_interpretations_served=[],
            brand_voice="motherland_discovery",
            emotional_tone="warm_professional",
            confidence_in_response=0.3,
            referral_mentioned=False,
            credits_mentioned=False,
            bnpl_mentioned=False,
            savings_suggestions_made=[]
        )
```

---

# TESTING

## Test: Anticipatory Content Included

```python
@pytest.mark.asyncio
async def test_anticipatory_content_present():
    """Verify anticipatory content appears in responses."""
    
    agent = TravelAdvisorAgent(claude_client)
    
    # Mock evaluation result with Related Searches data
    evaluation_result = {
        "interpretations": [...],
        "meta_analysis": {"primary_confidence": 0.75},
        "related_searches_data": {
            "common_next_questions": [
                "Ghana visa requirements",
                "Best time to visit Ghana",
                "What to wear in Ghana"
            ],
            "journey_stage_distribution": {"consideration": 0.7}
        }
    }
    
    result = await agent.generate_response(
        original_message="Is Ghana safe for Black Americans?",
        evaluation_result=evaluation_result
    )
    
    # Verify anticipatory content
    assert result.anticipatory_content_used
    assert len(result.anticipatory_topics_included) > 0
    
    # Verify visa or timing mentioned (common next questions)
    response_lower = result.response_text.lower()
    assert "visa" in response_lower or "time" in response_lower or "when" in response_lower
```

## Test: Referral Mentioned for Low-Credit Customer

```python
@pytest.mark.asyncio
async def test_referral_mention_low_credits():
    """Verify referral program mentioned when credits < $1,050."""
    
    agent = TravelAdvisorAgent(claude_client)
    
    evaluation_result = {
        "interpretations": [
            {"interpretation": "budget_concern", "probability": 0.7, "brand_fit": "motherland_discovery"}
        ],
        "meta_analysis": {"primary_confidence": 0.7},
        "related_searches_data": {}
    }
    
    customer_profile = {
        "first_name": "Sarah",
        "country": "USA",
        "available_credits": 350.00,  # Below $1,050 threshold
        "referral_count": 1
    }
    
    result = await agent.generate_response(
        original_message="How much does the Ghana trip cost?",
        evaluation_result=evaluation_result,
        customer_profile=customer_profile
    )
    
    assert result.referral_mentioned
    # Check for independence messaging
    response_lower = result.response_text.lower()
    assert "don't have to travel together" in response_lower or "independent" in response_lower
```

## Test: BNPL for US Customer

```python
@pytest.mark.asyncio
async def test_bnpl_included_us_customer():
    """Verify BNPL options shown for US customers on expensive trips."""
    
    agent = TravelAdvisorAgent(claude_client)
    
    evaluation_result = {
        "interpretations": [
            {"interpretation": "budget_concern", "probability": 0.8, "brand_fit": "majestic_africa"}
        ],
        "meta_analysis": {"primary_confidence": 0.8},
        "related_searches_data": {}
    }
    
    customer_profile = {
        "first_name": "John",
        "country": "USA",
        "available_credits": 0
    }
    
    result = await agent.generate_response(
        original_message="The Kenya safari seems expensive, is it worth it?",
        evaluation_result=evaluation_result,
        customer_profile=customer_profile
    )
    
    assert result.bnpl_mentioned
    # Check for payment language
    response_lower = result.response_text.lower()
    assert "affirm" in response_lower or "payment" in response_lower or "month" in response_lower
```

## Test: No BNPL for GCC Customer

```python
@pytest.mark.asyncio
async def test_no_bnpl_gcc_customer():
    """Verify BNPL NOT shown for GCC customers."""
    
    agent = TravelAdvisorAgent(claude_client)
    
    evaluation_result = {
        "interpretations": [
            {"interpretation": "budget_concern", "probability": 0.8, "brand_fit": "majestic_africa"}
        ],
        "meta_analysis": {"primary_confidence": 0.8},
        "related_searches_data": {}
    }
    
    customer_profile = {
        "first_name": "Ahmed",
        "country": "ARE",  # UAE
        "available_credits": 0
    }
    
    result = await agent.generate_response(
        original_message="The Kenya safari seems expensive, is it worth it?",
        evaluation_result=evaluation_result,
        customer_profile=customer_profile
    )
    
    assert not result.bnpl_mentioned
```

## Test: Heritage and Safari Brand Voice

```python
@pytest.mark.asyncio
async def test_heritage_brand_voice():
    """Heritage questions use Motherland Discovery voice."""
    
    agent = TravelAdvisorAgent(claude_client)
    
    evaluation_result = {
        "interpretations": [
            {"interpretation": "diaspora_anxiety", "probability": 0.6, "brand_fit": "motherland_discovery"}
        ],
        "meta_analysis": {"common_emotional_core": "belonging"},
        "related_searches_data": {}
    }
    
    result = await agent.generate_response(
        original_message="What if I don't feel African enough?",
        evaluation_result=evaluation_result
    )
    
    assert result.brand_voice == "motherland_discovery"

@pytest.mark.asyncio
async def test_safari_brand_voice():
    """Safari questions use Majestic Africa voice."""
    
    agent = TravelAdvisorAgent(claude_client)
    
    evaluation_result = {
        "interpretations": [
            {"interpretation": "budget_concern", "probability": 0.7, "brand_fit": "majestic_africa"}
        ],
        "meta_analysis": {"common_emotional_core": "value_seeking"},
        "related_searches_data": {}
    }
    
    result = await agent.generate_response(
        original_message="Is a Kenya safari worth the cost?",
        evaluation_result=evaluation_result
    )
    
    assert result.brand_voice == "majestic_africa"
```

---

# VERIFICATION CHECKLIST

Before declaring TravelAdvisorAgent complete:

**Core Functionality:**
- [ ] Agent generates multi-path responses
- [ ] Anticipatory content included based on Related Searches data
- [ ] Natural transitions for anticipatory content (not robotic)
- [ ] Brand voice correctly determined (heritage vs safari)
- [ ] Motherland Discovery voice tested
- [ ] Majestic Africa voice tested
- [ ] Disambiguation questions appropriate
- [ ] Output includes anticipatory_topics_included tracking
- [ ] No real-time service calls in code

**Gift of Africa Integration:**
- [ ] Referral mentioned when customer credits < $1,050
- [ ] Independence messaging included (don't need to travel together)
- [ ] BNPL options presented for US/Canada customers
- [ ] BNPL NOT presented for GCC customers
- [ ] Tiered credit caps correctly applied in calculations
- [ ] Natural language for savings suggestions (not salesy)
- [ ] Output tracks referral_mentioned, credits_mentioned, bnpl_mentioned

---

# NEXT DOCUMENT

Proceed to **06_HUMAN_REVIEW_SYSTEM.md** for human review workflow specification.
