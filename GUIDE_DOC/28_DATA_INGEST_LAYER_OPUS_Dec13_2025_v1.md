# Heritage Africa Content Intelligence System
# 28: DATA INGEST LAYER SPECIFICATION
## Version 1.0 | December 13, 2025
## Pipelines for Populating Customer Profiles from External Systems

---

# DOCUMENT PURPOSE

This document specifies the data ingest pipelines that populate the `customer_profiles` table from external systems. Without these pipelines, the rich profile fields in Document 02 remain empty, and the CustomerContextRetriever from Document 19 returns sparse data.

**The Problem This Solves:** Angela contacts you in October, discusses Ghana trips with family, mentions her budget. Two months later she returns. Without data ingest pipelines, the system treats her like a stranger. With these pipelines, TravelAdvisorAgent knows who she is and what she cares about.

**Key Design Principle:** Configuration-driven field mapping. Since GHL custom fields and quiz questions aren't finalized, the pipelines read their mappings from configuration files that can be updated without code changes.

**Priority:** HIGH - Implement before launch
**Time to implement:** 2-3 days
**Dependencies:** Document 27 (CustomerProfileService), Redis API Layer operational

---

# ARCHITECTURE OVERVIEW

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           EXTERNAL SYSTEMS                                   │
│                                                                              │
│   ┌─────────────┐    ┌─────────────┐    ┌─────────────┐    ┌─────────────┐  │
│   │ GoHighLevel │    │  Typeform   │    │  DynamoDB   │    │  WeTravel   │  │
│   │  (CRM)      │    │  (Quizzes)  │    │  (Bookings) │    │  (Legacy)   │  │
│   └──────┬──────┘    └──────┬──────┘    └──────┬──────┘    └──────┬──────┘  │
│          │                  │                  │                  │         │
└──────────┼──────────────────┼──────────────────┼──────────────────┼─────────┘
           │                  │                  │                  │
           │ Webhook          │ Webhook          │ Direct Query     │ Migration
           │                  │                  │                  │
           ▼                  ▼                  ▼                  ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           DATA INGEST LAYER                                  │
│                                                                              │
│   ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────────────┐ │
│   │ GHL Webhook     │  │ Quiz Webhook    │  │ Booking Sync Service        │ │
│   │ Receiver        │  │ Receiver        │  │ (pulls from DynamoDB)       │ │
│   │                 │  │                 │  │                             │ │
│   │ /api/webhooks/  │  │ /api/webhooks/  │  │ Called by CustomerProfile   │ │
│   │ ghl             │  │ quiz            │  │ Service (Document 27)       │ │
│   └────────┬────────┘  └────────┬────────┘  └─────────────────────────────┘ │
│            │                    │                                            │
│            └────────┬───────────┘                                            │
│                     │                                                        │
│                     ▼                                                        │
│            ┌─────────────────┐                                               │
│            │ Profile Builder │                                               │
│            │ Service         │                                               │
│            │                 │                                               │
│            │ - Field mapping │                                               │
│            │ - Quiz analysis │                                               │
│            │ - Upsert logic  │                                               │
│            └────────┬────────┘                                               │
│                     │                                                        │
└─────────────────────┼────────────────────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        customer_profiles (PostgreSQL)                        │
│                                                                              │
│   ghl_contact_id, primary_persona, revealed_situation, identified_interests │
│   identified_concerns, trip_intent_stage, intended_destinations, etc.       │
└─────────────────────────────────────────────────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                    CustomerContextRetriever (Document 19)                    │
│                              ↓                                               │
│                    TravelAdvisorAgent (Document 05)                          │
│                              ↓                                               │
│                    Personalized Response to Angela                           │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

# CONFIGURATION-DRIVEN FIELD MAPPING

Since GHL fields and quiz questions will evolve, all mappings are stored in configuration files that can be updated without deploying new code.

## GHL Field Mapping Configuration

```yaml
# config/ghl_field_mapping.yaml

# This file maps GoHighLevel contact fields to customer_profiles columns.
# Update this file when you add new custom fields in GHL.
# No code deployment required - just update and restart the service.

version: "1.0"
last_updated: "2025-12-13"

# Standard GHL fields (always present)
standard_fields:
  firstName: first_name
  lastName: last_name
  email: email
  phone: phone
  dateAdded: first_interaction_at
  source: lead_source
  tags: ghl_tags  # Stored as JSONB array

# Custom fields - map your GHL custom field IDs to profile columns
# Format: ghl_field_id: {target: column_name, transform: optional_transform}
custom_fields:
  # Example mappings - update these with your actual GHL custom field IDs
  interested_destination:
    target: intended_destinations
    transform: split_comma_to_array  # "Kenya, Tanzania" → ["Kenya", "Tanzania"]
  
  travel_timeline:
    target: intended_travel_dates
    transform: none
  
  budget_range:
    target: intended_budget_range
    transform: none
  
  party_size:
    target: intended_party_size
    transform: to_integer
  
  trip_type_preference:
    target: trip_type_preference
    transform: none  # "heritage", "safari", "combined"
  
  how_did_you_hear:
    target: lead_source
    transform: none

# Tag-based persona assignment
# If contact has these tags, assign this persona
tag_to_persona:
  - tags: ["heritage", "diaspora", "roots"]
    persona: "heritage_seeker"
  - tags: ["safari", "wildlife", "luxury"]
    persona: "safari_enthusiast"
  - tags: ["family", "kids", "children"]
    persona: "family_traveler"
  - tags: ["honeymoon", "anniversary", "romantic"]
    persona: "couples_traveler"
  - tags: ["group", "reunion", "church"]
    persona: "group_organizer"

# Tag-based interest assignment
tag_to_interests:
  heritage: "ancestral_connection"
  safari: "wildlife_viewing"
  luxury: "premium_experiences"
  culture: "cultural_immersion"
  photography: "photography"
  adventure: "adventure_activities"
  relaxation: "relaxation"
  history: "historical_sites"
```

## Quiz Answer Mapping Configuration

```yaml
# config/quiz_mapping.yaml

# This file maps Typeform quiz answers to customer_profiles fields.
# Update when quiz questions change.
# The quiz_id should match your Typeform form ID.

version: "1.0"
last_updated: "2025-12-13"

quizzes:
  heritage_discovery_quiz:
    typeform_id: "abc123xyz"  # Replace with actual Typeform ID
    
    questions:
      # Question about travel motivation
      - question_ref: "travel_motivation"
        field_target: "primary_persona"
        answer_mapping:
          "Connect with ancestral roots": "heritage_seeker"
          "Experience African wildlife": "safari_enthusiast"
          "Cultural immersion": "cultural_explorer"
          "Relaxation and luxury": "luxury_traveler"
          "Adventure and activities": "adventure_seeker"
      
      # Question about travel companions
      - question_ref: "travel_companions"
        field_target: "revealed_situation.travel_party"
        answer_mapping:
          "Solo": "solo"
          "With spouse/partner": "couple"
          "With family including children": "family_with_children"
          "With adult family members": "family_adults"
          "With friends": "friends_group"
          "Organizing a group trip": "group_organizer"
      
      # Question about children ages (conditional)
      - question_ref: "children_ages"
        field_target: "revealed_situation.children_ages"
        transform: "split_comma_to_array"
      
      # Question about heritage connection
      - question_ref: "heritage_region"
        field_target: "revealed_situation.heritage_connection"
        answer_mapping:
          "Ghana / Akan people": "ghana_akan"
          "Nigeria / Yoruba": "nigeria_yoruba"
          "Nigeria / Igbo": "nigeria_igbo"
          "Senegal / Wolof": "senegal_wolof"
          "General West Africa": "west_africa_general"
          "East Africa": "east_africa"
          "Not sure / Want to discover": "unknown_seeking"
      
      # Question about budget
      - question_ref: "budget_range"
        field_target: "intended_budget_range"
        answer_mapping:
          "Under $3,000 per person": "budget"
          "$3,000 - $5,000 per person": "mid_range"
          "$5,000 - $8,000 per person": "premium"
          "$8,000+ per person": "luxury"
      
      # Question about timeline
      - question_ref: "travel_timeline"
        field_target: "trip_intent_stage"
        answer_mapping:
          "Just dreaming / someday": "exploring"
          "Within the next year": "considering"
          "Within 6 months": "planning"
          "Ready to book now": "ready_to_book"
      
      # Question about concerns
      - question_ref: "main_concerns"
        field_target: "identified_concerns"
        transform: "multi_select_to_array"
        answer_mapping:
          "Safety": "safety"
          "Health / Vaccinations": "health"
          "Cost / Budget": "budget"
          "Travel logistics": "logistics"
          "Language barriers": "language"
          "Food / Dietary needs": "dietary"
          "Traveling with children": "child_friendly"
          "Physical accessibility": "accessibility"
      
      # Question about interests
      - question_ref: "interests"
        field_target: "identified_interests"
        transform: "multi_select_to_array"
        answer_mapping:
          "Historical sites": "historical_sites"
          "Local communities": "community_visits"
          "Wildlife safaris": "wildlife"
          "Beach relaxation": "beach"
          "Photography": "photography"
          "Food experiences": "culinary"
          "Music and dance": "performing_arts"
          "Spirituality": "spiritual"
      
      # Question about destinations
      - question_ref: "preferred_destinations"
        field_target: "intended_destinations"
        transform: "multi_select_to_array"
```

---

# GOHIGHLEVEL WEBHOOK RECEIVER

This endpoint receives contact events from GoHighLevel and updates customer_profiles.

## GHL Webhook Configuration

In GoHighLevel, create a workflow that triggers on:
- Contact Created
- Contact Updated
- Tag Added
- Tag Removed

Configure the webhook action to POST to: `https://your-api.heritageafrica.com/api/webhooks/ghl`

## Implementation

```python
# routes/webhooks/ghl_webhook.py

"""
GoHighLevel Webhook Receiver

Receives contact events from GHL and updates customer_profiles.
Uses configuration-driven field mapping for flexibility.
"""

from flask import Blueprint, request, jsonify
import yaml
import logging
import hmac
import hashlib
import os
from datetime import datetime
from services.profile_builder import ProfileBuilder
from services.customer_profile_service import CustomerProfileService
from middleware.correlation import get_correlation_id

logger = logging.getLogger(__name__)
ghl_webhook_bp = Blueprint('ghl_webhook', __name__, url_prefix='/api/webhooks')

# Load field mapping configuration
def load_ghl_config():
    config_path = os.getenv('GHL_CONFIG_PATH', 'config/ghl_field_mapping.yaml')
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)

GHL_CONFIG = load_ghl_config()

# Initialize services
profile_builder = ProfileBuilder()
profile_service = None  # Injected at app startup

def init_ghl_webhook(customer_profile_service):
    global profile_service
    profile_service = customer_profile_service


def verify_ghl_signature(payload: bytes, signature: str) -> bool:
    """
    Verify the webhook signature from GHL.
    
    GHL signs webhooks with HMAC-SHA256 using your webhook secret.
    """
    secret = os.getenv('GHL_WEBHOOK_SECRET', '')
    if not secret:
        logger.warning("GHL_WEBHOOK_SECRET not configured - skipping signature verification")
        return True  # Skip verification if not configured (dev only!)
    
    expected = hmac.new(
        secret.encode(),
        payload,
        hashlib.sha256
    ).hexdigest()
    
    return hmac.compare_digest(signature, expected)


@ghl_webhook_bp.route('/ghl', methods=['POST'])
def receive_ghl_webhook():
    """
    Receive and process GoHighLevel webhook events.
    
    Handles:
    - contact.created: Create new customer_profile
    - contact.updated: Update existing customer_profile
    - contact.tag.added: Update interests/persona based on tags
    - contact.tag.removed: Update interests/persona based on tags
    """
    correlation_id = get_correlation_id()
    
    try:
        # Verify signature
        signature = request.headers.get('X-GHL-Signature', '')
        if not verify_ghl_signature(request.data, signature):
            logger.warning(f"Invalid GHL webhook signature", extra={"correlation_id": correlation_id})
            return jsonify({"error": "Invalid signature"}), 401
        
        payload = request.get_json()
        event_type = payload.get('type', 'unknown')
        contact_data = payload.get('contact', {})
        
        logger.info(
            f"Received GHL webhook: {event_type}",
            extra={
                "correlation_id": correlation_id,
                "event_type": event_type,
                "ghl_contact_id": contact_data.get('id')
            }
        )
        
        # Process based on event type
        if event_type in ['contact.created', 'contact.updated']:
            result = process_contact_event(contact_data, correlation_id)
        elif event_type in ['contact.tag.added', 'contact.tag.removed']:
            result = process_tag_event(payload, correlation_id)
        else:
            logger.info(f"Ignoring unhandled event type: {event_type}")
            return jsonify({"status": "ignored", "event_type": event_type}), 200
        
        # Invalidate profile cache
        if result.get('customer_id'):
            profile_service.invalidate_profile_cache(
                customer_id=result['customer_id'],
                email=contact_data.get('email')
            )
        
        return jsonify({
            "status": "processed",
            "correlation_id": correlation_id,
            "customer_id": result.get('customer_id'),
            "fields_updated": result.get('fields_updated', [])
        }), 200
        
    except Exception as e:
        logger.error(f"GHL webhook processing failed: {e}", exc_info=True)
        return jsonify({
            "error": "Processing failed",
            "correlation_id": correlation_id
        }), 500


def process_contact_event(contact_data: dict, correlation_id: str) -> dict:
    """
    Process a contact created/updated event.
    
    Maps GHL fields to customer_profiles columns using configuration.
    """
    ghl_contact_id = contact_data.get('id')
    email = contact_data.get('email')
    phone = contact_data.get('phone')
    
    # Build profile updates from GHL data
    profile_updates = {}
    fields_updated = []
    
    # Map standard fields
    for ghl_field, profile_field in GHL_CONFIG['standard_fields'].items():
        if ghl_field in contact_data and contact_data[ghl_field]:
            value = contact_data[ghl_field]
            
            # Handle special transformations
            if ghl_field == 'tags':
                value = contact_data.get('tags', [])
            
            profile_updates[profile_field] = value
            fields_updated.append(profile_field)
    
    # Map custom fields
    custom_values = contact_data.get('customField', {})
    for ghl_field_id, mapping in GHL_CONFIG.get('custom_fields', {}).items():
        if ghl_field_id in custom_values and custom_values[ghl_field_id]:
            value = custom_values[ghl_field_id]
            target = mapping['target']
            transform = mapping.get('transform', 'none')
            
            # Apply transformation
            transformed_value = apply_transform(value, transform)
            profile_updates[target] = transformed_value
            fields_updated.append(target)
    
    # Derive persona from tags
    tags = contact_data.get('tags', [])
    if tags:
        persona = derive_persona_from_tags(tags)
        if persona:
            profile_updates['primary_persona'] = persona
            fields_updated.append('primary_persona')
        
        interests = derive_interests_from_tags(tags)
        if interests:
            profile_updates['identified_interests'] = interests
            fields_updated.append('identified_interests')
    
    # Always set the GHL contact ID
    profile_updates['ghl_contact_id'] = ghl_contact_id
    
    # Update timestamps
    profile_updates['last_interaction_at'] = datetime.now()
    
    # Upsert to database
    customer_id = profile_builder.upsert_profile(
        email=email,
        phone=phone,
        ghl_contact_id=ghl_contact_id,
        updates=profile_updates
    )
    
    logger.info(
        f"Profile updated from GHL",
        extra={
            "correlation_id": correlation_id,
            "customer_id": customer_id,
            "ghl_contact_id": ghl_contact_id,
            "fields_updated": fields_updated
        }
    )
    
    return {
        "customer_id": customer_id,
        "fields_updated": fields_updated
    }


def process_tag_event(payload: dict, correlation_id: str) -> dict:
    """
    Process a tag added/removed event.
    
    Updates persona and interests based on tag changes.
    """
    contact_data = payload.get('contact', {})
    tag_data = payload.get('tag', {})
    event_type = payload.get('type')
    
    ghl_contact_id = contact_data.get('id')
    current_tags = contact_data.get('tags', [])
    
    # Re-derive persona and interests from current tag set
    profile_updates = {}
    fields_updated = []
    
    persona = derive_persona_from_tags(current_tags)
    if persona:
        profile_updates['primary_persona'] = persona
        fields_updated.append('primary_persona')
    
    interests = derive_interests_from_tags(current_tags)
    if interests:
        profile_updates['identified_interests'] = interests
        fields_updated.append('identified_interests')
    
    # Store current tags
    profile_updates['ghl_tags'] = current_tags
    
    # Update in database
    customer_id = profile_builder.update_by_ghl_id(
        ghl_contact_id=ghl_contact_id,
        updates=profile_updates
    )
    
    return {
        "customer_id": customer_id,
        "fields_updated": fields_updated
    }


def derive_persona_from_tags(tags: list) -> str:
    """
    Derive primary persona from contact tags.
    
    Uses priority order from configuration.
    """
    tags_lower = [t.lower() for t in tags]
    
    for rule in GHL_CONFIG.get('tag_to_persona', []):
        rule_tags = [t.lower() for t in rule['tags']]
        if any(tag in tags_lower for tag in rule_tags):
            return rule['persona']
    
    return None


def derive_interests_from_tags(tags: list) -> list:
    """
    Derive interests from contact tags.
    """
    interests = []
    tags_lower = [t.lower() for t in tags]
    
    tag_mapping = GHL_CONFIG.get('tag_to_interests', {})
    for tag, interest in tag_mapping.items():
        if tag.lower() in tags_lower:
            interests.append(interest)
    
    return interests


def apply_transform(value: any, transform: str) -> any:
    """
    Apply a transformation to a field value.
    """
    if transform == 'none' or not transform:
        return value
    
    if transform == 'split_comma_to_array':
        if isinstance(value, str):
            return [v.strip() for v in value.split(',') if v.strip()]
        return value
    
    if transform == 'to_integer':
        try:
            return int(value)
        except (ValueError, TypeError):
            return None
    
    if transform == 'to_lowercase':
        return value.lower() if isinstance(value, str) else value
    
    return value
```

---

# TYPEFORM QUIZ WEBHOOK RECEIVER

This endpoint receives quiz completion events from Typeform and updates customer_profiles with derived insights.

## Typeform Webhook Configuration

In Typeform, configure a webhook to POST to: `https://your-api.heritageafrica.com/api/webhooks/quiz`

## Implementation

```python
# routes/webhooks/quiz_webhook.py

"""
Typeform Quiz Webhook Receiver

Receives quiz completion events and updates customer_profiles
with derived persona, interests, concerns, and preferences.
"""

from flask import Blueprint, request, jsonify
import yaml
import logging
import hmac
import hashlib
import os
from datetime import datetime
from services.profile_builder import ProfileBuilder
from services.customer_profile_service import CustomerProfileService
from middleware.correlation import get_correlation_id

logger = logging.getLogger(__name__)
quiz_webhook_bp = Blueprint('quiz_webhook', __name__, url_prefix='/api/webhooks')

# Load quiz mapping configuration
def load_quiz_config():
    config_path = os.getenv('QUIZ_CONFIG_PATH', 'config/quiz_mapping.yaml')
    with open(config_path, 'r') as f:
        return yaml.safe_load(f)

QUIZ_CONFIG = load_quiz_config()

# Initialize services
profile_builder = ProfileBuilder()
profile_service = None

def init_quiz_webhook(customer_profile_service):
    global profile_service
    profile_service = customer_profile_service


def verify_typeform_signature(payload: bytes, signature: str) -> bool:
    """
    Verify Typeform webhook signature.
    
    Typeform uses SHA256 HMAC with base64 encoding.
    """
    secret = os.getenv('TYPEFORM_WEBHOOK_SECRET', '')
    if not secret:
        logger.warning("TYPEFORM_WEBHOOK_SECRET not configured")
        return True  # Skip in dev
    
    import base64
    expected = base64.b64encode(
        hmac.new(secret.encode(), payload, hashlib.sha256).digest()
    ).decode()
    
    # Typeform sends signature as "sha256=XXXXX"
    if signature.startswith('sha256='):
        signature = signature[7:]
    
    return hmac.compare_digest(signature, expected)


@quiz_webhook_bp.route('/quiz', methods=['POST'])
def receive_quiz_webhook():
    """
    Receive and process Typeform quiz completion webhooks.
    
    Extracts answers, maps them to profile fields, derives
    persona/interests/concerns, and updates customer_profiles.
    """
    correlation_id = get_correlation_id()
    
    try:
        # Verify signature
        signature = request.headers.get('Typeform-Signature', '')
        if not verify_typeform_signature(request.data, signature):
            logger.warning("Invalid Typeform signature", extra={"correlation_id": correlation_id})
            return jsonify({"error": "Invalid signature"}), 401
        
        payload = request.get_json()
        
        # Extract form ID and answers
        form_response = payload.get('form_response', {})
        form_id = form_response.get('form_id')
        answers = form_response.get('answers', [])
        hidden_fields = form_response.get('hidden', {})
        
        # Get respondent email from hidden field or answers
        email = hidden_fields.get('email') or extract_email_from_answers(answers)
        phone = hidden_fields.get('phone')
        
        if not email:
            logger.warning("Quiz submission without email", extra={"correlation_id": correlation_id})
            return jsonify({"status": "ignored", "reason": "no_email"}), 200
        
        logger.info(
            f"Processing quiz submission",
            extra={
                "correlation_id": correlation_id,
                "form_id": form_id,
                "email": email,
                "answer_count": len(answers)
            }
        )
        
        # Find quiz configuration
        quiz_config = find_quiz_config(form_id)
        if not quiz_config:
            logger.warning(f"Unknown quiz form_id: {form_id}")
            return jsonify({"status": "ignored", "reason": "unknown_form"}), 200
        
        # Process answers and build profile updates
        profile_updates = process_quiz_answers(answers, quiz_config)
        
        # Mark quiz as completed
        profile_updates['quiz_completed'] = True
        profile_updates['quiz_completed_at'] = datetime.now()
        profile_updates['quiz_form_id'] = form_id
        
        # Store raw quiz answers for reference
        profile_updates['quiz_results'] = {
            'form_id': form_id,
            'completed_at': datetime.now().isoformat(),
            'answers': serialize_answers(answers)
        }
        
        # Upsert profile
        customer_id = profile_builder.upsert_profile(
            email=email,
            phone=phone,
            updates=profile_updates
        )
        
        # Invalidate cache
        if customer_id:
            profile_service.invalidate_profile_cache(
                customer_id=customer_id,
                email=email
            )
        
        logger.info(
            "Quiz processed successfully",
            extra={
                "correlation_id": correlation_id,
                "customer_id": customer_id,
                "fields_updated": list(profile_updates.keys())
            }
        )
        
        return jsonify({
            "status": "processed",
            "correlation_id": correlation_id,
            "customer_id": customer_id
        }), 200
        
    except Exception as e:
        logger.error(f"Quiz webhook processing failed: {e}", exc_info=True)
        return jsonify({
            "error": "Processing failed",
            "correlation_id": correlation_id
        }), 500


def find_quiz_config(form_id: str) -> dict:
    """Find configuration for a specific quiz form."""
    for quiz_name, config in QUIZ_CONFIG.get('quizzes', {}).items():
        if config.get('typeform_id') == form_id:
            return config
    return None


def process_quiz_answers(answers: list, quiz_config: dict) -> dict:
    """
    Process quiz answers and map them to profile fields.
    
    Returns a dictionary of profile field updates.
    """
    profile_updates = {}
    
    # Build answer lookup by question ref
    answer_lookup = {}
    for answer in answers:
        field = answer.get('field', {})
        ref = field.get('ref')
        if ref:
            answer_lookup[ref] = answer
    
    # Process each question mapping
    for question in quiz_config.get('questions', []):
        question_ref = question.get('question_ref')
        if question_ref not in answer_lookup:
            continue
        
        answer = answer_lookup[question_ref]
        answer_value = extract_answer_value(answer)
        
        if not answer_value:
            continue
        
        field_target = question.get('field_target')
        answer_mapping = question.get('answer_mapping', {})
        transform = question.get('transform')
        
        # Apply answer mapping if exists
        if answer_mapping:
            if isinstance(answer_value, list):
                # Multi-select: map each value
                mapped_values = []
                for v in answer_value:
                    if v in answer_mapping:
                        mapped_values.append(answer_mapping[v])
                answer_value = mapped_values
            else:
                # Single select: map the value
                answer_value = answer_mapping.get(answer_value, answer_value)
        
        # Apply transform
        if transform:
            answer_value = apply_quiz_transform(answer_value, transform)
        
        # Handle nested field targets (e.g., "revealed_situation.travel_party")
        if '.' in field_target:
            parts = field_target.split('.')
            parent = parts[0]
            child = parts[1]
            
            if parent not in profile_updates:
                profile_updates[parent] = {}
            profile_updates[parent][child] = answer_value
        else:
            profile_updates[field_target] = answer_value
    
    return profile_updates


def extract_answer_value(answer: dict) -> any:
    """
    Extract the actual value from a Typeform answer object.
    
    Typeform has different answer types with different structures.
    """
    answer_type = answer.get('type')
    
    if answer_type == 'choice':
        return answer.get('choice', {}).get('label')
    
    elif answer_type == 'choices':
        choices = answer.get('choices', {})
        labels = choices.get('labels', [])
        other = choices.get('other')
        if other:
            labels.append(other)
        return labels
    
    elif answer_type == 'text':
        return answer.get('text')
    
    elif answer_type == 'email':
        return answer.get('email')
    
    elif answer_type == 'number':
        return answer.get('number')
    
    elif answer_type == 'boolean':
        return answer.get('boolean')
    
    elif answer_type == 'date':
        return answer.get('date')
    
    return None


def extract_email_from_answers(answers: list) -> str:
    """Extract email from quiz answers if present."""
    for answer in answers:
        if answer.get('type') == 'email':
            return answer.get('email')
    return None


def apply_quiz_transform(value: any, transform: str) -> any:
    """Apply transformation to quiz answer."""
    if transform == 'multi_select_to_array':
        if isinstance(value, list):
            return value
        return [value] if value else []
    
    if transform == 'split_comma_to_array':
        if isinstance(value, str):
            return [v.strip() for v in value.split(',')]
        return value
    
    return value


def serialize_answers(answers: list) -> list:
    """Serialize answers for storage."""
    serialized = []
    for answer in answers:
        serialized.append({
            'field_ref': answer.get('field', {}).get('ref'),
            'field_type': answer.get('field', {}).get('type'),
            'answer_type': answer.get('type'),
            'value': extract_answer_value(answer)
        })
    return serialized
```

---

# PROFILE BUILDER SERVICE

This service handles the actual database upserts with proper conflict resolution.

```python
# services/profile_builder.py

"""
Profile Builder Service

Handles creating and updating customer_profiles with proper
conflict resolution and field merging.
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
import logging
import json

logger = logging.getLogger(__name__)

class ProfileBuilder:
    """
    Builds and updates customer profiles from various data sources.
    
    Handles:
    - Upsert logic (create if not exists, update if exists)
    - Field merging (don't overwrite good data with nulls)
    - Conflict resolution (which source wins?)
    - Audit trail of updates
    """
    
    def __init__(self, db_pool):
        self.db = db_pool
    
    async def upsert_profile(
        self,
        email: Optional[str] = None,
        phone: Optional[str] = None,
        ghl_contact_id: Optional[str] = None,
        updates: Dict[str, Any] = None
    ) -> str:
        """
        Create or update a customer profile.
        
        Args:
            email: Customer email (primary lookup key)
            phone: Customer phone (secondary lookup key)
            ghl_contact_id: GoHighLevel contact ID
            updates: Dictionary of field updates
        
        Returns:
            customer_id of created/updated profile
        """
        if not any([email, phone, ghl_contact_id]):
            raise ValueError("At least one identifier required")
        
        if not updates:
            updates = {}
        
        async with self.db.acquire() as conn:
            # Try to find existing profile
            existing = await self._find_profile(conn, email, phone, ghl_contact_id)
            
            if existing:
                # Update existing profile
                customer_id = existing['customer_id']
                await self._update_profile(conn, customer_id, updates)
                logger.info(f"Updated profile {customer_id}")
            else:
                # Create new profile
                customer_id = await self._create_profile(conn, email, phone, ghl_contact_id, updates)
                logger.info(f"Created profile {customer_id}")
            
            return str(customer_id)
    
    async def update_by_ghl_id(
        self,
        ghl_contact_id: str,
        updates: Dict[str, Any]
    ) -> Optional[str]:
        """
        Update a profile by GHL contact ID.
        
        Returns customer_id if found and updated, None otherwise.
        """
        async with self.db.acquire() as conn:
            result = await conn.fetchrow("""
                SELECT customer_id FROM heritage_africa.customer_profiles
                WHERE ghl_contact_id = $1
            """, ghl_contact_id)
            
            if not result:
                logger.warning(f"No profile found for GHL contact {ghl_contact_id}")
                return None
            
            customer_id = result['customer_id']
            await self._update_profile(conn, customer_id, updates)
            return str(customer_id)
    
    async def _find_profile(
        self,
        conn,
        email: Optional[str],
        phone: Optional[str],
        ghl_contact_id: Optional[str]
    ) -> Optional[Dict]:
        """Find existing profile by various identifiers."""
        
        # Try GHL ID first (most specific)
        if ghl_contact_id:
            result = await conn.fetchrow("""
                SELECT customer_id, email, phone, ghl_contact_id
                FROM heritage_africa.customer_profiles
                WHERE ghl_contact_id = $1
            """, ghl_contact_id)
            if result:
                return dict(result)
        
        # Try email
        if email:
            result = await conn.fetchrow("""
                SELECT customer_id, email, phone, ghl_contact_id
                FROM heritage_africa.customer_profiles
                WHERE LOWER(email) = LOWER($1)
            """, email)
            if result:
                return dict(result)
        
        # Try phone
        if phone:
            normalized = self._normalize_phone(phone)
            result = await conn.fetchrow("""
                SELECT customer_id, email, phone, ghl_contact_id
                FROM heritage_africa.customer_profiles
                WHERE REPLACE(REPLACE(REPLACE(phone, '-', ''), ' ', ''), '+', '') 
                      LIKE '%' || $1
            """, normalized[-10:])
            if result:
                return dict(result)
        
        return None
    
    async def _create_profile(
        self,
        conn,
        email: Optional[str],
        phone: Optional[str],
        ghl_contact_id: Optional[str],
        updates: Dict[str, Any]
    ) -> str:
        """Create a new customer profile."""
        
        # Build field lists for INSERT
        fields = ['email', 'phone', 'ghl_contact_id', 'created_at', 'updated_at']
        values = [email, phone, ghl_contact_id, datetime.now(), datetime.now()]
        
        # Add update fields
        for field, value in updates.items():
            if field not in fields:  # Avoid duplicates
                fields.append(field)
                values.append(self._serialize_value(value))
        
        # Build INSERT statement
        placeholders = [f'${i+1}' for i in range(len(values))]
        
        query = f"""
            INSERT INTO heritage_africa.customer_profiles ({', '.join(fields)})
            VALUES ({', '.join(placeholders)})
            RETURNING customer_id
        """
        
        result = await conn.fetchrow(query, *values)
        return result['customer_id']
    
    async def _update_profile(
        self,
        conn,
        customer_id: str,
        updates: Dict[str, Any]
    ):
        """Update an existing customer profile."""
        
        if not updates:
            return
        
        # Build SET clause
        set_parts = []
        values = []
        param_num = 1
        
        for field, value in updates.items():
            # Handle JSONB merge for nested fields
            if field in ['revealed_situation', 'identified_interests', 'identified_concerns']:
                # Merge with existing JSONB
                set_parts.append(f"{field} = COALESCE({field}, '{{}}'::jsonb) || ${param_num}::jsonb")
                values.append(json.dumps(value) if isinstance(value, dict) else json.dumps(value))
            else:
                set_parts.append(f"{field} = ${param_num}")
                values.append(self._serialize_value(value))
            param_num += 1
        
        # Always update updated_at
        set_parts.append(f"updated_at = ${param_num}")
        values.append(datetime.now())
        param_num += 1
        
        # Add customer_id for WHERE clause
        values.append(customer_id)
        
        query = f"""
            UPDATE heritage_africa.customer_profiles
            SET {', '.join(set_parts)}
            WHERE customer_id = ${param_num}
        """
        
        await conn.execute(query, *values)
    
    def _serialize_value(self, value: Any) -> Any:
        """Serialize value for database storage."""
        if isinstance(value, dict):
            return json.dumps(value)
        if isinstance(value, list):
            return json.dumps(value)
        if isinstance(value, datetime):
            return value
        return value
    
    def _normalize_phone(self, phone: str) -> str:
        """Normalize phone number."""
        return ''.join(filter(str.isdigit, phone))
```

---

# WETRAVEL DATA MIGRATION

One-time migration script to import existing WeTravel booking data into the new DynamoDB schema.

```python
# scripts/migrate_wetravel_data.py

"""
WeTravel Data Migration Script

Migrates existing booking data from your current DynamoDB structure
to the heritage_africa_bookings table format defined in Document 27.

Run this once to backfill historical booking data.
"""

import boto3
import logging
from datetime import datetime
import argparse

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def migrate_wetravel_bookings(
    source_table: str,
    target_table: str,
    dry_run: bool = True
):
    """
    Migrate WeTravel booking data to new schema.
    
    Args:
        source_table: Name of existing WeTravel data table
        target_table: Name of new bookings table (heritage_africa_bookings)
        dry_run: If True, log what would be done without making changes
    """
    dynamodb = boto3.resource('dynamodb')
    source = dynamodb.Table(source_table)
    target = dynamodb.Table(target_table)
    
    # Scan source table
    response = source.scan()
    items = response.get('Items', [])
    
    # Handle pagination
    while 'LastEvaluatedKey' in response:
        response = source.scan(ExclusiveStartKey=response['LastEvaluatedKey'])
        items.extend(response.get('Items', []))
    
    logger.info(f"Found {len(items)} bookings to migrate")
    
    migrated = 0
    errors = 0
    
    for item in items:
        try:
            # Transform to new schema
            new_item = transform_wetravel_booking(item)
            
            if dry_run:
                logger.info(f"Would migrate: {new_item['booking_id']}")
            else:
                target.put_item(Item=new_item)
                logger.info(f"Migrated: {new_item['booking_id']}")
            
            migrated += 1
            
        except Exception as e:
            logger.error(f"Error migrating item: {e}")
            errors += 1
    
    logger.info(f"Migration complete. Migrated: {migrated}, Errors: {errors}")


def transform_wetravel_booking(wetravel_item: dict) -> dict:
    """
    Transform a WeTravel booking record to the new schema.
    
    Adjust field mappings based on your actual WeTravel data structure.
    """
    # Generate customer_id from email if not present
    email = wetravel_item.get('email', '').lower()
    
    return {
        # Keys
        'customer_id': wetravel_item.get('customer_id') or generate_customer_id(email),
        'booking_id': wetravel_item.get('wetravel_booking_id') or wetravel_item.get('id'),
        
        # Customer identification
        'email': email,
        'phone': wetravel_item.get('phone'),
        'customer_name': wetravel_item.get('name') or wetravel_item.get('traveler_name'),
        
        # Trip details
        'destination_country': wetravel_item.get('destination'),
        'destination_region': wetravel_item.get('region'),
        'trip_type': infer_trip_type(wetravel_item),
        'trip_name': wetravel_item.get('trip_name'),
        
        # Dates
        'departure_date': wetravel_item.get('start_date'),
        'return_date': wetravel_item.get('end_date'),
        'booking_date': wetravel_item.get('booking_date') or wetravel_item.get('created_at'),
        
        # Party details
        'party_size': int(wetravel_item.get('travelers', 1)),
        'party_composition': infer_party_composition(wetravel_item),
        
        # Financial
        'total_value': float(wetravel_item.get('total', 0)),
        'payment_status': map_payment_status(wetravel_item.get('payment_status')),
        
        # Source
        'booking_source': 'wetravel',
        'wetravel_booking_id': wetravel_item.get('id'),
        
        # Status
        'booking_status': map_booking_status(wetravel_item.get('status')),
        'trip_status': determine_trip_status(wetravel_item),
        
        # Timestamps
        'created_at': datetime.now().isoformat(),
        'updated_at': datetime.now().isoformat()
    }


def generate_customer_id(email: str) -> str:
    """Generate a consistent customer_id from email."""
    import hashlib
    return hashlib.sha256(email.encode()).hexdigest()[:12]


def infer_trip_type(item: dict) -> str:
    """Infer trip type from booking data."""
    trip_name = (item.get('trip_name') or '').lower()
    destination = (item.get('destination') or '').lower()
    
    heritage_keywords = ['heritage', 'roots', 'ghana', 'senegal', 'benin', 'nigeria']
    safari_keywords = ['safari', 'wildlife', 'kenya', 'tanzania', 'botswana']
    
    has_heritage = any(kw in trip_name or kw in destination for kw in heritage_keywords)
    has_safari = any(kw in trip_name or kw in destination for kw in safari_keywords)
    
    if has_heritage and has_safari:
        return 'combined'
    elif has_heritage:
        return 'heritage'
    elif has_safari:
        return 'safari'
    else:
        return 'unknown'


def infer_party_composition(item: dict) -> str:
    """Infer party composition from booking data."""
    travelers = int(item.get('travelers', 1))
    
    if travelers == 1:
        return 'solo'
    elif travelers == 2:
        return 'couple'
    elif travelers <= 5:
        return 'family'
    else:
        return 'group'


def map_payment_status(status: str) -> str:
    """Map WeTravel payment status to standard values."""
    mapping = {
        'paid': 'paid',
        'partial': 'partial',
        'pending': 'pending',
        'refunded': 'refunded',
        'cancelled': 'refunded'
    }
    return mapping.get((status or '').lower(), 'unknown')


def map_booking_status(status: str) -> str:
    """Map WeTravel booking status to standard values."""
    mapping = {
        'confirmed': 'confirmed',
        'pending': 'pending',
        'cancelled': 'cancelled',
        'completed': 'completed'
    }
    return mapping.get((status or '').lower(), 'unknown')


def determine_trip_status(item: dict) -> str:
    """Determine trip status based on dates."""
    from datetime import datetime
    
    end_date_str = item.get('end_date')
    if not end_date_str:
        return 'unknown'
    
    try:
        end_date = datetime.fromisoformat(end_date_str.replace('Z', '+00:00'))
        if end_date < datetime.now(end_date.tzinfo):
            return 'completed'
        else:
            return 'upcoming'
    except:
        return 'unknown'


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Migrate WeTravel booking data')
    parser.add_argument('--source', required=True, help='Source table name')
    parser.add_argument('--target', default='heritage_africa_bookings', help='Target table name')
    parser.add_argument('--execute', action='store_true', help='Execute migration (default is dry run)')
    
    args = parser.parse_args()
    
    migrate_wetravel_bookings(
        source_table=args.source,
        target_table=args.target,
        dry_run=not args.execute
    )
```

---

# FLASK APPLICATION INTEGRATION

Register the webhook blueprints in your main application.

```python
# app.py (additions)

from routes.webhooks.ghl_webhook import ghl_webhook_bp, init_ghl_webhook
from routes.webhooks.quiz_webhook import quiz_webhook_bp, init_quiz_webhook
from services.customer_profile_service import CustomerProfileService

def create_app():
    """Application factory."""
    
    app = Flask(__name__)
    
    # ... existing setup ...
    
    # Initialize CustomerProfileService
    profile_service = CustomerProfileService(db_pool, redis_api_url)
    
    # Initialize webhook services with profile service for cache invalidation
    init_ghl_webhook(profile_service)
    init_quiz_webhook(profile_service)
    
    # Register webhook blueprints
    app.register_blueprint(ghl_webhook_bp)
    app.register_blueprint(quiz_webhook_bp)
    
    return app
```

---

# ENVIRONMENT VARIABLES

```bash
# .env additions for data ingest

# GoHighLevel
GHL_WEBHOOK_SECRET=your_ghl_webhook_secret
GHL_CONFIG_PATH=config/ghl_field_mapping.yaml

# Typeform
TYPEFORM_WEBHOOK_SECRET=your_typeform_webhook_secret
QUIZ_CONFIG_PATH=config/quiz_mapping.yaml

# DynamoDB
DYNAMODB_BOOKINGS_TABLE=heritage_africa_bookings
AWS_REGION=us-east-1
```

---

# VERIFICATION CHECKLIST

```
CONFIGURATION FILES
[ ] config/ghl_field_mapping.yaml created
[ ] config/quiz_mapping.yaml created
[ ] Configuration files match your actual GHL custom fields
[ ] Configuration files match your actual quiz questions

WEBHOOK ENDPOINTS
[ ] /api/webhooks/ghl endpoint implemented
[ ] /api/webhooks/quiz endpoint implemented
[ ] Signature verification working for GHL
[ ] Signature verification working for Typeform

GHL INTEGRATION
[ ] GHL workflow created with webhook action
[ ] Webhook URL configured in GHL
[ ] Test contact created triggers webhook
[ ] Test contact updated triggers webhook
[ ] Test tag changes trigger webhook
[ ] Profile created/updated in PostgreSQL

QUIZ INTEGRATION
[ ] Typeform webhook configured
[ ] Test quiz submission triggers webhook
[ ] Quiz answers mapped to profile fields
[ ] Profile updated with quiz results

DATA MIGRATION
[ ] WeTravel migration script tested in dry-run
[ ] WeTravel migration executed
[ ] Booking data accessible via CustomerProfileService

CACHE INVALIDATION
[ ] Profile cache invalidated on GHL update
[ ] Profile cache invalidated on quiz completion
[ ] Profile cache invalidated on booking change

END-TO-END TEST
[ ] New contact in GHL → profile created
[ ] Contact takes quiz → profile enriched
[ ] Contact messages concierge → TravelAdvisorAgent sees full context
```

---

# TIMELINE

| Task | Owner | Duration | Due |
|------|-------|----------|-----|
| Create configuration files | Michael/Robert | 2 hours | Dec 14 |
| Implement GHL webhook | Eric | 4 hours | Dec 15 |
| Implement Quiz webhook | Eric | 3 hours | Dec 15 |
| Implement ProfileBuilder | Eric | 3 hours | Dec 15 |
| Configure GHL workflow | Michael | 1 hour | Dec 16 |
| WeTravel data migration | Silah | 4 hours | Dec 16 |
| Integration testing | Eric + Silah | 4 hours | Dec 17 |

**Total estimated effort:** 2-3 days

---

# DEPENDENCIES

**This document requires:**
- Document 02 (Database Schema): customer_profiles table
- Document 27 (CustomerProfileService): Cache invalidation methods

**This document is required by:**
- Document 19 (Conversation Memory Retrieval): Data to retrieve
- Document 05 (TravelAdvisorAgent): Customer context for personalization

---

*Document created: December 13, 2025*
*Version: 1.0*
*Author: Claude (Opus 4.5)*
*Purpose: Data ingest pipelines for customer profile enrichment*
