import json
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
from decimal import Decimal
from config.claude_client import ClaudeClient
from config.settings import config
from paa_processing.models import RelatedSearch, PAA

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
    related_searches_used: List[int]  # IDs of RelatedSearch objects used
    # Gift of Africa tracking
    referral_mentioned: bool = False
    credits_mentioned: bool = False
    bnpl_mentioned: bool = False
    savings_suggestions_made: List[str] = None

class TravelAdvisorAgent:
    """
    Generates customer-facing responses with anticipatory capability.
    
    Uses RelatedSearch data from paa_processing_relatedsearch table for anticipatory content.
    Includes Gift of Africa referral messaging and BNPL options based on feature flags.
    """
    
    # BNPL-eligible countries
    BNPL_ELIGIBLE_COUNTRIES = {'USA', 'CAN', 'US', 'CA'}
    
    # GCC countries (exclude from BNPL)
    GCC_COUNTRIES = {'ARE', 'SAU', 'QAT', 'KWT', 'BHR', 'OMN'}
    
    def __init__(self):
        self.claude = ClaudeClient()
    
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
        
        # Get related searches data from database
        related_searches_data = self._get_related_searches_data(evaluation_result)
        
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
        
        if response["status"] != "success":
            return self._handle_error(response, evaluation_result)
        
        # Parse response
        try:
            parsed = json.loads(response["content"])
        except json.JSONDecodeError:
            return self._handle_error({"error": "JSON parsing failed"}, evaluation_result)
        
        return TravelAdvisorOutput(
            response_text=parsed.get("response", ""),
            anticipatory_topics_included=parsed.get("anticipatory_topics", []),
            anticipatory_content_used=bool(parsed.get("anticipatory_topics", [])),
            disambiguation_strategy=parsed.get("disambiguation_strategy", "none"),
            disambiguation_question=parsed.get("disambiguation_question"),
            primary_interpretation_served=parsed.get("primary_served", ""),
            secondary_interpretations_served=parsed.get("secondary_served", []),
            brand_voice=brand_voice,
            emotional_tone=parsed.get("emotional_tone", "warm_professional"),
            confidence_in_response=parsed.get("confidence", 0.8),
            related_searches_used=related_searches_data.get("used_search_ids", []),
            referral_mentioned=parsed.get("referral_mentioned", False),
            credits_mentioned=parsed.get("credits_mentioned", False),
            bnpl_mentioned=parsed.get("bnpl_mentioned", False),
            savings_suggestions_made=parsed.get("savings_suggestions", [])
        )
    
    def _get_related_searches_data(self, evaluation_result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Get related searches data from database based on evaluation result.
        """
        
        # Get primary interpretation and destination info
        primary_interp = evaluation_result.get("meta_analysis", {}).get("primary_interpretation", "")
        interpretations = evaluation_result.get("interpretations", [])
        
        # For now, return mock data since the database relationships need to be established
        # This will be replaced with actual database queries once the schema is properly set up
        common_next_questions = [
            "What are the visa requirements?",
            "When is the best time to visit?",
            "What should I pack?",
            "Is it safe to travel there?",
            "How much does it typically cost?"
        ]
        
        # Filter questions based on interpretation
        if "heritage" in primary_interp.lower() or "diaspora" in primary_interp.lower():
            common_next_questions = [
                "What heritage sites will we visit?",
                "How do I connect with local communities?",
                "What documents do I need for ancestry research?",
                "Are there DNA testing services available?",
                "What cultural experiences are included?"
            ]
        elif "budget" in primary_interp.lower() or "cost" in primary_interp.lower():
            common_next_questions = [
                "What's included in the price?",
                "Are there payment plan options?",
                "What are the additional costs?",
                "When do I need to pay the deposit?",
                "Are there group discounts available?"
            ]
        elif "safari" in primary_interp.lower() or "wildlife" in primary_interp.lower():
            common_next_questions = [
                "What animals will we see?",
                "What's the best time for wildlife viewing?",
                "What type of accommodation is provided?",
                "Do I need special equipment?",
                "How close do we get to the animals?"
            ]
        
        # Determine journey stage distribution (simplified)
        journey_stage_dist = {"consideration": 0.7, "awareness": 0.3}  # Default
        
        return {
            "common_next_questions": common_next_questions[:5],
            "journey_stage_distribution": journey_stage_dist,
            "used_search_ids": [],  # Empty for now
            "related_searches": []
        }
    
    def _determine_savings_strategy(
        self,
        customer_profile: Optional[Dict[str, Any]],
        original_message: str
    ) -> Dict[str, Any]:
        """Determine what savings messaging to include.
        
        CRITICAL: BNPL eligibility is gated by config.features.enable_bnpl.
        When False (WeTravel fallback), include_bnpl is never set to True.
        """
        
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
            return {
                "include_anticipatory": True,
                "max_topics": 1,
                "next_questions": next_questions[:1],
                "focus": "disambiguation_first"
            }
        elif primary_stage == "awareness":
            return {
                "include_anticipatory": True,
                "max_topics": 3,
                "next_questions": next_questions[:3],
                "focus": "comprehensive_coverage"
            }
        elif primary_stage == "consideration":
            return {
                "include_anticipatory": True,
                "max_topics": 2,
                "next_questions": next_questions[:2],
                "focus": "targeted_detail"
            }
        else:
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
    
    def _determine_brand_voice(self, evaluation_result: Dict[str, Any]) -> str:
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
    
    def _get_anticipatory_instructions(self, anticipatory_config: Dict[str, Any]) -> str:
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
    
    def _build_user_message(
        self,
        original_message: str,
        evaluation_result: Dict[str, Any],
        related_searches_data: Dict[str, Any],
        conversation_history: Optional[List[Dict[str, str]]],
        customer_profile: Optional[Dict[str, Any]]
    ) -> str:
        """Build user message with all context."""
        
        interpretations = evaluation_result.get("interpretations", [])
        meta_analysis = evaluation_result.get("meta_analysis", {})
        
        context_parts = [
            f"CUSTOMER QUESTION: {original_message}",
            "",
            "EVALUATION ANALYSIS:",
            f"Primary Interpretation: {meta_analysis.get('primary_interpretation', 'unknown')}",
            f"Confidence: {meta_analysis.get('primary_confidence', 0.5)}",
            "",
            "INTERPRETATIONS:"
        ]
        
        for i, interp in enumerate(interpretations[:3], 1):
            context_parts.append(
                f"{i}. {interp.get('category', 'unknown')} "
                f"(probability: {interp.get('probability', 0)}, "
                f"brand_fit: {interp.get('brand_fit', 'unknown')})"
            )
        
        # Add conversation history if present
        if conversation_history:
            history_text = "\n".join([
                f"{msg['role'].upper()}: {msg['content']}" 
                for msg in conversation_history[-5:]  # Last 5 messages
            ])
            context_parts.extend([
                "",
                "CONVERSATION HISTORY:",
                history_text
            ])
        
        # Add customer profile if present
        if customer_profile:
            profile_text = (
                f"Name: {customer_profile.get('first_name', 'Unknown')}\n"
                f"Country: {customer_profile.get('country', 'Unknown')}\n"
                f"Credits: ${customer_profile.get('available_credits', 0):.2f}\n"
                f"Referrals Made: {customer_profile.get('referral_count', 0)}"
            )
            context_parts.extend([
                "",
                "CUSTOMER PROFILE:",
                profile_text
            ])
        
        # Add related searches data
        if related_searches_data:
            next_qs = related_searches_data.get("common_next_questions", [])
            if next_qs:
                context_parts.extend([
                    "",
                    "COMMON NEXT QUESTIONS:",
                    "\n".join(f"- {q}" for q in next_qs)
                ])
        
        return "\n".join(context_parts)
    
    def _handle_error(self, response: Dict[str, Any], evaluation_result: Dict[str, Any]) -> TravelAdvisorOutput:
        """Generate fallback response when Claude API call fails."""
        
        primary_interp = evaluation_result.get("meta_analysis", {}).get(
            "primary_interpretation", "general_inquiry"
        )
        brand = "motherland_discovery"
        
        safari_codes = ["budget_concern", "value_seeking", "adventure_validation", 
                        "wildlife_expectation", "luxury_comparison"]
        if primary_interp in safari_codes:
            brand = "majestic_africa"
        
        if brand == "motherland_discovery":
            fallback_text = """Thank you for reaching out about your heritage journey. 
            
Your question is important to us, and we want to give it the thoughtful response it deserves. 
One of our heritage travel specialists will follow up with you within 24 hours to provide 
personalized guidance for your journey home to Africa.

In the meantime, you might find helpful information on our website about Ghana, Senegal, 
and our other heritage destinations. We look forward to helping you plan this meaningful experience.

Warmly,
The Heritage Africa Team"""
        else:
            fallback_text = """Thank you for your interest in an African safari adventure.

Your question deserves a detailed response from one of our safari specialists who can 
provide expert guidance tailored to your specific interests. Someone from our team will 
reach out within 24 hours.

While you wait, feel free to explore our safari destination guides on our website. 
We're excited to help you plan an unforgettable wildlife experience.

Best regards,
The Heritage Africa Team"""
        
        return TravelAdvisorOutput(
            response_text=fallback_text.strip(),
            anticipatory_topics_included=[],
            anticipatory_content_used=False,
            disambiguation_strategy="none",
            disambiguation_question=None,
            primary_interpretation_served=primary_interp,
            secondary_interpretations_served=[],
            brand_voice=brand,
            emotional_tone="warm_professional",
            confidence_in_response=0.5,
            related_searches_used=[],
            referral_mentioned=False,
            credits_mentioned=False,
            bnpl_mentioned=False,
            savings_suggestions_made=[]
        )
    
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
