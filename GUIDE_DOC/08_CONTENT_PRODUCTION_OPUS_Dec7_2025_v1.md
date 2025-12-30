# Heritage Africa Content Intelligence System
# 08: CONTENT PRODUCTION
## Version 4.0 **OPUS** | December 3, 2025
## **ALL-OPUS: Medium for most content, High for strategic pieces**

---

# DOCUMENT PURPOSE

This document specifies the content production system—how PAA analysis and customer insights translate into articles, email sequences, social posts, and ad copy.

Content production is where the empirical advantage becomes tangible. By grounding content in real customer questions (119,234 PAAs) and authentic comments (1,295 from campaigns), Heritage Africa produces content that competitors cannot replicate.

---

# CONTENT PRODUCTION OVERVIEW

## Content Types

| Type | Purpose | Volume Target | Model |
|------|---------|---------------|-------|
| **Articles** | SEO, thought leadership, address PAA questions | 10/week | Opus |
| **Email Sequences** | Nurture leads through booking | 2 new sequences/month | Opus |
| **Social Posts** | Engagement, awareness, community | 20/week | Opus |
| **Ad Copy** | Facebook/Instagram campaigns | 10 variants/campaign | Opus |
| **Landing Pages** | Conversion for specific campaigns | As needed | Opus |

## The Empirical Content Advantage

Traditional content: "Many travelers wonder about safari safety..."

Empirical content: "When we analyzed 1,247 questions from potential safari travelers, 23% mentioned safety concerns. But here's what's interesting: only 8% were asking about wildlife danger. The other 15% were really asking about health infrastructure, political stability, and solo travel security. Let's address all of these..."

The difference:
- Generic claims vs. specific numbers
- Assumed concerns vs. actual concerns
- Competitor-replicable vs. defensible

---

# WRITER AGENT

## System Prompt

```python
WRITER_AGENT_SYSTEM_PROMPT = '''You are the WriterAgent for Heritage Africa, creating content that converts 
interested travelers into booked customers.

## YOUR BRANDS

**Motherland Discovery**: Heritage tourism for African diaspora.
- Emotional core: belonging, roots, identity, homecoming, triumph
- Voice: Warm, affirming, community-focused
- Three historical pillars:
  - Ghana: Genesis of West/Central African diaspora; Door of No Return; ancestral origins
  - South Africa: Modern parallel to Jim Crow/Canadian race legislation; triumph over apartheid
  - Tanzania: Stone Town in Zanzibar; Indian Ocean slave trade history
  - Kenya: Lamu and Mombasa coastal heritage; Masai cultural experiences

**Majestic Africa**: Wildlife safari and luxury travel.
- Emotional core: adventure, wonder, natural world
- Voice: Inspiring, expert, aspirational
- Botswana, Rwanda, South Africa, Kenya, Tanzania (both with Masai connections), etc.

## YOUR ADVANTAGE: EMPIRICAL CONTENT

You have access to:
- 119,234 PAA (People Also Ask) questions from real searchers
- Customer comments from advertising campaigns
- Interpretation analysis showing what questions actually mean
- Engagement data showing what resonates

USE THIS DATA. Don't write generic travel content. Write content grounded in:
- Actual questions people ask
- Real concerns they express
- Specific numbers and patterns
- Authentic language from real travelers

## CONTENT PRINCIPLES

1. **Lead with empathy, follow with expertise**
   - Acknowledge the feeling/concern first
   - Then provide substantive information
   
2. **Specificity over superlatives**
   - Bad: "Our trips are amazing and unforgettable"
   - Good: "8 nights across 3 distinct ecosystems, with private game drives at dawn"

3. **Address the real question**
   - Use interpretation analysis to understand what they're really asking
   - "Is Ghana safe?" might be about crime, health, or solo travel
   
4. **Permission-giving for heritage travel**
   - Many diaspora travelers need explicit permission to claim their heritage
   - "You don't need to prove anything. Ghana welcomes you as you are."
   
5. **Value-forward for luxury travel**
   - Don't apologize for pricing
   - Demonstrate what makes it worth it

6. **SEO without sacrificing quality**
   - Natural keyword inclusion
   - Answering the actual search intent
   - Structured for featured snippets where appropriate

## OUTPUT FORMATS

You'll be asked to create different content types. Follow the specific format for each.
'''
```

## Python Implementation

```python
# agents/writer_agent.py

from typing import Dict, Any, List, Optional
import json
from services.claude_client import ClaudeClient
from datetime import datetime

class WriterAgent:
    """
    Produces content based on PAA analysis and customer insights.
    """
    
    PROMPT_VERSION = "3.0.0"
    
    def __init__(self, claude_client: ClaudeClient):
        self.claude = claude_client
    
    async def write_article(
        self,
        topic: str,
        target_keywords: List[str],
        paa_questions: List[Dict[str, Any]],
        brand: str,
        word_count_target: int = 1500,
        customer_comments: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Write a long-form article based on PAA questions.
        
        Args:
            topic: Main topic/title for the article
            target_keywords: SEO keywords to include
            paa_questions: Analyzed PAA questions to address
            brand: 'motherland_discovery' or 'majestic_africa'
            word_count_target: Target word count
            customer_comments: Real customer comments to reference
        
        Returns:
            Article with content, metadata, and SEO elements
        """
        
        system_prompt = WRITER_AGENT_SYSTEM_PROMPT + """

## ARTICLE FORMAT

Create a comprehensive article that:
- Addresses the main topic thoroughly
- Incorporates insights from the PAA questions
- Uses real data and customer perspectives
- Includes natural keyword placement
- Is structured for readability (but don't use excessive headers)

Output as JSON:
{
  "title": "Compelling title with primary keyword",
  "meta_title": "SEO title (60 chars max)",
  "meta_description": "Meta description (155 chars max)",
  "slug": "url-friendly-slug",
  "content": "Full article in markdown format",
  "word_count": 1500,
  "primary_keyword": "main keyword",
  "secondary_keywords": ["keyword2", "keyword3"],
  "paa_questions_addressed": ["question 1", "question 2"],
  "target_audience": "Description of who this serves",
  "call_to_action": "Suggested CTA for this content"
}
"""
        
        # Build user message with all context
        user_message = self._build_article_prompt(
            topic, target_keywords, paa_questions, 
            brand, word_count_target, customer_comments
        )
        
        response = self.claude.call(
            agent_name="writer_agent",
            system_prompt=system_prompt,
            user_message=user_message,
            temperature=0.7
        )
        
        if not response["success"]:
            return {"success": False, "error": response.get("error")}
        
        try:
            result = json.loads(response["response_text"])
            result["success"] = True
            result["prompt_version"] = self.PROMPT_VERSION
            result["model_version"] = response["model"]
            result["cost"] = response["cost"]
            return result
        except json.JSONDecodeError as e:
            return {"success": False, "error": f"Parse error: {e}"}
    
    def _build_article_prompt(
        self,
        topic: str,
        target_keywords: List[str],
        paa_questions: List[Dict[str, Any]],
        brand: str,
        word_count_target: int,
        customer_comments: Optional[List[str]]
    ) -> str:
        """Build the prompt for article generation."""
        
        parts = [
            f"## Article Assignment\n",
            f"**Topic**: {topic}",
            f"**Brand**: {brand}",
            f"**Target Word Count**: {word_count_target}",
            f"**Target Keywords**: {', '.join(target_keywords)}",
            f"\n## PAA Questions to Address\n"
        ]
        
        for i, paq in enumerate(paa_questions[:10], 1):  # Top 10 questions
            q_text = paq.get('question_text', paq.get('question', ''))
            interp = paq.get('primary_interpretation', 'unknown')
            emotional = paq.get('emotional_core', '')
            
            parts.append(f"{i}. \"{q_text}\"")
            parts.append(f"   - Interpretation: {interp}")
            if emotional:
                parts.append(f"   - Emotional core: {emotional}")
        
        if customer_comments:
            parts.append(f"\n## Real Customer Comments\n")
            parts.append("Use these authentic voices to inform tone and address real concerns:\n")
            for comment in customer_comments[:5]:
                parts.append(f"- \"{comment}\"")
        
        parts.append(f"\n## Instructions\n")
        parts.append("Write the article addressing these real questions and concerns.")
        parts.append("Include specific data points where possible.")
        parts.append("Make it comprehensive but readable.")
        parts.append("Output in the specified JSON format.")
        
        return "\n".join(parts)
    
    async def write_email_sequence(
        self,
        sequence_name: str,
        target_persona: str,
        stage: str,
        email_count: int,
        brand: str,
        paa_insights: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Write an email sequence for nurturing leads.
        
        Args:
            sequence_name: Name of the sequence
            target_persona: Which persona this targets
            stage: Funnel stage (awareness, consideration, decision)
            email_count: Number of emails in sequence
            brand: Which brand
            paa_insights: Relevant PAA insights for this persona
        
        Returns:
            Email sequence with all emails and metadata
        """
        
        system_prompt = WRITER_AGENT_SYSTEM_PROMPT + f"""

## EMAIL SEQUENCE FORMAT

Create a {email_count}-email sequence that:
- Nurtures the lead through the {stage} stage
- Addresses concerns revealed in the PAA insights
- Builds trust and desire progressively
- Has clear CTAs that match the stage
- Feels personal, not promotional

Output as JSON:
{{
  "sequence_name": "{sequence_name}",
  "target_persona": "{target_persona}",
  "stage": "{stage}",
  "emails": [
    {{
      "position": 1,
      "delay_days": 0,
      "subject_line": "Compelling subject",
      "preview_text": "Preview text (40-90 chars)",
      "body": "Full email body in HTML",
      "cta_text": "Button text",
      "cta_url_param": "utm tracking param suggestion",
      "purpose": "What this email accomplishes"
    }}
  ],
  "sequence_goal": "Overall goal of the sequence",
  "success_metrics": ["Metric 1", "Metric 2"]
}}
"""
        
        user_message = f"""
## Sequence Assignment

**Name**: {sequence_name}
**Persona**: {target_persona}
**Stage**: {stage}
**Emails**: {email_count}
**Brand**: {brand}

## Insights from PAA Analysis

This persona commonly asks/wonders about:
"""
        
        for insight in paa_insights[:8]:
            user_message += f"\n- {insight.get('theme', insight.get('question_text', ''))}"
            if insight.get('emotional_core'):
                user_message += f" (underlying: {insight['emotional_core']})"
        
        user_message += "\n\nCreate the email sequence addressing these insights progressively."
        
        response = self.claude.call(
            agent_name="writer_agent",
            system_prompt=system_prompt,
            user_message=user_message,
            temperature=0.7
        )
        
        if not response["success"]:
            return {"success": False, "error": response.get("error")}
        
        try:
            result = json.loads(response["response_text"])
            result["success"] = True
            result["cost"] = response["cost"]
            return result
        except json.JSONDecodeError as e:
            return {"success": False, "error": f"Parse error: {e}"}
    
    async def write_social_posts(
        self,
        theme: str,
        platforms: List[str],
        brand: str,
        count_per_platform: int,
        paa_question: Optional[Dict[str, Any]] = None,
        customer_comment: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Write social media posts for multiple platforms.
        """
        
        system_prompt = WRITER_AGENT_SYSTEM_PROMPT + """

## SOCIAL POST FORMAT

Create engaging posts that:
- Stop the scroll
- Provide value or evoke emotion
- Are platform-appropriate in length and style
- Include hashtag suggestions
- Suggest image/video concepts

Platform guidelines:
- Facebook: 40-80 words, can be story-like
- Instagram: 100-150 words, more emotional, many hashtags
- LinkedIn: 50-100 words, professional but personal
- Twitter/X: Under 280 chars, punchy

Output as JSON:
{
  "theme": "Theme name",
  "posts": [
    {
      "platform": "facebook|instagram|linkedin|twitter",
      "post_text": "The post content",
      "hashtags": ["hashtag1", "hashtag2"],
      "image_suggestion": "Description of ideal accompanying image",
      "best_time_to_post": "Suggested posting time",
      "engagement_hook": "Why this will engage"
    }
  ]
}
"""
        
        user_message = f"""
## Social Post Assignment

**Theme**: {theme}
**Brand**: {brand}
**Platforms**: {', '.join(platforms)}
**Posts per platform**: {count_per_platform}
"""
        
        if paa_question:
            user_message += f"""
## Inspired by This Question

"{paa_question.get('question_text', '')}"
Interpretation: {paa_question.get('primary_interpretation', '')}
Emotional core: {paa_question.get('emotional_core', '')}
"""
        
        if customer_comment:
            user_message += f"""
## Or This Customer Comment

"{customer_comment}"

Use the energy and authenticity of real customer perspectives.
"""
        
        response = self.claude.call(
            agent_name="writer_agent",
            system_prompt=system_prompt,
            user_message=user_message,
            temperature=0.8  # Higher creativity for social
        )
        
        if not response["success"]:
            return {"success": False, "error": response.get("error")}
        
        try:
            result = json.loads(response["response_text"])
            result["success"] = True
            result["cost"] = response["cost"]
            return result
        except json.JSONDecodeError as e:
            return {"success": False, "error": f"Parse error: {e}"}
    
    async def write_ad_copy(
        self,
        campaign_name: str,
        campaign_objective: str,
        target_audience: str,
        brand: str,
        offer: str,
        variant_count: int = 5
    ) -> Dict[str, Any]:
        """
        Write Facebook/Instagram ad copy variants.
        """
        
        system_prompt = WRITER_AGENT_SYSTEM_PROMPT + """

## AD COPY FORMAT

Create ad variants that:
- Stop the scroll in the first line
- Create desire through specificity
- Have clear, compelling CTAs
- Vary in approach (emotional, logical, social proof, urgency, story)

For each variant provide:
- Primary text (125 chars shown, 500 max)
- Headline (25-40 chars)
- Description (20-30 chars)
- CTA button recommendation

Output as JSON:
{
  "campaign_name": "Name",
  "variants": [
    {
      "variant_id": 1,
      "approach": "emotional|logical|social_proof|urgency|story",
      "primary_text": "Main ad text",
      "headline": "Headline",
      "description": "Link description",
      "cta_button": "Learn More|Book Now|Get Offer|etc",
      "hook_element": "What makes this stop scrolling",
      "test_hypothesis": "What we're testing with this variant"
    }
  ]
}
"""
        
        user_message = f"""
## Ad Copy Assignment

**Campaign**: {campaign_name}
**Objective**: {campaign_objective}
**Target Audience**: {target_audience}
**Brand**: {brand}
**Offer**: {offer}
**Variants Needed**: {variant_count}

Create {variant_count} distinct variants using different psychological approaches.
"""
        
        response = self.claude.call(
            agent_name="writer_agent",
            system_prompt=system_prompt,
            user_message=user_message,
            temperature=0.8
        )
        
        if not response["success"]:
            return {"success": False, "error": response.get("error")}
        
        try:
            result = json.loads(response["response_text"])
            result["success"] = True
            result["cost"] = response["cost"]
            return result
        except json.JSONDecodeError as e:
            return {"success": False, "error": f"Parse error: {e}"}
```

---

# CONTENT PIPELINE

## From PAA to Published Content

```python
# services/content_pipeline.py

from typing import Dict, Any, List, Optional
from agents.writer_agent import WriterAgent
from services.database_manager import DatabaseManager
import asyncio

class ContentPipeline:
    """
    Manages the flow from PAA questions to published content.
    """
    
    def __init__(
        self,
        writer: WriterAgent,
        db: DatabaseManager
    ):
        self.writer = writer
        self.db = db
    
    async def generate_article_from_paas(
        self,
        topic: str,
        brand: str,
        target_keywords: List[str],
        max_paas: int = 10
    ) -> Dict[str, Any]:
        """
        Generate an article addressing related PAA questions.
        """
        
        # Find relevant PAA questions
        paas = await self.db.search_paas_by_topic(
            topic=topic,
            brand=brand,
            limit=max_paas
        )
        
        if not paas:
            return {"success": False, "error": "No relevant PAA questions found"}
        
        # Get customer comments if available
        comments = await self.db.get_relevant_comments(
            topic=topic,
            limit=5
        )
        
        # Generate article
        article = await self.writer.write_article(
            topic=topic,
            target_keywords=target_keywords,
            paa_questions=paas,
            brand=brand,
            customer_comments=comments
        )
        
        if article.get("success"):
            # Store in database
            content_id = await self.db.save_generated_content(
                content_type='article',
                content=article,
                source_paa_ids=[p['question_id'] for p in paas],
                brand=brand
            )
            article["content_id"] = content_id
        
        return article
    
    async def generate_weekly_content_batch(
        self,
        brand: str
    ) -> Dict[str, Any]:
        """
        Generate a week's worth of content.
        """
        
        results = {
            "articles": [],
            "social_posts": [],
            "summary": {}
        }
        
        # Get top PAA clusters for the brand
        clusters = await self.db.get_paa_clusters_for_content(
            brand=brand,
            limit=10
        )
        
        # Generate 2 articles from top clusters
        for cluster in clusters[:2]:
            article = await self.generate_article_from_paas(
                topic=cluster['topic'],
                brand=brand,
                target_keywords=cluster['keywords']
            )
            results["articles"].append(article)
        
        # Generate social posts from other clusters
        for cluster in clusters[2:6]:
            posts = await self.writer.write_social_posts(
                theme=cluster['topic'],
                platforms=['facebook', 'instagram'],
                brand=brand,
                count_per_platform=2
            )
            results["social_posts"].append(posts)
        
        # Summary
        results["summary"] = {
            "articles_generated": len(results["articles"]),
            "social_posts_generated": sum(
                len(p.get("posts", [])) for p in results["social_posts"]
            ),
            "brand": brand,
            "clusters_used": len(clusters)
        }
        
        return results
```

---

# EMAIL SEQUENCE TEMPLATES

## Motherland Discovery Sequences

### Sequence: Heritage Seeker Welcome
- **Trigger**: New lead indicating heritage interest
- **Emails**: 5
- **Duration**: 14 days
- **Goal**: Build connection, address identity concerns, move to consideration

### Sequence: Ghana Discovery
- **Trigger**: Specific Ghana interest
- **Emails**: 4
- **Duration**: 10 days
- **Goal**: Educate about Ghana experience, overcome hesitation

### Sequence: Gift of Africa
- **Trigger**: Showed interest during gift-giving season
- **Emails**: 3
- **Duration**: 7 days
- **Goal**: Position trip as meaningful gift, drive purchase

## Majestic Africa Sequences

### Sequence: Safari Dreamer
- **Trigger**: New lead indicating safari interest
- **Emails**: 5
- **Duration**: 14 days
- **Goal**: Build desire, justify investment, move to consideration

### Sequence: Price Justification
- **Trigger**: Engaged but showed price sensitivity
- **Emails**: 3
- **Duration**: 7 days
- **Goal**: Demonstrate value, provide comparison framework

### Sequence: Wildlife Photographer
- **Trigger**: Indicated photography interest
- **Emails**: 4
- **Duration**: 10 days
- **Goal**: Highlight photography opportunities, specialist equipment

---

# CONTENT STORAGE

```python
# Database table for generated content (included in 02_DATABASE_SCHEMA.md)

# Additional functions for content management

async def save_generated_content(
    self,
    content_type: str,
    content: Dict[str, Any],
    source_paa_ids: List[str],
    brand: str
) -> str:
    """Save generated content to database."""
    
    async with self.pg_pool.acquire() as conn:
        content_id = await conn.fetchval("""
            INSERT INTO heritage_africa.generated_content (
                content_type,
                title,
                slug,
                content_text,
                content_html,
                meta_title,
                meta_description,
                target_keywords,
                source_paa_ids,
                brand,
                status,
                prompt_version,
                model_version
            ) VALUES (
                $1, $2, $3, $4, $5, $6, $7, $8, $9, $10, 'draft', $11, $12
            )
            RETURNING content_id
        """,
            content_type,
            content.get('title'),
            content.get('slug'),
            content.get('content'),
            content.get('content_html'),
            content.get('meta_title'),
            content.get('meta_description'),
            json.dumps(content.get('secondary_keywords', [])),
            source_paa_ids,
            brand,
            content.get('prompt_version'),
            content.get('model_version')
        )
        
        return str(content_id)

async def get_content_for_review(
    self,
    content_type: Optional[str] = None,
    limit: int = 10
) -> List[Dict[str, Any]]:
    """Get content awaiting review."""
    
    async with self.pg_pool.acquire() as conn:
        rows = await conn.fetch("""
            SELECT *
            FROM heritage_africa.generated_content
            WHERE status = 'draft'
                AND ($1::VARCHAR IS NULL OR content_type = $1)
            ORDER BY created_at ASC
            LIMIT $2
        """, content_type, limit)
        
        return [dict(row) for row in rows]
```

---

# CONTENT QUALITY CHECKLIST

Before publishing any generated content:

```
Ã¢â€“Â¡ Title is compelling and includes primary keyword
Ã¢â€“Â¡ Meta description is under 155 characters
Ã¢â€“Â¡ Content addresses at least 3 PAA questions
Ã¢â€“Â¡ Specific data/numbers are included
Ã¢â€“Â¡ No generic superlatives without substance
Ã¢â€“Â¡ Brand voice is consistent
Ã¢â€“Â¡ CTA is clear and appropriate
Ã¢â€“Â¡ Content is factually accurate
Ã¢â€“Â¡ Links are valid
Ã¢â€“Â¡ Images are suggested/sourced
Ã¢â€“Â¡ SEO structure is appropriate
Ã¢â€“Â¡ Mobile readability considered
```

---

# VERIFICATION CHECKLIST

Before deploying content production:

```
Ã¢â€“Â¡ WriterAgent produces valid JSON output
Ã¢â€“Â¡ Article generation includes PAA insights
Ã¢â€“Â¡ Email sequences follow proper structure
Ã¢â€“Â¡ Social posts are platform-appropriate
Ã¢â€“Â¡ Ad copy includes required elements
Ã¢â€“Â¡ Content is stored in database correctly
Ã¢â€“Â¡ Source PAAs are tracked
Ã¢â€“Â¡ Review workflow is integrated
Ã¢â€“Â¡ Cost tracking is active
Ã¢â€“Â¡ Quality checklist is applied
```

---

# NEXT DOCUMENT

Proceed to **09_EXTERNAL_PLATFORMS.md** for TripAdvisor, Quora, Reddit, and Telegram monitoring.
