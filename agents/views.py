from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from django.utils import timezone
from django.shortcuts import get_object_or_404
from django.db import models
from .models import CustomerInquiry, AgentResponse, CalibrationData, FewShotExample
from .evaluation_agent import EvaluationAgent
from autocomplete.models import IntentCluster, AutocompleteSuggestion
from travel_advisor.models import TravelAdvisorResponse
import time

@api_view(['GET'])
@permission_classes([AllowAny])
def get_context_panel(request, inquiry_id):
    """Get context panel data for an inquiry"""
    try:
        inquiry = get_object_or_404(CustomerInquiry, id=inquiry_id)
        
        # Find related autocomplete cluster
        cluster = IntentCluster.objects.filter(
            primary_interpretation=inquiry.primary_interpretation
        ).first()
        
        if not cluster:
            return Response({'error': 'No context data found'}, status=404)
        
        # Get cluster variants
        variants = AutocompleteSuggestion.objects.filter(
            intent_cluster=cluster
        ).values_list('suggestion_text', flat=True)[:5]
        
        # Get travel advisor response
        travel_response = TravelAdvisorResponse.objects.filter(
            inquiry=inquiry
        ).first()
        
        context_data = {
            'cluster': {
                'name': cluster.cluster_name,
                'variant_count': cluster.variant_count,
                'related_phrasings': list(variants),
                'journey_stage': cluster.typical_journey_stage.title(),
                'market_segment': cluster.get_market_segment_display()
            },
            'response_preview': {
                'content': travel_response.response_content[:500] + '...' if travel_response else None,
                'full_available': bool(travel_response)
            }
        }
        
        return Response(context_data)
        
    except Exception as e:
        return Response({'error': str(e)}, status=500)

@api_view(['POST'])
@permission_classes([AllowAny])  # Remove in production, add proper auth
def analyze_question(request):
    """
    Analyze a customer question using the EvaluationAgent with customer context.
    
    POST /api/v1/analyze/
    {
        "question": "Is Ghana safe for solo female travelers?",
        "context": {
            "channel": "whatsapp",
            "customer_id": "user123",
            "email": "customer@example.com",
            "phone": "+1234567890"
        }
    }
    """
    try:
        question_text = request.data.get('question')
        context = request.data.get('context', {})
        
        if not question_text:
            return Response(
                {'error': 'Question text is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Get customer profile if identifiers provided
        customer_context = None
        conversation_history = None
        
        customer_id = context.get('customer_id')
        email = context.get('email')
        phone = context.get('phone')
        
        if any([customer_id, email, phone]):
            try:
                from customer_profiles.services import customer_profile_service
                
                # Get unified customer profile
                profile = customer_profile_service.get_unified_profile(
                    customer_id=customer_id,
                    email=email,
                    phone=phone
                )
                
                if profile:
                    # Convert profile to dict for EvaluationAgent
                    customer_context = {
                        'customer_id': profile.customer_id,
                        'first_name': profile.first_name,
                        'last_name': profile.last_name,
                        'email': profile.email,
                        'phone': profile.phone,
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
                        'past_bookings': profile.past_bookings,
                        'upcoming_bookings': profile.upcoming_bookings,
                        'complexity_factors': profile.complexity_factors
                    }
                    
                    # Get recent conversation history
                    conversation_history = profile.recent_interactions
                    
            except Exception as e:
                # Log error but continue without customer context
                print(f"Warning: Could not retrieve customer profile: {e}")
        
        # Initialize EvaluationAgent
        agent = EvaluationAgent()
        
        # Record start time for performance tracking
        start_time = time.time()
        
        # Analyze the question with customer context
        analysis = agent.analyze_question(
            question_text=question_text,
            customer_context=customer_context,
            conversation_history=conversation_history
        )
        
        # Calculate processing time
        processing_time_ms = int((time.time() - start_time) * 1000)
        
        if analysis.get('status') == 'success':
            # Extract interpretations safely
            interpretations = analysis.get('interpretations', [])
            primary_interp = interpretations[0] if interpretations else {}
            
            # Save to database
            inquiry = CustomerInquiry.objects.create(
                question_text=question_text,
                channel=context.get('channel', 'api'),
                customer_id=context.get('customer_id'),
                analysis_result=analysis,
                primary_interpretation=primary_interp.get('category', 'unknown'),
                primary_confidence=analysis.get('primary_confidence', 0.0),
                brand_fit=analysis.get('brand_fit', 'undetermined'),
                model_used=analysis.get('model_info', {}).get('model', 'unknown'),
                effort_level=analysis.get('effort_used', 'unknown'),
                tokens_used=analysis.get('model_info', {}).get('usage', {}).get('total_tokens', 0),
                processing_time_ms=processing_time_ms
            )
            
            # Record interaction in customer profile if customer identified
            if customer_context and customer_context.get('customer_id'):
                try:
                    from customer_profiles.models import CustomerProfile, CustomerInteraction
                    
                    customer = CustomerProfile.objects.get(customer_id=customer_context['customer_id'])
                    
                    # Create interaction record
                    interaction = CustomerInteraction.objects.create(
                        customer=customer,
                        customer_message=question_text,
                        system_response="",  # Will be filled by TravelAdvisorAgent
                        interpretation_results=analysis,
                        primary_interpretation=primary_interp.get('category'),
                        confidence_score=analysis.get('primary_confidence'),
                        conversation_id=context.get('conversation_id', ''),
                        channel=context.get('channel', 'api')
                    )
                    
                    # Update customer profile
                    from customer_profiles.services import customer_profile_service
                    customer_profile_service.update_profile_from_interaction(customer, interaction)
                    
                except Exception as e:
                    print(f"Warning: Could not record customer interaction: {e}")
            
            # Add inquiry ID to response
            analysis['inquiry_id'] = inquiry.id
            
            # Add customer context info to response
            if customer_context:
                analysis['customer_recognized'] = True
                analysis['customer_name'] = f"{customer_context.get('first_name', '')} {customer_context.get('last_name', '')}".strip()
                analysis['complexity_boost'] = sum(customer_context.get('complexity_factors', {}).values())
            else:
                analysis['customer_recognized'] = False
            
            return Response(analysis, status=status.HTTP_200_OK)
        else:
            return Response(analysis, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
            
    except Exception as e:
        return Response(
            {'error': f'Internal server error: {str(e)}'}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['GET'])
@permission_classes([AllowAny])
def get_inquiry(request, inquiry_id):
    """
    Retrieve a specific inquiry and its analysis.
    
    GET /api/v1/inquiries/{inquiry_id}/
    """
    try:
        inquiry = CustomerInquiry.objects.get(id=inquiry_id)
        
        response_data = {
            'id': inquiry.id,
            'question_text': inquiry.question_text,
            'channel': inquiry.channel,
            'customer_id': inquiry.customer_id,
            'analysis_result': inquiry.analysis_result,
            'primary_interpretation': inquiry.primary_interpretation,
            'primary_confidence': inquiry.primary_confidence,
            'brand_fit': inquiry.brand_fit,
            'model_used': inquiry.model_used,
            'effort_level': inquiry.effort_level,
            'tokens_used': inquiry.tokens_used,
            'processing_time_ms': inquiry.processing_time_ms,
            'human_reviewed': inquiry.human_reviewed,
            'created_at': inquiry.created_at.isoformat(),
        }
        
        return Response(response_data, status=status.HTTP_200_OK)
        
    except CustomerInquiry.DoesNotExist:
        return Response(
            {'error': 'Inquiry not found'}, 
            status=status.HTTP_404_NOT_FOUND
        )

@api_view(['GET'])
@permission_classes([AllowAny])
def list_inquiries(request):
    """
    List recent inquiries with pagination.
    
    GET /api/v1/inquiries/?page=1&page_size=20
    """
    try:
        page = int(request.GET.get('page', 1))
        page_size = min(int(request.GET.get('page_size', 20)), 100)  # Max 100 per page
        
        offset = (page - 1) * page_size
        inquiries = CustomerInquiry.objects.all()[offset:offset + page_size]
        
        results = []
        for inquiry in inquiries:
            results.append({
                'id': inquiry.id,
                'question_text': inquiry.question_text[:100] + '...' if len(inquiry.question_text) > 100 else inquiry.question_text,
                'primary_interpretation': inquiry.primary_interpretation,
                'primary_confidence': inquiry.primary_confidence,
                'brand_fit': inquiry.brand_fit,
                'human_reviewed': inquiry.human_reviewed,
                'created_at': inquiry.created_at.isoformat(),
            })
        
        total_count = CustomerInquiry.objects.count()
        
        return Response({
            'results': results,
            'total_count': total_count,
            'page': page,
            'page_size': page_size,
            'has_next': offset + page_size < total_count
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': f'Internal server error: {str(e)}'}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )

@api_view(['POST'])
@permission_classes([AllowAny])
def submit_human_review(request, inquiry_id):
    """
    Submit human review for an inquiry.
    
    POST /api/v1/inquiries/{inquiry_id}/review/
    {
        "selected_interpretation": "biracial_appearance_concern",
        "notes": "The 'enough' phrasing strongly indicates biracial experience",
        "contrastive_reasoning": "Standard diaspora anxiety uses 'will they accept me' rather than measuring against threshold"
    }
    """
    try:
        inquiry = CustomerInquiry.objects.get(id=inquiry_id)
        
        selected_interpretation = request.data.get('selected_interpretation')
        notes = request.data.get('notes', '')
        contrastive_reasoning = request.data.get('contrastive_reasoning', '')
        
        if not selected_interpretation:
            return Response(
                {'error': 'Selected interpretation is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Update inquiry with human review
        inquiry.human_reviewed = True
        inquiry.human_selected_interpretation = selected_interpretation
        inquiry.review_notes = notes
        inquiry.contrastive_reasoning = contrastive_reasoning
        inquiry.reviewed_at = timezone.now()
        inquiry.save()
        
        # Create calibration data
        from .models import CalibrationData
        was_correct = inquiry.primary_interpretation == selected_interpretation
        confidence_bucket = f"{int(inquiry.primary_confidence * 10) / 10:.1f}-{int(inquiry.primary_confidence * 10 + 1) / 10:.1f}"
        
        CalibrationData.objects.create(
            inquiry=inquiry,
            predicted_interpretation=inquiry.primary_interpretation,
            predicted_confidence=inquiry.primary_confidence,
            actual_interpretation=selected_interpretation,
            was_correct=was_correct,
            confidence_bucket=confidence_bucket
        )
        
        # Create few-shot example if this provides good learning data
        if contrastive_reasoning:
            from .models import FewShotExample
            FewShotExample.objects.create(
                inquiry=inquiry,
                example_text=inquiry.question_text,
                correct_interpretation=selected_interpretation,
                contrastive_reasoning=contrastive_reasoning
            )
        
        return Response({
            'message': 'Review submitted successfully',
            'was_ai_correct': was_correct
        }, status=status.HTTP_200_OK)
        
    except CustomerInquiry.DoesNotExist:
        return Response(
            {'error': 'Inquiry not found'}, 
            status=status.HTTP_404_NOT_FOUND
        )

@api_view(['GET'])
@permission_classes([AllowAny])
def system_stats(request):
    """
    Get system statistics for monitoring.
    
    GET /api/v1/stats/
    """
    try:
        from django.db.models import Avg, Count
        from .models import CalibrationData
        
        total_inquiries = CustomerInquiry.objects.count()
        reviewed_inquiries = CustomerInquiry.objects.filter(human_reviewed=True).count()
        
        # Calibration stats
        calibration_stats = {}
        if reviewed_inquiries > 0:
            from django.db import models as django_models
            accuracy_by_confidence = CalibrationData.objects.values('confidence_bucket').annotate(
                total=Count('id'),
                correct=Count('id', filter=django_models.Q(was_correct=True))
            )
            
            for bucket in accuracy_by_confidence:
                calibration_stats[bucket['confidence_bucket']] = {
                    'total': bucket['total'],
                    'accuracy': bucket['correct'] / bucket['total'] if bucket['total'] > 0 else 0
                }
        
        # Effort level distribution
        effort_distribution = CustomerInquiry.objects.values('effort_level').annotate(
            count=Count('id')
        )
        
        # Average processing metrics
        avg_tokens = CustomerInquiry.objects.aggregate(Avg('tokens_used'))['tokens_used__avg'] or 0
        avg_processing_time = CustomerInquiry.objects.aggregate(Avg('processing_time_ms'))['processing_time_ms__avg'] or 0
        avg_confidence = CustomerInquiry.objects.aggregate(Avg('primary_confidence'))['primary_confidence__avg'] or 0
        
        # Model usage distribution
        model_usage = CustomerInquiry.objects.values('model_used').annotate(
            count=Count('id')
        )
        
        return Response({
            'total_inquiries': total_inquiries,
            'reviewed_inquiries': reviewed_inquiries,
            'review_rate': reviewed_inquiries / total_inquiries if total_inquiries > 0 else 0,
            'average_confidence': round(avg_confidence, 3),
            'model_usage': {item['model_used']: item['count'] for item in model_usage},
            'calibration_stats': calibration_stats,
            'effort_distribution': {item['effort_level']: item['count'] for item in effort_distribution},
            'avg_tokens_per_request': round(avg_tokens, 1),
            'avg_processing_time_ms': round(avg_processing_time, 1)
        }, status=status.HTTP_200_OK)
        
    except Exception as e:
        return Response(
            {'error': f'Internal server error: {str(e)}'}, 
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
@api_view(['POST'])
@permission_classes([AllowAny])
def full_system_integration(request):
    """
    Full system integration endpoint that processes a question through all components.
    """
    try:
        import json
        
        data = json.loads(request.body)
        
        # Validate required fields
        if not data.get('question'):
            return Response({
                'status': 'error',
                'message': 'question is required'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        question = data['question']
        customer_id = data.get('customer_id', 'anonymous')
        
        # Step 1: Analyze question with EvaluationAgent
        evaluation_agent = EvaluationAgent()
        start_time = time.time()
        
        evaluation_result = evaluation_agent.analyze_question(question)
        
        # Store inquiry in database
        inquiry = CustomerInquiry.objects.create(
            question_text=question,
            customer_id=customer_id,
            analysis_result=evaluation_result,
            primary_interpretation=evaluation_result.get('interpretations', [{}])[0].get('category', 'unknown'),
            primary_confidence=evaluation_result.get('primary_confidence', 0.0),
            brand_fit=evaluation_result.get('brand_fit', 'undetermined'),
            effort_level=evaluation_result.get('effort_level', 'medium'),
            model_used=evaluation_result.get('model_used', 'claude-opus-4.5'),
            tokens_used=evaluation_result.get('tokens_used', 0),
            processing_time_ms=int((time.time() - start_time) * 1000)
        )
        
        # Step 2: Create basic customer profile
        customer_profile = {
            'customer_id': customer_id,
            'profile_data': {
                'heritage_connection': 'general_interest',
                'travel_experience': 'unknown',
                'primary_concerns': ['general_inquiry']
            },
            'confidence_score': 0.6
        }
        
        # Step 3: Generate basic travel response
        response_text = f"Thank you for your question: '{question}'. Based on our analysis, we understand your interest in African heritage travel. Our team specializes in creating meaningful connections between travelers and their African heritage. We'd be happy to help you plan an authentic and enriching experience."
        
        # Store travel advisor response
        from travel_advisor.models import TravelAdvisorResponse
        travel_response = TravelAdvisorResponse.objects.create(
            inquiry_id=str(inquiry.id),
            response_text=response_text,
            original_message=question,
            anticipatory_topics_included=[],
            anticipatory_content_used=False,
            disambiguation_strategy='none',
            disambiguation_question='',  # Empty string instead of None
            primary_interpretation_served=evaluation_result.get('interpretations', [{}])[0].get('category', 'unknown'),
            secondary_interpretations_served=[],
            brand_voice='motherland_discovery',
            emotional_tone='welcoming_professional',
            confidence_in_response=0.75,
            referral_mentioned=False,
            credits_mentioned=False,
            bnpl_mentioned=False,
            savings_suggestions_made=False,
            tokens_used=0,
            generation_time_ms=0
        )
        
        # Return comprehensive response
        return Response({
            'status': 'success',
            'inquiry_id': inquiry.id,
            'evaluation': {
                'interpretations': evaluation_result.get('interpretations', []),
                'primary_interpretation': evaluation_result.get('interpretations', [{}])[0].get('category', 'unknown'),
                'primary_confidence': evaluation_result.get('primary_confidence', 0.0),
                'brand_fit': evaluation_result.get('brand_fit', 'undetermined')
            },
            'customer_profile': customer_profile,
            'travel_response': {
                'response_id': travel_response.id,
                'response_text': response_text,
                'brand_voice': 'motherland_discovery',
                'emotional_tone': 'welcoming_professional',
                'confidence_in_response': 0.75,
                'anticipatory_topics_included': [],
                'disambiguation_question': None
            },
            'processing_time_ms': int((time.time() - start_time) * 1000)
        }, status=status.HTTP_200_OK)
        
    except json.JSONDecodeError:
        return Response({
            'status': 'error',
            'message': 'Invalid JSON in request body'
        }, status=status.HTTP_400_BAD_REQUEST)
    except Exception as e:
        return Response({
            'status': 'error',
            'message': f'Internal server error: {str(e)}'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
@permission_classes([AllowAny])
def review_queue(request):
    """
    Get review queue for current reviewer.
    
    GET /api/v1/review/queue/
    """
    try:
        from .models import ReviewQueue
        
        reviewer_id = request.GET.get('reviewer_id', 'michael')
        
        # Get pending reviews
        pending_reviews = ReviewQueue.objects.filter(
            assigned_to=reviewer_id,
            status='pending'
        ).select_related('inquiry').order_by(
            models.Case(
                models.When(priority='highest', then=models.Value(1)),
                models.When(priority='high', then=models.Value(2)),
                models.When(priority='medium', then=models.Value(3)),
                models.When(priority='low', then=models.Value(4)),
                output_field=models.IntegerField(),
            ),
            'assigned_at'
        )
        
        results = []
        for review in pending_reviews:
            results.append({
                'id': review.id,
                'inquiry_id': review.inquiry.id,
                'question_text': review.inquiry.question_text,
                'priority': review.priority,
                'source': review.source,
                'assigned_at': review.assigned_at.isoformat(),
                'market_segment': review.inquiry.brand_fit,
            })
        
        # Get stats
        from .models import HumanReview
        stats = {
            'completed': HumanReview.objects.filter(reviewer_id=reviewer_id).count(),
            'pending': pending_reviews.count(),
            'avg_duration_seconds': HumanReview.objects.filter(
                reviewer_id=reviewer_id
            ).aggregate(models.Avg('review_duration_seconds'))['review_duration_seconds__avg'] or 0,
        }
        
        return Response({
            'pending': results,
            'stats': stats,
            'reviewer_id': reviewer_id
        })
        
    except Exception as e:
        return Response({'error': str(e)}, status=500)

@api_view(['GET'])
@permission_classes([AllowAny])
def review_question(request, inquiry_id):
    """
    Get question data for review interface.
    
    GET /api/v1/review/question/{inquiry_id}/
    """
    try:
        inquiry = get_object_or_404(CustomerInquiry, id=inquiry_id)
        
        # Get interpretations from analysis result
        interpretations = inquiry.analysis_result.get('interpretations', [])
        
        # Get context data
        context_data = {}
        try:
            from autocomplete.models import IntentCluster
            cluster = IntentCluster.objects.filter(
                primary_interpretation=inquiry.primary_interpretation
            ).first()
            
            if cluster:
                from autocomplete.models import AutocompleteSuggestion
                variants = AutocompleteSuggestion.objects.filter(
                    intent_cluster=cluster
                ).values_list('suggestion_text', flat=True)[:5]
                
                context_data = {
                    'cluster': {
                        'name': cluster.cluster_name,
                        'variant_count': cluster.variant_count,
                        'related_phrasings': list(variants),
                    },
                    'journey': {
                        'stage': cluster.typical_journey_stage.title(),
                        'likely_next': [
                            f"{inquiry.primary_interpretation} requirements",
                            f"Best time for {inquiry.primary_interpretation}",
                            f"{inquiry.primary_interpretation} cost"
                        ],
                        'market': cluster.get_market_segment_display()
                    }
                }
        except:
            # Fallback context
            context_data = {
                'cluster': {
                    'name': 'No cluster matched',
                    'variant_count': 0,
                    'related_phrasings': [],
                },
                'journey': {
                    'stage': 'Unknown',
                    'likely_next': [],
                    'market': inquiry.brand_fit.replace('_', ' ').title()
                }
            }
        
        # Get response preview
        response_preview = ""
        try:
            from travel_advisor.models import TravelAdvisorResponse
            travel_response = TravelAdvisorResponse.objects.filter(
                inquiry_id=str(inquiry.id)
            ).first()
            if travel_response:
                response_preview = travel_response.response_text
            else:
                # If no TravelAdvisorResponse, check if there's a response in the inquiry's analysis
                if hasattr(inquiry, 'responses') and inquiry.responses.exists():
                    agent_response = inquiry.responses.first()
                    response_preview = agent_response.response_content
                else:
                    response_preview = "No AI response generated for this inquiry."
        except Exception as e:
            response_preview = f"Error loading response: {str(e)}"
        
        # Misinterpretation patterns
        patterns = [
            {'id': 'no_pattern', 'label': 'Not a pattern / First time'},
            {'id': 'safety_belonging', 'label': 'Safety vs Belonging confusion'},
            {'id': 'price_value', 'label': 'Price vs Value confusion'},
            {'id': 'logistics_emotion', 'label': 'Logistics vs Emotion'},
            {'id': 'individual_family', 'label': 'Individual vs Family dynamics'},
            {'id': 'heritage_safari', 'label': 'Heritage vs Safari routing'},
            {'id': 'too_literal', 'label': 'Too literal interpretation'},
            {'id': 'over_disambiguation', 'label': 'Over-disambiguation'},
            {'id': 'other', 'label': 'Other (describe below)'}
        ]
        
        return Response({
            'question': {
                'id': inquiry.id,
                'text': inquiry.question_text,
                'market_segment': inquiry.brand_fit
            },
            'interpretations': interpretations,
            'context': context_data,
            'response_preview': response_preview,
            'patterns': patterns
        })
        
    except Exception as e:
        return Response({'error': str(e)}, status=500)

@api_view(['POST'])
@permission_classes([AllowAny])
def submit_enhanced_review(request, inquiry_id):
    """
    Submit enhanced human review.
    
    POST /api/v1/review/question/{inquiry_id}/submit/
    """
    try:
        from datetime import datetime
        from .models import HumanReview, ReviewQueue
        
        inquiry = get_object_or_404(CustomerInquiry, id=inquiry_id)
        
        # Parse review data
        data = request.data
        
        # Calculate duration
        started_at = datetime.fromisoformat(data['review_started_at'].replace('Z', '+00:00'))
        completed_at = timezone.now()
        duration = int((completed_at - started_at).total_seconds())
        
        # Create human review
        review = HumanReview.objects.create(
            inquiry=inquiry,
            reviewer_id=data.get('reviewer_id', 'michael'),
            original_interpretations=inquiry.analysis_result.get('interpretations', []),
            selected_interpretation=data['selected_interpretation'],
            selected_codes=data.get('selected_codes', []),
            custom_interpretation=data.get('custom_interpretation', ''),
            contrastive_reasoning=data['contrastive_reasoning'],
            response_quality_rating=int(data['response_quality_rating']),
            response_quality_notes=data.get('response_quality_notes', ''),
            teaching_value=int(data.get('teaching_value', 3)),
            misinterpretation_patterns=data.get('misinterpretation_patterns', []),
            pattern_notes=data.get('pattern_notes', ''),
            autocomplete_cluster=data.get('autocomplete_cluster', ''),
            journey_stage=data.get('journey_stage', ''),
            market_segment=data.get('market_segment', inquiry.brand_fit),
            review_started_at=started_at,
            review_duration_seconds=duration
        )
        
        # Update inquiry
        inquiry.human_reviewed = True
        inquiry.human_selected_interpretation = data['selected_interpretation']
        inquiry.review_notes = data.get('response_quality_notes', '')
        inquiry.contrastive_reasoning = data['contrastive_reasoning']
        inquiry.reviewed_at = completed_at
        inquiry.save()
        
        # Update calibration data
        was_correct = inquiry.primary_interpretation == data['selected_interpretation']
        confidence_bucket = f"{int(inquiry.primary_confidence * 10) / 10:.1f}-{int(inquiry.primary_confidence * 10 + 1) / 10:.1f}"
        
        CalibrationData.objects.update_or_create(
            inquiry=inquiry,
            defaults={
                'predicted_interpretation': inquiry.primary_interpretation,
                'predicted_confidence': inquiry.primary_confidence,
                'actual_interpretation': data['selected_interpretation'],
                'was_correct': was_correct,
                'confidence_bucket': confidence_bucket
            }
        )
        
        # Create/update few-shot example
        FewShotExample.objects.update_or_create(
            inquiry=inquiry,
            defaults={
                'example_text': inquiry.question_text,
                'correct_interpretation': data['selected_interpretation'],
                'contrastive_reasoning': data['contrastive_reasoning']
            }
        )
        
        # Update review queue status
        ReviewQueue.objects.filter(inquiry=inquiry).update(
            status='completed',
            completed_at=completed_at
        )
        
        # Get next question
        next_review = ReviewQueue.objects.filter(
            assigned_to=data.get('reviewer_id', 'michael'),
            status='pending'
        ).order_by(
            models.Case(
                models.When(priority='highest', then=models.Value(1)),
                models.When(priority='high', then=models.Value(2)),
                models.When(priority='medium', then=models.Value(3)),
                models.When(priority='low', then=models.Value(4)),
                output_field=models.IntegerField(),
            ),
            'assigned_at'
        ).first()
        
        return Response({
            'success': True,
            'review_id': review.id,
            'was_ai_correct': was_correct,
            'next_question_id': next_review.inquiry.id if next_review else None
        })
        
    except Exception as e:
        return Response({'error': str(e)}, status=500)

@api_view(['GET'])
@permission_classes([AllowAny])
def submit_question_page(request):
    """
    Serve the question submission page.
    """
    from django.shortcuts import render
    return render(request, 'heritage_africa/submit_question.html')

@api_view(['GET'])
@permission_classes([AllowAny])
def human_review_interface(request, inquiry_id=None):
    """
    Serve the human review interface.
    
    GET /api/v1/review/interface/
    GET /api/v1/review/interface/{inquiry_id}/
    """
    from django.shortcuts import render
    
    context = {
        'inquiry_id': inquiry_id,
        'api_base_url': '/api/v1'
    }
    
    return render(request, 'heritage_africa/human_review.html', context)
