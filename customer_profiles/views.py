"""
Customer Profile API Views
Provides REST API for customer profile management
"""
import logging
from rest_framework import status
from rest_framework.decorators import api_view
from rest_framework.response import Response
from django.shortcuts import get_object_or_404
from django.db import transaction
from .models import CustomerProfile, CustomerInteraction, CustomerInsight
from .services import customer_profile_service

logger = logging.getLogger(__name__)

@api_view(['GET'])
def get_customer_profile(request):
    """
    Get unified customer profile by identifier
    
    Query params:
    - customer_id: UUID
    - email: email address  
    - phone: phone number
    """
    customer_id = request.GET.get('customer_id')
    email = request.GET.get('email')
    phone = request.GET.get('phone')
    
    if not any([customer_id, email, phone]):
        return Response({
            'error': 'Must provide customer_id, email, or phone'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    profile = customer_profile_service.get_unified_profile(
        customer_id=customer_id,
        email=email,
        phone=phone
    )
    
    if not profile:
        return Response({
            'error': 'Customer not found'
        }, status=status.HTTP_404_NOT_FOUND)
    
    return Response({
        'status': 'success',
        'profile': {
            'customer_id': profile.customer_id,
            'email': profile.email,
            'phone': profile.phone,
            'first_name': profile.first_name,
            'last_name': profile.last_name,
            'primary_persona': profile.primary_persona,
            'revealed_situation': profile.revealed_situation,
            'interests': profile.interests,
            'concerns': profile.concerns,
            'trip_intent_stage': profile.trip_intent_stage,
            'lifetime_value': profile.lifetime_value,
            'interaction_count': profile.interaction_count,
            'is_high_value': profile.is_high_value,
            'special_requirements': profile.special_requirements,
            'past_anxiety_concerns': profile.past_anxiety_concerns,
            'is_first_time_africa': profile.is_first_time_africa,
            'preferred_destinations': profile.preferred_destinations,
            'preferred_travel_style': profile.preferred_travel_style,
            'travel_companions': profile.travel_companions,
            'brand_affinity': profile.brand_affinity,
            'recent_interactions': profile.recent_interactions,
            'last_interaction_at': profile.last_interaction_at.isoformat() if profile.last_interaction_at else None,
            'past_bookings': profile.past_bookings,
            'upcoming_bookings': profile.upcoming_bookings,
            'complexity_factors': profile.complexity_factors
        }
    })

@api_view(['POST'])
def create_customer_profile(request):
    """
    Create new customer profile
    
    Body:
    {
        "email": "customer@example.com",
        "phone": "+1234567890",
        "first_name": "John",
        "last_name": "Doe",
        "source": "conversation"
    }
    """
    data = request.data
    
    try:
        with transaction.atomic():
            customer = CustomerProfile.objects.create(
                email=data.get('email'),
                phone=data.get('phone'),
                first_name=data.get('first_name', ''),
                last_name=data.get('last_name', ''),
                source=data.get('source', 'conversation')
            )
            
            logger.info(f"Created customer profile: {customer}")
            
            return Response({
                'status': 'success',
                'customer_id': str(customer.customer_id),
                'message': 'Customer profile created'
            }, status=status.HTTP_201_CREATED)
            
    except Exception as e:
        logger.error(f"Error creating customer profile: {e}")
        return Response({
            'error': 'Failed to create customer profile',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
def record_interaction(request):
    """
    Record customer interaction
    
    Body:
    {
        "customer_id": "uuid",
        "customer_message": "I'm interested in Ghana",
        "system_response": "Ghana is a wonderful destination...",
        "interpretation_results": {...},
        "primary_interpretation": "heritage_seeker_diaspora_anxiety",
        "confidence_score": 0.85,
        "conversation_id": "session_123",
        "channel": "web"
    }
    """
    data = request.data
    customer_id = data.get('customer_id')
    
    if not customer_id:
        return Response({
            'error': 'customer_id is required'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        customer = get_object_or_404(CustomerProfile, customer_id=customer_id)
        
        with transaction.atomic():
            interaction = CustomerInteraction.objects.create(
                customer=customer,
                customer_message=data.get('customer_message', ''),
                system_response=data.get('system_response', ''),
                interpretation_results=data.get('interpretation_results', {}),
                primary_interpretation=data.get('primary_interpretation'),
                confidence_score=data.get('confidence_score'),
                conversation_id=data.get('conversation_id', ''),
                channel=data.get('channel', 'web'),
                engagement_signals=data.get('engagement_signals', {})
            )
            
            # Update customer profile
            customer_profile_service.update_profile_from_interaction(customer, interaction)
            
            logger.info(f"Recorded interaction for customer {customer}")
            
            return Response({
                'status': 'success',
                'interaction_id': str(interaction.interaction_id),
                'message': 'Interaction recorded'
            }, status=status.HTTP_201_CREATED)
            
    except Exception as e:
        logger.error(f"Error recording interaction: {e}")
        return Response({
            'error': 'Failed to record interaction',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
def extract_insights(request):
    """
    Extract insights from conversation for profile enrichment
    Based on Document 28A: Insight Extraction
    
    Body:
    {
        "interaction_id": "uuid",
        "insights": [
            {
                "insight_type": "companion",
                "insight_key": "travel_companions",
                "insight_value": "traveling with mother",
                "source_text": "we're celebrating my mother's 70th birthday",
                "confidence": 0.9
            }
        ]
    }
    """
    data = request.data
    interaction_id = data.get('interaction_id')
    insights_data = data.get('insights', [])
    
    if not interaction_id:
        return Response({
            'error': 'interaction_id is required'
        }, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        interaction = get_object_or_404(CustomerInteraction, interaction_id=interaction_id)
        
        with transaction.atomic():
            created_insights = []
            
            for insight_data in insights_data:
                insight = CustomerInsight.objects.create(
                    customer=interaction.customer,
                    interaction=interaction,
                    insight_type=insight_data.get('insight_type'),
                    insight_key=insight_data.get('insight_key'),
                    insight_value=insight_data.get('insight_value'),
                    source_text=insight_data.get('source_text', ''),
                    confidence=insight_data.get('confidence', 0.0)
                )
                created_insights.append(insight)
            
            # Invalidate customer profile cache
            customer_profile_service.invalidate_cache(interaction.customer)
            
            logger.info(f"Extracted {len(created_insights)} insights for {interaction.customer}")
            
            return Response({
                'status': 'success',
                'insights_created': len(created_insights),
                'message': 'Insights extracted and stored'
            }, status=status.HTTP_201_CREATED)
            
    except Exception as e:
        logger.error(f"Error extracting insights: {e}")
        return Response({
            'error': 'Failed to extract insights',
            'details': str(e)
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
def get_customer_stats(request):
    """Get customer profile statistics"""
    stats = {
        'total_customers': CustomerProfile.objects.count(),
        'high_value_customers': CustomerProfile.objects.filter(lifetime_value__gt=10000).count(),
        'customers_with_bookings': CustomerProfile.objects.filter(bookings__isnull=False).distinct().count(),
        'total_interactions': CustomerInteraction.objects.count(),
        'reviewed_interactions': CustomerInteraction.objects.filter(human_reviewed=True).count(),
        'total_insights': CustomerInsight.objects.count(),
        'applied_insights': CustomerInsight.objects.filter(applied_to_profile=True).count(),
    }
    
    return Response({
        'status': 'success',
        'stats': stats
    })
