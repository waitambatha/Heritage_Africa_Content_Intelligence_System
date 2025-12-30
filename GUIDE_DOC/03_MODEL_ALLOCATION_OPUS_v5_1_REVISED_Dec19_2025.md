# Heritage Africa Content Intelligence System
# 03: MODEL ALLOCATION **OPUS**
## Version 5.1 | December 19, 2025
## **ALL-OPUS ARCHITECTURE: Using Opus 4.5 Throughout with Effort Parameter Optimization**
## **UPDATED: Documented Emotional Complexity Markers Factor**

---

# DOCUMENT CONTROL

| Field | Value |
|-------|-------|
| Version | 5.1 |
| Previous | 5.0 (December 18, 2025) |
| Updated | December 19, 2025 |
| Status | Production Ready |
| Changes | Documented emotional complexity markers factor; aligned keyword lists with Document 04 implementation |

---

# DECEMBER 18 UPDATE: CUSTOMER CONTEXT AND EFFORT LEVEL

## The Enhancement

With the Customer Context System (Documents 27, 28, 28A) now integrated, the EvaluationAgent can use customer profile data to make smarter decisions about effort level. This doesn't replace question-based complexity assessmentâ€”it enhances it.

**Principle:** Customer Context doesn't automatically escalate effort. Instead, specific customer factors ADD to the complexity score when they indicate the customer needs extra care.

**Why This Makes Sense:**

A simple question like "What's the weather in March?" doesn't become complex just because we know the customer. But if that customer:
- Has spent $15,000 with us previously (high-value relationship)
- Has documented anxiety about travel
- Has special accessibility requirements
- Had a previous negative experience

...then even "simple" questions deserve more thoughtful handling. The stakes are higher, the context is richer, and the potential for missteps is greater.

**What This Changes:**

| Component | Before (v4.0) | After (v5.0) |
|-----------|---------------|--------------|
| EvaluationAgent complexity inputs | Question text, conversation history | Question text, conversation history, **customer profile** |
| Complexity factors | Question-based only | Question-based + customer-based |
| High-value customer handling | No special treatment | +0.1 to complexity score |
| Customer with past concerns | No special treatment | +0.15 to complexity score |
| Special requirements | No special treatment | +0.1 to complexity score |
| First-time Africa traveler | No special treatment | +0.1 to complexity score |

---

# DOCUMENT PURPOSE

This document specifies Heritage Africa's all-Opus architecture using Claude Opus 4.5 for all system components with intelligent effort parameter tuning to optimize quality and cost. This approach prioritizes reliability and systematic thoroughness while achieving cost efficiency through token reduction rather than model downgrading.

**CRITICAL DECISION:** Heritage Africa uses Opus 4.5 exclusively. No Sonnet. No Haiku. The reliability difference justifies the architectural simplicity.

---

# THE ALL-OPUS DECISION

## Why Opus Throughout

Heritage Africa's business depends on quality at every customer touchpoint. When customers are making five thousand to eight thousand dollar purchase decisions based on their experience with your AI system, the difference between systematic thoroughness and efficiency optimization directly affects conversion rates and revenue.

Opus 4.5's default mode is systematic thoroughness. When analyzing customer questions, Opus naturally considers multiple interpretations, explores edge cases, and refuses to make assumptions about what customers probably mean. When generating responses, Opus naturally addresses all relevant concerns comprehensively rather than optimizing for brevity. When producing content, Opus naturally maintains quality across long-form writing rather than degrading toward generic patterns.

This systematic approach is Opus's default behavior, not something that requires constant reinforcement or verification. You can depend on Opus to be thorough without needing to check whether it actually was thorough.

The alternative approach of using different models for different tasks creates complexity, uncertainty, and management overhead. You would need to constantly verify whether Sonnet's responses are actually complete, catch cases where Sonnet made reasonable-seeming assumptions that miss customer concerns, and spend review time fixing systematic issues rather than adding psychological insight.

Using Opus throughout eliminates this complexity. You have confidence that every component works with maximum capability. You don't wonder whether responses are incomplete. You don't second-guess architectural decisions. The peace of mind and reduced management overhead has real business value that's hard to quantify but very real in practice.

---

# EFFORT PARAMETER: THE COST EFFICIENCY MECHANISM

## How Effort Works

The effort parameter controls how much computational work Opus devotes to reasoning about your request. This isn't about response length or verbosity - it's about the depth and thoroughness of the reasoning process before and during generation.

At low effort, Opus processes requests more quickly with less extended reasoning, appropriate for straightforward tasks where the answer is relatively obvious.

At medium effort, Opus engages in moderate reasoning, suitable for most tasks that require thought but aren't extremely complex.

At high effort, Opus devotes maximum computational resources to reasoning deeply about the problem, exploring multiple approaches, and ensuring comprehensive thoroughness.

## The Token Efficiency Breakthrough

Here's why effort parameter makes all-Opus architecture economically viable: At medium effort, Opus 4.5 uses seventy-six percent fewer tokens than Sonnet 4.5 while matching quality on coding benchmarks. At high effort, Opus still uses forty-eight percent fewer tokens than Sonnet while exceeding Sonnet's capability.

This token efficiency comes from better reasoning, not from shorter responses. When Opus reasons more effectively, it arrives at good solutions faster, with less backtracking, redundant exploration, or verbose explanation. The responses are comprehensive but precise rather than comprehensive and wordy.

For Heritage Africa, this means Opus at medium effort might actually cost LESS per request than Sonnet would while providing superior quality and reliability. You're not paying a premium for Opus - you're getting better results for similar or lower cost when you account for token efficiency.

---

# HERITAGE AFRICA'S EFFORT ALLOCATION STRATEGY

## EvaluationAgent: Medium Effort Default, High for Complex Cases

The EvaluationAgent analyzes incoming customer questions and generates multiple interpretations. This requires sophisticated reasoning about ambiguity, customer psychology, and underlying concerns.

**Default: Medium Effort**

For seventy to eighty percent of customer questions that have clear primary interpretations with some secondary possibilities, medium effort provides the systematic analysis needed while using dramatically fewer tokens than even Sonnet would consume. Questions like "What vaccinations do I need for Tanzania?" or "Can I extend my trip to Kenya?" are straightforward enough that medium effort handles them excellently.

**Escalate to High Effort When:**

The complexity score exceeds 0.7, which can happen due to:

**Question-Based Factors:**
- Questions contain multiple ambiguous elements that interact in complex ways
- Customer psychology requires deep reasoning about unstated concerns
- Cultural or contextual factors make interpretation particularly nuanced
- The question impacts high-value decisions where interpretation accuracy is critical

**Customer-Based Factors (NEW in v5.0):**
- High-value customer (lifetime value > $10,000) â€” deserves extra care
- Customer has documented concerns/anxiety in their profile
- Customer has special requirements (accessibility, dietary, medical)
- First-time Africa traveler â€” may need more thorough interpretation

Example requiring high effort: "Is it safe for my family?" from a customer who:
- Has spent $12,000 with Heritage Africa previously
- Has noted concerns about "traveling with elderly parent" in past conversations
- Is planning their first trip to Africa

This question would score high on both question-based factors (safety + family = emotional complexity) AND customer-based factors (high-value + past concerns + first-timer), making high effort clearly appropriate.

**Implementation:**
```python
# EvaluationAgent with intelligent effort selection
def analyze_question(
    self, 
    question_text: str,
    customer_context: Optional[Dict] = None,
    conversation_history: Optional[List] = None
):
    # Assess complexity using both question and customer factors
    complexity_score = self._assess_complexity(
        question_text, 
        customer_context,
        conversation_history
    )
    
    if complexity_score > 0.7:
        effort_level = "high"
    else:
        effort_level = "medium"
    
    response = self.claude.call(
        agent_name='evaluation',
        effort=effort_level,
        system_prompt=evaluation_system_prompt,
        user_message=question_text
    )

def _assess_complexity(
    self, 
    question_text: str,
    customer_context: Optional[Dict] = None,
    conversation_history: Optional[List] = None
) -> float:
    """
    Assess question complexity for effort escalation.
    Returns score 0.0-1.0. Scores > 0.7 trigger high effort.
    
    Combines question-based factors with customer-based factors
    for smarter effort allocation.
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
    
    # Emotional complexity markers (can add up to +0.40)
    emotional_markers = ['feel', 'worried', 'afraid', 'nervous', 'excited',
                        'judge', 'welcome', 'ready']
    for marker in emotional_markers:
        if marker in text_lower:
            score += 0.05
    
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
```

---

## TravelAdvisorAgent: Consistent Medium Effort

Once the EvaluationAgent has established interpretations using Opus, the TravelAdvisorAgent generates responses that address those interpretations comprehensively. This is primarily execution quality - clear communication, comprehensive information delivery, and natural flow - rather than complex reasoning.

**Always: Medium Effort**

Medium effort provides the systematic thoroughness needed to address all interpretations without making assumptions about what can be skipped. The response generation benefits from Opus's reliability while using token efficiency from medium effort setting.

**Stay at Medium Effort Even for Complex Responses Because:**
The complex reasoning already happened in the EvaluationAgent. TravelAdvisorAgent receives established interpretations and needs to communicate comprehensively about those interpretations, which is straightforward even if the response is long. Medium effort handles this excellently while maintaining token efficiency.

**Customer Context Role in TravelAdvisorAgent:**
The TravelAdvisorAgent receives customer context to personalize responses, but this doesn't affect effort level. The agent uses customer preferences, booking history, and identified concerns to tailor the response content, not to change how hard it thinks about generating that content.

---

## WriterAgent: Content-Type Determines Effort

The WriterAgent creates content ranging from blog posts to mega articles to marketing emails. Different content types require different levels of reasoning depth.

**Medium Effort for Standard Content:**
Blog posts, emails, social media content, and most articles use medium effort. These require good writing but follow established patterns.

**High Effort for Strategic Content:**
Mega articles serving multiple audience segments, content that requires sophisticated narrative structure, or pieces with significant business impact escalate to high effort.

---

## Review Explainer: Low Effort

When human reviewers need explanations of AI decisions, the explainer uses low effort. These are brief, factual summaries rather than complex reasoning tasks.

---

# COMPLEXITY ASSESSMENT: COMPLETE FACTOR LIST

## Question-Based Factors

| Factor | Detection | Score Impact |
|--------|-----------|--------------|
| Multiple questions | `?` count > 1 or contains " and " | +0.2 |
| Identity/belonging signals | Keywords like "enough", "belong", "accept" | +0.3 |
| Family dynamics | Keywords like "husband", "wife", "children" | +0.15 |
| Emotional safety | "safe" + emotional words (feel, really, actually, worried, concerned) | +0.2 |
| Price justification | Keywords like "worth", "justify", "expensive" | +0.15 |
| Vague/open-ended | Keywords like "what should", "how do I" | +0.1 |
| Emotional complexity markers | Keywords: feel, worried, afraid, nervous, excited, judge, welcome, ready | +0.05 each (max +0.40) |
| Long conversation history | > 3 previous messages | +0.1 |

## Customer-Based Factors (NEW v5.0)

| Factor | Detection | Score Impact |
|--------|-----------|--------------|
| High-value customer | `total_lifetime_value` > $10,000 | +0.1 |
| Past anxiety/concerns | Anxiety indicators in `identified_concerns` (anxious, worried, nervous, concerned, scared, uncertain, hesitant, afraid) | +0.15 |
| Special requirements | `special_requirements` is non-empty | +0.1 |
| First-time Africa traveler | `destinations_visited` is empty | +0.1 |

## Scoring Examples

**Example 1: Simple question, new customer**
- "What vaccinations do I need for Tanzania?"
- No identity, family, safety, or price signals
- No customer context (new visitor)
- Score: 0.3 (base only) â†’ **Medium effort**

**Example 2: Complex question, unknown customer**
- "Is it safe for my family?"
- Safety signal (+0.2) + Family signal (+0.15)
- No customer context
- Score: 0.3 + 0.2 + 0.15 = 0.65 â†’ **Medium effort** (close to threshold)

**Example 3: Complex question, high-value returning customer**
- "Is it safe for my family?"
- Safety signal (+0.2) + Family signal (+0.15)
- Customer: $15K lifetime value (+0.1), past concern "worried about traveling with elderly mother" (+0.15)
- Score: 0.3 + 0.2 + 0.15 + 0.1 + 0.15 = 0.90 â†’ **High effort**

**Example 4: Simple question, anxious first-timer**
- "What should I pack?"
- Vague signal (+0.1)
- Customer: First trip to Africa (+0.1), noted "nervous about first international trip" (+0.15)
- Score: 0.3 + 0.1 + 0.1 + 0.15 = 0.65 â†’ **Medium effort** (extra care but not maximum)

---

# VERIFICATION CHECKLIST

Before launch, verify:

- [ ] All agents configured to use claude-opus-4.5-20250514
- [ ] Effort parameter specified for every agent type
- [ ] EvaluationAgent implements complexity assessment with BOTH question and customer factors
- [ ] EvaluationAgent receives customer_context from CustomerProfileService
- [ ] TravelAdvisorAgent uses consistent medium effort
- [ ] WriterAgent escalates to high effort for mega articles and strategic content
- [ ] Review Explainer uses low effort
- [ ] Cost monitoring tracks actual costs by agent and effort level
- [ ] Prompt caching enabled on all agents
- [ ] No references to Sonnet or Haiku anywhere in codebase

---

# SUCCESS METRICS

Monitor these metrics to validate all-Opus architecture with customer-aware effort:

**Token Efficiency:**
- Average tokens per EvaluationAgent request at medium effort (target: <4,000 total)
- Average tokens per EvaluationAgent request at high effort (target: <8,000 total)
- Percentage of requests using medium vs high effort (target: 70-80% medium)

**Customer-Aware Escalation:**
- Percentage of high-effort calls that involve returning customers (track)
- Conversion rate for high-value customers receiving high-effort analysis (compare to medium-effort)
- Customer satisfaction correlation with effort level (measure if possible)

**Cost Performance:**
- Actual monthly cost per ten thousand inquiries (target: <$600)
- Cache hit rate (target: >60% for frequent questions)
- Cost per booking conversion (track as conversion funnel metric)

---

# IMPLEMENTATION DEPENDENCIES

**This document requires:**
- **Document 04 (EvaluationAgent):** Must update `_assess_complexity()` to accept and use customer_context
- **Document 27 (CustomerProfileService):** Must provide `total_lifetime_value`, `identified_concerns`, `special_requirements`, `destinations_visited`
- **N8N Workflow:** Must pass customer_context from CustomerProfileService to EvaluationAgent

**This document is required by:**
- **Document 04 (EvaluationAgent):** Uses effort parameter specification
- **Document 05 (TravelAdvisorAgent):** Uses effort parameter specification

---

*Document created: December 3, 2025*
*Document updated: December 19, 2025*
*Version: 5.1*
*Change: Documented emotional complexity markers factor; aligned keyword lists with Document 04 implementation*
