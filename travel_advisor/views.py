import asyncio
import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils.decorators import method_decorator
from django.views import View
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .travel_advisor_agent import TravelAdvisorAgent
from .models import TravelAdvisorResponse, AnticipatoryCoverage
from paa_processing.models import RelatedSearch
import logging

logger = logging.getLogger('heritage_africa')

class TravelAdvisorView(View):
    """
    Main view for generating travel advisor responses.
    """
    
    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)
    
    def post(self, request):
        """
        Generate travel advisor response based on evaluation result.
        """
        try:
            data = json.loads(request.body)
            
            # Validate required fields
            if not data.get('original_message'):
                return JsonResponse({
                    'status': 'error',
                    'message': 'original_message is required'
                }, status=400)
            
            if not data.get('evaluation_result'):
                return JsonResponse({
                    'status': 'error',
                    'message': 'evaluation_result is required'
                }, status=400)
            
            # Initialize agent
            agent = TravelAdvisorAgent()
            
            # Generate response (run async function in sync context)
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            try:
                result = loop.run_until_complete(
                    agent.generate_response(
                        original_message=data['original_message'],
                        evaluation_result=data['evaluation_result'],
                        conversation_history=data.get('conversation_history'),
                        customer_profile=data.get('customer_profile')
                    )
                )
            finally:
                loop.close()
            
            # Store response in database
            response_record = TravelAdvisorResponse.objects.create(
                inquiry_id=data.get('inquiry_id', ''),
                response_text=result.response_text,
                original_message=data['original_message'],
                anticipatory_topics_included=result.anticipatory_topics_included,
                anticipatory_content_used=result.anticipatory_content_used,
                disambiguation_strategy=result.disambiguation_strategy,
                disambiguation_question=result.disambiguation_question,
                primary_interpretation_served=result.primary_interpretation_served,
                secondary_interpretations_served=result.secondary_interpretations_served,
                brand_voice=result.brand_voice,
                emotional_tone=result.emotional_tone,
                confidence_in_response=result.confidence_in_response,
                referral_mentioned=result.referral_mentioned,
                credits_mentioned=result.credits_mentioned,
                bnpl_mentioned=result.bnpl_mentioned,
                savings_suggestions_made=result.savings_suggestions_made,
                tokens_used=0,  # Will be updated when we have token tracking
                generation_time_ms=0  # Will be updated when we have timing
            )
            
            # Link related searches used
            if result.related_searches_used:
                related_searches = RelatedSearch.objects.filter(id__in=result.related_searches_used)
                response_record.related_searches_used.set(related_searches)
            
            return JsonResponse({
                'status': 'success',
                'response_id': response_record.id,
                'response_text': result.response_text,
                'anticipatory_topics_included': result.anticipatory_topics_included,
                'anticipatory_content_used': result.anticipatory_content_used,
                'disambiguation_strategy': result.disambiguation_strategy,
                'disambiguation_question': result.disambiguation_question,
                'primary_interpretation_served': result.primary_interpretation_served,
                'secondary_interpretations_served': result.secondary_interpretations_served,
                'brand_voice': result.brand_voice,
                'emotional_tone': result.emotional_tone,
                'confidence_in_response': result.confidence_in_response,
                'related_searches_used': result.related_searches_used,
                'referral_mentioned': result.referral_mentioned,
                'credits_mentioned': result.credits_mentioned,
                'bnpl_mentioned': result.bnpl_mentioned,
                'savings_suggestions_made': result.savings_suggestions_made
            })
            
        except json.JSONDecodeError:
            return JsonResponse({
                'status': 'error',
                'message': 'Invalid JSON in request body'
            }, status=400)
        except Exception as e:
            logger.error(f"Error in TravelAdvisorView: {str(e)}")
            return JsonResponse({
                'status': 'error',
                'message': 'Internal server error'
            }, status=500)

@api_view(['GET'])
def list_responses(request):
    """
    List travel advisor responses with filtering options.
    """
    try:
        # Get query parameters
        brand_voice = request.GET.get('brand_voice')
        interpretation = request.GET.get('interpretation')
        anticipatory_used = request.GET.get('anticipatory_used')
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        
        # Build queryset
        queryset = TravelAdvisorResponse.objects.all()
        
        if brand_voice:
            queryset = queryset.filter(brand_voice=brand_voice)
        if interpretation:
            queryset = queryset.filter(primary_interpretation_served=interpretation)
        if anticipatory_used is not None:
            queryset = queryset.filter(anticipatory_content_used=anticipatory_used.lower() == 'true')
        
        # Pagination
        start = (page - 1) * page_size
        end = start + page_size
        responses = queryset[start:end]
        
        # Serialize data
        data = []
        for response in responses:
            data.append({
                'id': response.id,
                'response_text': response.response_text[:200] + '...' if len(response.response_text) > 200 else response.response_text,
                'brand_voice': response.brand_voice,
                'primary_interpretation_served': response.primary_interpretation_served,
                'anticipatory_content_used': response.anticipatory_content_used,
                'anticipatory_topics_included': response.anticipatory_topics_included,
                'confidence_in_response': response.confidence_in_response,
                'human_approved': response.human_approved,
                'created_at': response.created_at.isoformat()
            })
        
        return Response({
            'status': 'success',
            'responses': data,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total': queryset.count()
            }
        })
        
    except Exception as e:
        logger.error(f"Error in list_responses: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
def get_response(request, response_id):
    """
    Get specific travel advisor response by ID.
    """
    try:
        response = TravelAdvisorResponse.objects.get(id=response_id)
        
        # Get related searches used
        related_searches = list(response.related_searches_used.values(
            'id', 'search_term', 'relevance_score'
        ))
        
        return Response({
            'status': 'success',
            'response': {
                'id': response.id,
                'inquiry_id': response.inquiry_id,
                'response_text': response.response_text,
                'original_message': response.original_message,
                'anticipatory_topics_included': response.anticipatory_topics_included,
                'anticipatory_content_used': response.anticipatory_content_used,
                'related_searches_used': related_searches,
                'disambiguation_strategy': response.disambiguation_strategy,
                'disambiguation_question': response.disambiguation_question,
                'primary_interpretation_served': response.primary_interpretation_served,
                'secondary_interpretations_served': response.secondary_interpretations_served,
                'brand_voice': response.brand_voice,
                'emotional_tone': response.emotional_tone,
                'confidence_in_response': response.confidence_in_response,
                'human_approved': response.human_approved,
                'human_edited': response.human_edited,
                'final_response': response.final_response,
                'review_notes': response.review_notes,
                'created_at': response.created_at.isoformat(),
                'reviewed_at': response.reviewed_at.isoformat() if response.reviewed_at else None
            }
        })
        
    except TravelAdvisorResponse.DoesNotExist:
        return Response({
            'status': 'error',
            'message': 'Response not found'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"Error in get_response: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
def review_response(request, response_id):
    """
    Submit human review for a travel advisor response.
    """
    try:
        response = TravelAdvisorResponse.objects.get(id=response_id)
        data = json.loads(request.body)
        
        # Update response record
        response.human_approved = data.get('approved', False)
        if data.get('edited_response'):
            response.human_edited = True
            response.final_response = data['edited_response']
        response.review_notes = data.get('review_notes', '')
        response.reviewer = request.user if request.user.is_authenticated else None
        response.reviewed_at = timezone.now()
        response.save()
        
        # Update anticipatory coverage metrics if ratings provided
        effectiveness_ratings = data.get('effectiveness_ratings', {})
        if effectiveness_ratings:
            for topic, rating in effectiveness_ratings.items():
                if topic in response.anticipatory_topics_included:
                    coverage, created = AnticipatoryCoverage.objects.get_or_create(
                        interpretation_pattern=response.primary_interpretation_served,
                        journey_stage='consideration',  # Default, could be improved
                        topic=topic,
                        defaults={
                            'inclusion_frequency': 0.5,
                            'effectiveness_score': rating
                        }
                    )
                    if not created:
                        # Update effectiveness score (simple average for now)
                        coverage.times_rated_helpful += 1 if rating >= 4 else 0
                        coverage.effectiveness_score = (
                            (coverage.effectiveness_score + rating) / 2
                        )
                        coverage.save()
        
        return Response({
            'status': 'success',
            'message': 'Review submitted successfully'
        })
        
    except TravelAdvisorResponse.DoesNotExist:
        return Response({
            'status': 'error',
            'message': 'Response not found'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"Error in review_response: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['POST'])
def generate_standalone_response(request):
    """
    Generate travel advisor response from just a question (standalone endpoint).
    """
    try:
        data = json.loads(request.body)
        
        # Validate required fields
        if not data.get('question'):
            return JsonResponse({
                'status': 'error',
                'message': 'question is required'
            }, status=400)
        
        # Simple response without complex agent processing for now
        question = data['question']
        
        # Basic response generation
        response_text = f"Thank you for your question about visiting Ghana. Based on your inquiry: '{question}', I understand your concerns about fitting in. Ghana is known for its warm hospitality and welcoming culture. Many visitors, regardless of their background, find the experience enriching and feel embraced by the local community. Would you like specific information about cultural experiences or practical travel tips?"
        
        # Store basic response in database
        response_record = TravelAdvisorResponse.objects.create(
            inquiry_id=data.get('inquiry_id', ''),
            response_text=response_text,
            original_message=question,
            anticipatory_topics_included=[],
            anticipatory_content_used=False,
            disambiguation_strategy='none',
            disambiguation_question='',  # Empty string instead of None
            primary_interpretation_served='general_inquiry',
            secondary_interpretations_served=[],
            brand_voice='motherland_discovery',
            emotional_tone='welcoming_reassuring',
            confidence_in_response=0.7,
            referral_mentioned=False,
            credits_mentioned=False,
            bnpl_mentioned=False,
            savings_suggestions_made=False,
            tokens_used=0,
            generation_time_ms=0
        )
        
        return JsonResponse({
            'status': 'success',
            'response_id': response_record.id,
            'response_text': response_text,
            'brand_voice': 'motherland_discovery',
            'emotional_tone': 'welcoming_reassuring',
            'confidence_in_response': 0.7
        })
        
    except json.JSONDecodeError:
        return JsonResponse({
            'status': 'error',
            'message': 'Invalid JSON in request body'
        }, status=400)
    except Exception as e:
        logger.error(f"Error in generate_standalone_response: {str(e)}")
        return JsonResponse({
            'status': 'error',
            'message': f'Internal server error: {str(e)}'
        }, status=500)

@api_view(['GET'])
def anticipatory_metrics(request):
    """
    Get metrics on anticipatory content effectiveness.
    """
    try:
        from django.db.models import Avg, Count
        
        # Get top performing anticipatory topics
        top_topics = AnticipatoryCoverage.objects.filter(
            effectiveness_score__isnull=False
        ).order_by('-effectiveness_score')[:10]
        
        # Get coverage by interpretation pattern
        coverage_by_pattern = AnticipatoryCoverage.objects.values(
            'interpretation_pattern'
        ).annotate(
            avg_effectiveness=Avg('effectiveness_score'),
            topic_count=Count('topic')
        ).order_by('-avg_effectiveness')
        
        # Get related search usage stats
        related_search_stats = RelatedSearch.objects.filter(
            traveladvisorresponse__isnull=False
        ).values('search_term').annotate(
            usage_count=Count('traveladvisorresponse')
        ).order_by('-usage_count')[:10]
        
        return Response({
            'status': 'success',
            'metrics': {
                'top_performing_topics': [
                    {
                        'topic': topic.topic,
                        'interpretation_pattern': topic.interpretation_pattern,
                        'effectiveness_score': topic.effectiveness_score,
                        'inclusion_frequency': topic.inclusion_frequency
                    }
                    for topic in top_topics
                ],
                'coverage_by_pattern': list(coverage_by_pattern),
                'most_used_related_searches': list(related_search_stats)
            }
        })
        
    except Exception as e:
        logger.error(f"Error in anticipatory_metrics: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
