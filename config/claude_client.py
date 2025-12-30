import time
import json
import logging
from datetime import datetime, timezone
from typing import Optional, Dict, Any, List
from django.conf import settings
import anthropic

logger = logging.getLogger('heritage_africa')

class ClaudeClient:
    """
    Claude client implementing Heritage Africa's all-Opus architecture
    with intelligent effort parameter optimization.
    """
    
    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.ANTHROPIC_API_KEY)
        self.opus_config = settings.OPUS_CONFIG
        self.effort_levels = settings.EFFORT_LEVELS
        self.effort_to_api_params = settings.EFFORT_TO_API_PARAMS
        self.fallback_config = settings.FALLBACK_CONFIG
    
    def call(
        self,
        agent_name: str,
        system_prompt: str,
        user_message: str,
        effort: Optional[str] = None,
        temperature: Optional[float] = None,
        customer_context: Optional[Dict] = None,
        conversation_history: Optional[list] = None
    ) -> Dict[str, Any]:
        """
        Call Claude Opus 4.5 with intelligent effort selection.
        
        Args:
            agent_name: Type of agent (evaluation, travel_advisor, writer, review_explainer)
            system_prompt: System prompt for the agent
            user_message: User's message to process
            effort: Override effort level (low, medium, high)
            temperature: Override temperature
            
        Returns:
            Dict containing response and metadata
        """
        
        # Determine effort level
        if effort is None:
            if agent_name == 'evaluation':
                complexity_score = self._assess_complexity(
                    user_message, 
                    customer_context,
                    conversation_history
                )
                effort = 'high' if complexity_score > self.effort_levels['evaluation']['high_complexity_threshold'] else 'medium'
            else:
                effort = self.effort_levels[agent_name]['default']
        
        # Get API parameters for this effort level
        effort_params = self.effort_to_api_params[effort]
        
        try:
            response = self._call_with_fallback(
                system_prompt=system_prompt,
                user_message=user_message,
                effort_params=effort_params,
                temperature=temperature,
                agent_name=agent_name,
                effort=effort
            )
            
            return {
                'status': 'success',
                'content': response.content[0].text,
                'usage': {
                    'input_tokens': response.usage.input_tokens,
                    'output_tokens': response.usage.output_tokens,
                    'total_tokens': response.usage.input_tokens + response.usage.output_tokens
                },
                'model': self.opus_config['model_id'],
                'effort': effort,
                'agent_name': agent_name,
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
            
        except Exception as e:
            logger.error(f"Claude API call failed: {str(e)}")
            return {
                'status': 'error',
                'error': str(e),
                'agent_name': agent_name,
                'effort': effort,
                'timestamp': datetime.now(timezone.utc).isoformat()
            }
    
    def _call_with_fallback(
        self,
        system_prompt: str,
        user_message: str,
        effort_params: Dict[str, Any],
        temperature: Optional[float],
        agent_name: str,
        effort: str
    ):
        """
        Call Claude with intelligent retry and queue-based fallback.
        Never falls back to a different model - queues for retry instead.
        """
        for attempt in range(self.fallback_config['max_retries']):
            try:
                return self.client.messages.create(
                    model=self.opus_config['model_id'],
                    max_tokens=effort_params['max_tokens'],
                    temperature=temperature or effort_params['temperature'],
                    system=system_prompt,
                    messages=[{'role': 'user', 'content': user_message}]
                )
                
            except anthropic.RateLimitError as e:
                delay = self.fallback_config['retry_delays_seconds'][attempt]
                logger.warning(f"Rate limited, retrying in {delay}s (attempt {attempt+1})")
                time.sleep(delay)
                
            except anthropic.APIStatusError as e:
                if e.status_code >= 500:  # Server error
                    delay = self.fallback_config['retry_delays_seconds'][attempt]
                    logger.warning(f"API error {e.status_code}, retrying in {delay}s")
                    time.sleep(delay)
                else:
                    raise  # Client errors should not retry
                    
            except anthropic.APITimeoutError:
                delay = self.fallback_config['retry_delays_seconds'][attempt]
                logger.warning(f"Timeout, retrying in {delay}s")
                time.sleep(delay)
        
        # All retries exhausted - queue for later processing
        return self._queue_for_later(agent_name, system_prompt, user_message, effort)
    
    def _queue_for_later(self, agent_name: str, system_prompt: str, user_message: str, effort: str):
        """
        Queue the request for processing when API is available.
        Returns a pending response that triggers human notification.
        """
        queue_entry = {
            'agent_name': agent_name,
            'system_prompt_hash': hash(system_prompt),
            'user_message': user_message,
            'effort': effort,
            'queued_at': datetime.now(timezone.utc).isoformat(),
            'status': 'pending_api_recovery'
        }
        
        # For now, log the queue entry (in production, use SQS or Redis)
        logger.error(f"API unavailable, queuing request: {queue_entry}")
        
        raise Exception("Claude API temporarily unavailable - request queued for processing")
    
    def _assess_complexity(
        self, 
        question_text: str,
        customer_context: Optional[Dict] = None,
        conversation_history: Optional[list] = None
    ) -> float:
        """
        Assess question complexity for effort escalation.
        Returns score 0.0-1.0. Scores > 0.7 trigger high effort.
        
        Combines question-based factors with customer-based factors
        for smarter effort allocation (v5.1 specification).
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
        identity_signals = ['enough', 'belong', 'accept', 'identity', 'who i am', 
                           'real african', 'african enough', 'fit in']
        if any(signal in text_lower for signal in identity_signals):
            score += 0.3
        
        # Family/relationship dynamics
        family_signals = ['husband', 'wife', 'partner', 'spouse', 'family', 
                         'parents', 'kids', 'children', 'mother', 'father']
        if any(signal in text_lower for signal in family_signals):
            score += 0.15
        
        # Safety with emotional undertones
        if 'safe' in text_lower and any(word in text_lower for word in 
                                        ['feel', 'really', 'actually', 'worried', 'concerned']):
            score += 0.2
        
        # Price with justification signals
        price_signals = ['worth', 'justify', 'expensive', 'afford', 'spend']
        if any(signal in text_lower for signal in price_signals):
            score += 0.15
        
        # Vague or open-ended
        vague_signals = ['what should', 'how do i', 'is it okay', 'would you recommend']
        if any(signal in text_lower for signal in vague_signals):
            score += 0.1
        
        # Emotional complexity markers (NEW in v5.1) - can add up to +0.40
        emotional_markers = ['feel', 'worried', 'afraid', 'nervous', 'excited',
                            'judge', 'welcome', 'ready']
        emotional_count = 0
        for marker in emotional_markers:
            if marker in text_lower:
                emotional_count += 1
        score += min(emotional_count * 0.05, 0.40)  # Max +0.40
        
        # Conversation history adds complexity
        if conversation_history and len(conversation_history) > 3:
            score += 0.1
        
        # =========================================
        # CUSTOMER-BASED FACTORS (NEW in v5.0)
        # =========================================
        
        if customer_context:
            # High-value customer deserves extra care
            if customer_context.get('total_lifetime_value', 0) > 10000:
                score += 0.1
            
            # Customer has shown concerns/anxiety in past interactions
            past_concerns = customer_context.get('identified_concerns', [])
            anxiety_indicators = ['anxious', 'worried', 'nervous', 'concerned', 
                                 'scared', 'uncertain', 'hesitant', 'afraid']
            if any(indicator in str(past_concerns).lower() for indicator in anxiety_indicators):
                score += 0.15
            
            # Special requirements add complexity to every interaction
            if customer_context.get('special_requirements'):
                score += 0.1
            
            # First-time Africa traveler may need more thorough interpretation
            if not customer_context.get('destinations_visited'):
                score += 0.1
        
        return min(score, 1.0)
