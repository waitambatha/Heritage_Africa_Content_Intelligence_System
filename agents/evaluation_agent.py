from typing import Dict, List, Any, Optional
from config.claude_client import ClaudeClient
from autocomplete.services import AutocompleteMatcher

class EvaluationAgent:
    """
    EvaluationAgent analyzes customer questions and generates multiple weighted interpretations.
    Uses Opus with medium effort default, escalating to high effort for complex cases.
    
    Version 7.0: Now integrates customer context for complexity assessment.
    """
    
    def __init__(self):
        self.claude_client = ClaudeClient()
        self.autocomplete_matcher = AutocompleteMatcher()
        self.system_prompt = self._get_system_prompt()
    
    def analyze_question(self, question_text: str, 
                        customer_context: Optional[Dict[str, Any]] = None,
                        conversation_history: Optional[List[Dict]] = None) -> Dict[str, Any]:
        """
        Analyze a customer question with customer context for complexity assessment.
        
        Args:
            question_text: The customer's question
            customer_context: Customer profile data from CustomerProfileService
            conversation_history: Recent conversation history
            
        Returns:
            Dict containing interpretations, confidence scores, and metadata
        """
        
        # Assess complexity with customer context
        complexity_score = self._assess_complexity(question_text, customer_context, conversation_history)
        
        # Determine effort level based on complexity
        effort = self._determine_effort_level(complexity_score)
        
        # Prepare the user message with context
        user_message = self._prepare_user_message(question_text, customer_context, conversation_history)
        
        # Call Claude with determined effort level
        response = self.claude_client.call(
            agent_name='evaluation',
            system_prompt=self.system_prompt,
            user_message=user_message,
            effort=effort
        )
        
        if response['status'] == 'success':
            # Parse the structured response
            analysis = self._parse_analysis(response['content'])
            
            # Step 3: Autocomplete boost (as per Document 04C v2.0)
            autocomplete_match = self.autocomplete_matcher.match(question_text)
            if autocomplete_match.matched:
                # Apply confidence boost to matching interpretations
                interpretations = analysis.get('interpretations', [])
                for interpretation in interpretations:
                    category = interpretation.get('category', '')
                    if category in autocomplete_match.interpretation_signals:
                        boost = autocomplete_match.interpretation_signals[category]
                        old_prob = interpretation.get('probability', 0)
                        interpretation['probability'] = min(1.0, old_prob + boost)
                        interpretation['autocomplete_boost'] = boost
                
                # Re-normalize probabilities
                total_prob = sum(i.get('probability', 0) for i in interpretations)
                if total_prob > 0:
                    for interpretation in interpretations:
                        interpretation['probability'] = interpretation.get('probability', 0) / total_prob
                
                # Add autocomplete metadata
                analysis['autocomplete_match'] = {
                    'matched': True,
                    'cluster_name': autocomplete_match.cluster_name,
                    'market_segment': autocomplete_match.market_segment,
                    'confidence_boost': autocomplete_match.confidence_boost
                }
            else:
                analysis['autocomplete_match'] = {'matched': False}
            
            # Add metadata including complexity assessment
            analysis.update({
                'original_question': question_text,
                'customer_context': customer_context,
                'complexity_score': complexity_score,
                'effort_used': effort,
                'model_info': {
                    'model': response['model'],
                    'effort': response['effort'],
                    'usage': response['usage']
                },
                'timestamp': response['timestamp']
            })
            
            return analysis
        else:
            return {
                'status': 'error',
                'error': response['error'],
                'original_question': question_text,
                'complexity_score': complexity_score,
                'effort_attempted': effort
            }
    
    def _assess_complexity(self, question_text: str, 
                          customer_context: Optional[Dict[str, Any]] = None,
                          conversation_history: Optional[List[Dict]] = None) -> float:
        """
        Assess question complexity including customer context factors.
        Based on Document 04 v7.2: Customer-aware complexity assessment.
        
        Returns complexity score (0.0-1.0). Scores > 0.7 trigger high effort.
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
        
        # Emotional complexity markers (can add up to +0.40)
        emotional_markers = [
            'feel', 'worried', 'afraid', 'nervous', 'excited',
            'judge', 'welcome', 'ready'
        ]
        emotional_count = 0
        for marker in emotional_markers:
            if marker in text_lower:
                emotional_count += 1
        score += min(emotional_count * 0.05, 0.40)  # Max +0.40
        
        # Conversation history adds complexity
        if conversation_history and len(conversation_history) > 3:
            score += 0.1
        
        # =========================================
        # CUSTOMER-BASED FACTORS (NEW in v7.0)
        # =========================================
        
        if customer_context:
            # High-value customer deserves extra care
            lifetime_value = customer_context.get('total_lifetime_value', 0)
            if lifetime_value > 10000:  # $10,000 threshold
                score += 0.1
            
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
            
            # Special requirements add complexity to every interaction
            special_requirements = customer_context.get('special_requirements', [])
            if special_requirements:
                score += 0.1
            
            # First-time Africa traveler may need more thorough interpretation
            destinations_visited = customer_context.get('destinations_visited', [])
            if not destinations_visited:
                score += 0.1
        
        return min(score, 1.0)
    
    def _determine_effort_level(self, complexity_score: float) -> str:
        """
        Determine effort level based on complexity score.
        v7.2: Threshold is 0.7 for high effort escalation.
        """
        if complexity_score > 0.7:
            return 'high'
        else:
            return 'medium'
    
    def _get_system_prompt(self) -> str:
        """
        System prompt for the EvaluationAgent implementing multi-interpretation analysis.
        """
        return """You are the EvaluationAgent for Heritage Africa's Content Intelligence System.

Your role is to analyze customer questions about African heritage tourism and wildlife travel, generating multiple weighted interpretations rather than single classifications.

CORE PRINCIPLE: Treat every question as a discovery opportunity, not a classification problem.

When analyzing a question, you must:

1. Generate 3-6 plausible interpretations of what the customer's situation might actually be
2. Assign probability weights to each interpretation (must sum to 1.0)
3. Consider psychological undertones, unstated anxieties, and complex motivations
4. Account for Heritage Africa's dual brand architecture:
   - Motherland Discovery: Heritage tourism for African diaspora
   - Majestic Africa: Wildlife safari and luxury travel
   - Both brands can include both experiences - difference is in framing

5. Preserve emotional markers (ALL CAPS, excessive punctuation, emojis) as psychological data

INTERPRETATION CATEGORIES (use these consistently):
- heritage_seeker_diaspora_anxiety: Standard diaspora concerns about belonging/acceptance
- heritage_seeker_ancestral_stories: Family stories driving heritage connection
- biracial_appearance_concern: Mixed heritage, appearance doesn't signal African ancestry
- white_partner_heritage_journey: Supporting loved one's heritage exploration
- dna_discovered_heritage: Genetic testing revealed African ancestry
- price_comparison_shopping: Comparing costs across providers
- spousal_justification_needed: Seeking language to convince partner/family
- overcharge_concern: Worried about being taken advantage of
- luxury_identity_question: "Am I a luxury travel person?" uncertainty
- safety_logistics_concern: Practical safety questions
- safety_emotional_concern: Deeper fears about acceptance/belonging
- solo_travel_anxiety: Concerns about traveling alone
- family_logistics_concern: Traveling with elderly parents, children
- brand_fit_motherland: Responds to heritage-focused messaging
- brand_fit_majestic: Responds to wildlife/luxury messaging
- brand_fit_undetermined: Insufficient signal to determine brand preference

OUTPUT FORMAT (JSON):
{
  "interpretations": [
    {
      "category": "interpretation_category",
      "probability": 0.XX,
      "reasoning": "Why this interpretation fits the question",
      "signals": ["specific words/phrases that support this interpretation"]
    }
  ],
  "primary_confidence": 0.XX,
  "confidence_gap": 0.XX,
  "confidence_explanation": "Why you're this confident in primary vs alternatives",
  "brand_fit": "motherland_discovery|majestic_africa|either|undetermined",
  "complexity_indicators": ["factors that make this question complex"],
  "emotional_markers": ["ALL CAPS", "excessive punctuation", "emojis", etc.],
  "recommended_response_approach": "How to address all interpretations simultaneously"
}

Remember: You're not trying to guess the "right" answer. You're mapping the space of plausible customer situations so responses can address all of them."""
    
    def _prepare_user_message(self, question_text: str, 
                             customer_context: Optional[Dict[str, Any]] = None,
                             conversation_history: Optional[List[Dict]] = None) -> str:
        """
        Prepare the user message with question, customer context, and conversation history.
        """
        message = f"CUSTOMER QUESTION: {question_text}"
        
        # Add customer context if available
        if customer_context:
            message += f"\n\nCUSTOMER CONTEXT:"
            
            # Basic info
            if customer_context.get('first_name'):
                message += f"\n- Name: {customer_context['first_name']} {customer_context.get('last_name', '')}"
            
            # Profile data
            if customer_context.get('primary_persona'):
                message += f"\n- Primary persona: {customer_context['primary_persona']}"
            
            if customer_context.get('interests'):
                message += f"\n- Interests: {', '.join(customer_context['interests'])}"
            
            if customer_context.get('concerns'):
                message += f"\n- Concerns: {', '.join(customer_context['concerns'])}"
            
            if customer_context.get('trip_intent_stage'):
                message += f"\n- Trip stage: {customer_context['trip_intent_stage']}"
            
            # Value indicators
            if customer_context.get('is_high_value'):
                message += f"\n- High-value customer (LTV: ${customer_context.get('lifetime_value', 0):,.0f})"
            
            if customer_context.get('interaction_count', 0) > 0:
                message += f"\n- Previous interactions: {customer_context['interaction_count']}"
            
            # Special considerations
            if customer_context.get('past_anxiety_concerns'):
                message += f"\n- Past concerns: {customer_context['past_anxiety_concerns']}"
            
            if customer_context.get('special_requirements'):
                message += f"\n- Special requirements: {', '.join(customer_context['special_requirements'])}"
            
            if customer_context.get('is_first_time_africa'):
                message += f"\n- First-time Africa traveler"
            
            # Booking history
            if customer_context.get('past_bookings'):
                message += f"\n- Past bookings: {len(customer_context['past_bookings'])} trips"
            
            if customer_context.get('upcoming_bookings'):
                message += f"\n- Upcoming bookings: {len(customer_context['upcoming_bookings'])} trips"
        
        # Add conversation history if available
        if conversation_history:
            message += f"\n\nRECENT CONVERSATION HISTORY:"
            for i, interaction in enumerate(conversation_history[-3:], 1):  # Last 3 interactions
                message += f"\n{i}. Customer: {interaction.get('message', '')[:100]}..."
                if interaction.get('interpretation'):
                    message += f"\n   Interpreted as: {interaction['interpretation']}"
        
        message += "\n\nPlease analyze this question and provide your multi-interpretation analysis in the specified JSON format."
        
        return message
    
    def _parse_analysis(self, response_content: str) -> Dict[str, Any]:
        """
        Parse the structured analysis response from Claude.
        """
        try:
            # Try to extract JSON from the response
            import json
            import re
            
            try:
                # First, try to extract JSON from markdown code blocks
                json_match = re.search(r'```json\s*(\{.*?\})\s*```', response_content, re.DOTALL)
                if json_match:
                    json_text = json_match.group(1)
                else:
                    # Fallback: look for JSON block anywhere in response
                    json_match = re.search(r'\{.*\}', response_content, re.DOTALL)
                    if json_match:
                        json_text = json_match.group()
                    else:
                        raise ValueError("No JSON found in response")
                
                # Clean up common JSON issues
                json_text = json_text.replace('\n', ' ')  # Remove newlines
                json_text = re.sub(r',\s*}', '}', json_text)  # Remove trailing commas
                json_text = re.sub(r',\s*]', ']', json_text)  # Remove trailing commas in arrays
                
                analysis = json.loads(json_text)
                analysis['status'] = 'success'
                return analysis
                
            except (json.JSONDecodeError, ValueError) as e:
                # If JSON parsing fails, try to extract key information manually
                interpretations = []
                
                # Extract interpretations using more flexible regex
                # Look for category and probability patterns
                category_pattern = r'"category":\s*"([^"]+)"'
                prob_pattern = r'"probability":\s*([0-9.]+)'
                reasoning_pattern = r'"reasoning":\s*"([^"]*(?:\\.[^"]*)*)"'
                
                categories = re.findall(category_pattern, response_content)
                probabilities = re.findall(prob_pattern, response_content)
                reasonings = re.findall(reasoning_pattern, response_content)
                
                # Match them up (they should be in order)
                for i in range(min(len(categories), len(probabilities))):
                    interpretations.append({
                        "category": categories[i],
                        "probability": float(probabilities[i]),
                        "reasoning": reasonings[i] if i < len(reasonings) else "Extracted from malformed JSON",
                        "signals": []
                    })
                
                # Extract other key fields
                confidence_match = re.search(r'"primary_confidence":\s*([0-9.]+)', response_content)
                brand_match = re.search(r'"brand_fit":\s*"([^"]+)"', response_content)
                
                return {
                    'status': 'success',
                    'interpretations': interpretations,
                    'primary_confidence': float(confidence_match.group(1)) if confidence_match else 0.0,
                    'brand_fit': brand_match.group(1) if brand_match else 'undetermined',
                    'note': 'Extracted from malformed JSON response',
                    'parse_error': str(e)
                }
                
        except json.JSONDecodeError as e:
            return {
                'status': 'success',
                'raw_response': response_content,
                'parse_error': str(e),
                'note': 'JSON parsing failed - returning raw response'
            }
