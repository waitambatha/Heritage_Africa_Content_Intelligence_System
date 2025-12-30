from django.shortcuts import render
from django.db import connection
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.utils import timezone
from paa_processing.models import PAA, RelatedSearch
from autocomplete.models import AutocompleteSuggestion, IntentCluster
from agents.models import CustomerInquiry
from agents.evaluation_agent import EvaluationAgent
from datetime import datetime, timedelta
import json

def home(request):
    """Travel Advisor Review Interface with real backend data"""
    
    # Get real data from your Heritage Africa system
    context = {
        # PAA Statistics
        'paa_total': PAA.objects.count(),
        'paa_processed': PAA.objects.filter(processed=True).count(),
        
        # Related Search Statistics  
        'related_search_total': RelatedSearch.objects.count(),
        'related_search_completed': RelatedSearch.objects.filter(processing_status='completed').count(),
        
        # Autocomplete Statistics
        'autocomplete_total': AutocompleteSuggestion.objects.count(),
        'autocomplete_processed': AutocompleteSuggestion.objects.filter(processed=True).count(),
        
        # Customer Inquiry Statistics
        'inquiry_total': CustomerInquiry.objects.count(),
        'inquiry_recent': CustomerInquiry.objects.filter(
            created_at__gte=datetime.now() - timedelta(days=7)
        ).count(),
        
        # Intent Clusters
        'cluster_total': IntentCluster.objects.count(),
    }
    
    # Add market segment distribution
    cursor = connection.cursor()
    cursor.execute("""
        SELECT market_segment, COUNT(*) as count
        FROM autocomplete_autocompletesuggestion 
        WHERE market_segment IS NOT NULL
        GROUP BY market_segment 
        ORDER BY count DESC
    """)
    context['market_segments'] = cursor.fetchall()
    
    # Add destination regions
    cursor.execute("""
        SELECT destination_region, COUNT(*) as count
        FROM autocomplete_autocompletesuggestion 
        WHERE destination_region != '' AND destination_region IS NOT NULL
        GROUP BY destination_region 
        ORDER BY count DESC
        LIMIT 5
    """)
    context['top_regions'] = cursor.fetchall()
    
    # Recent PAA questions for review interface
    context['recent_paa'] = PAA.objects.filter(processed=True).order_by('-processing_date')[:10]
    
    # Recent customer inquiries
    context['recent_inquiries'] = CustomerInquiry.objects.order_by('-created_at')[:5]
    
    return render(request, 'heritage_africa/index.html', context)

def paa_analysis(request):
    """PAA Analysis page - placeholder"""
    return render(request, 'heritage_africa/paa_analysis.html')

def autocomplete_insights(request):
    """Autocomplete Insights page - placeholder"""  
    return render(request, 'heritage_africa/autocomplete_insights.html')

@csrf_exempt
def get_review_queue(request):
    """Get PAA questions for human review"""
    try:
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 10))
        
        # Get unreviewed inquiries first (low confidence priority)
        inquiries = CustomerInquiry.objects.filter(
            human_reviewed=False
        ).order_by('primary_confidence', '?')[:page_size]
        
        # If no inquiries, get random PAA questions
        if not inquiries.exists():
            paas = PAA.objects.filter(processed=False).order_by('?')[:page_size]
            review_items = []
            for paa in paas:
                review_items.append({
                    'id': f'paa_{paa.id}',
                    'type': 'paa',
                    'question_text': paa.question_text,
                    'source_country': paa.source_country,
                    'category': paa.category,
                    'needs_analysis': True
                })
        else:
            review_items = []
            for inquiry in inquiries:
                interpretations = inquiry.analysis_result.get('interpretations', [])
                review_items.append({
                    'id': inquiry.id,
                    'type': 'inquiry',
                    'question_text': inquiry.question_text,
                    'primary_interpretation': inquiry.primary_interpretation,
                    'primary_confidence': float(inquiry.primary_confidence) if inquiry.primary_confidence else None,
                    'interpretations': interpretations,
                    'brand_fit': inquiry.brand_fit,
                    'effort_used': inquiry.effort_level,
                    'needs_analysis': False
                })
        
        return JsonResponse({
            'status': 'success',
            'items': review_items,
            'has_next': len(review_items) >= page_size
        })
        
    except Exception as e:
        return JsonResponse({'status': 'error', 'error': str(e)}, status=500)

@csrf_exempt
def analyze_paa_question(request):
    """Analyze a PAA question for review"""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    
    try:
        data = json.loads(request.body)
        question_text = data.get('question_text')
        paa_id = data.get('paa_id')
        
        # Analyze with EvaluationAgent
        agent = EvaluationAgent()
        analysis = agent.analyze_question(question_text)
        
        if analysis.get('status') == 'success':
            # Create CustomerInquiry for tracking
            inquiry = CustomerInquiry.objects.create(
                question_text=question_text,
                channel='review_interface',
                analysis_result=analysis,
                primary_interpretation=analysis.get('interpretations', [{}])[0].get('category', 'unknown'),
                primary_confidence=analysis.get('primary_confidence', 0.0),
                brand_fit=analysis.get('brand_fit', 'undetermined'),
                model_used=analysis.get('model_info', {}).get('model', 'unknown'),
                effort_level=analysis.get('effort_used', 'unknown')
            )
            
            # Mark PAA as processed
            if paa_id and paa_id.startswith('paa_'):
                try:
                    paa = PAA.objects.get(id=paa_id.replace('paa_', ''))
                    paa.processed = True
                    paa.save()
                except PAA.DoesNotExist:
                    pass
            
            analysis['inquiry_id'] = inquiry.id
            return JsonResponse(analysis)
        else:
            return JsonResponse(analysis, status=500)
            
    except Exception as e:
        return JsonResponse({'status': 'error', 'error': str(e)}, status=500)

@csrf_exempt
def submit_human_review(request):
    """Submit human review with learning loop enhancements"""
    if request.method != 'POST':
        return JsonResponse({'error': 'POST required'}, status=405)
    
    try:
        data = json.loads(request.body)
        inquiry_id = data.get('inquiry_id')
        selected_interpretation = data.get('selected_interpretation')
        contrastive_reasoning = data.get('contrastive_reasoning', '')
        response_quality_rating = data.get('response_quality_rating')
        teaching_value_rating = data.get('teaching_value_rating')
        
        # Update inquiry
        inquiry = CustomerInquiry.objects.get(id=inquiry_id)
        inquiry.human_reviewed = True
        inquiry.human_selected_interpretation = selected_interpretation
        inquiry.review_notes = contrastive_reasoning
        inquiry.reviewed_at = timezone.now()
        inquiry.save()
        
        # Create calibration data
        from agents.models import CalibrationData
        was_correct = inquiry.primary_interpretation == selected_interpretation
        
        CalibrationData.objects.create(
            inquiry=inquiry,
            predicted_interpretation=inquiry.primary_interpretation,
            predicted_confidence=inquiry.primary_confidence,
            actual_interpretation=selected_interpretation,
            was_correct=was_correct,
            confidence_bucket=f"{int(inquiry.primary_confidence * 10) / 10:.1f}"
        )
        
        return JsonResponse({
            'status': 'success',
            'was_ai_correct': was_correct
        })
        
    except CustomerInquiry.DoesNotExist:
        return JsonResponse({'error': 'Inquiry not found'}, status=404)
    except Exception as e:
        return JsonResponse({'status': 'error', 'error': str(e)}, status=500)
