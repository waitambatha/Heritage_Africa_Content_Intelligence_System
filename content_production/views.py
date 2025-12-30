import asyncio
import json
from typing import Dict
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.utils.decorators import method_decorator
from django.views import View
from django.utils import timezone
from django.utils.text import slugify
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from .writer_agent import WriterAgent
from .models import GeneratedContent, EmailSequence, Email, SocialPost, AdCopy
from paa_processing.models import PAA
import logging

logger = logging.getLogger('heritage_africa')

class ContentGenerationView(View):
    """
    Main view for generating content using WriterAgent.
    """
    
    @method_decorator(csrf_exempt)
    def dispatch(self, request, *args, **kwargs):
        return super().dispatch(request, *args, **kwargs)
    
    def post(self, request):
        """
        Generate content based on request type and parameters.
        """
        try:
            data = json.loads(request.body)
            content_type = data.get('content_type')
            
            if not content_type:
                return JsonResponse({
                    'status': 'error',
                    'message': 'content_type is required'
                }, status=400)
            
            # Initialize agent
            agent = WriterAgent()
            
            # Route to appropriate generation method
            if content_type == 'article':
                result = self._generate_article(agent, data)
            elif content_type == 'email_sequence':
                result = self._generate_email_sequence(agent, data)
            elif content_type == 'social_post':
                result = self._generate_social_posts(agent, data)
            elif content_type == 'ad_copy':
                result = self._generate_ad_copy(agent, data)
            else:
                return JsonResponse({
                    'status': 'error',
                    'message': f'Unsupported content_type: {content_type}'
                }, status=400)
            
            return JsonResponse(result)
            
        except json.JSONDecodeError:
            return JsonResponse({
                'status': 'error',
                'message': 'Invalid JSON in request body'
            }, status=400)
        except Exception as e:
            logger.error(f"Error in ContentGenerationView: {str(e)}")
            return JsonResponse({
                'status': 'error',
                'message': 'Internal server error'
            }, status=500)
    
    async def _generate_article(self, agent: WriterAgent, data: Dict) -> Dict:
        """Generate article content."""
        
        # Get PAA questions if provided
        paa_questions = []
        if data.get('paa_question_ids'):
            paa_objects = PAA.objects.filter(id__in=data['paa_question_ids'])
            paa_questions = [
                {
                    'question_text': paa.question_text,
                    'primary_interpretation': paa.primary_intent,
                    'emotional_core': paa.emotional_trigger
                }
                for paa in paa_objects
            ]
        
        # Run async generation
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            result = loop.run_until_complete(
                agent.write_article(
                    topic=data['topic'],
                    target_keywords=data.get('target_keywords', []),
                    paa_questions=paa_questions,
                    brand=data['brand'],
                    word_count_target=data.get('word_count_target', 1500),
                    customer_comments=data.get('customer_comments')
                )
            )
        finally:
            loop.close()
        
        if not result.get('success'):
            return result
        
        # Save to database
        content = GeneratedContent.objects.create(
            content_type='article',
            title=result['title'],
            slug=slugify(result['title']),
            brand=data['brand'],
            content_text=result['content'],
            meta_title=result.get('meta_title', ''),
            meta_description=result.get('meta_description', ''),
            target_keywords=result.get('secondary_keywords', []),
            prompt_version=result.get('prompt_version', ''),
            model_version=result.get('model_version', ''),
            generation_cost=result.get('cost', 0),
            word_count=result.get('word_count', 0),
            created_by=self.request.user if self.request.user.is_authenticated else None
        )
        
        # Link PAA questions
        if data.get('paa_question_ids'):
            paa_objects = PAA.objects.filter(id__in=data['paa_question_ids'])
            content.source_paa_questions.set(paa_objects)
        
        result['content_id'] = content.id
        return result
    
    async def _generate_email_sequence(self, agent: WriterAgent, data: Dict) -> Dict:
        """Generate email sequence."""
        
        # Get PAA insights
        paa_insights = []
        if data.get('paa_question_ids'):
            paa_objects = PAA.objects.filter(id__in=data['paa_question_ids'])
            paa_insights = [
                {
                    'theme': paa.primary_intent,
                    'question_text': paa.question_text,
                    'emotional_core': paa.emotional_trigger
                }
                for paa in paa_objects
            ]
        
        # Run async generation
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            result = loop.run_until_complete(
                agent.write_email_sequence(
                    sequence_name=data['sequence_name'],
                    target_persona=data['target_persona'],
                    stage=data['stage'],
                    email_count=data['email_count'],
                    brand=data['brand'],
                    paa_insights=paa_insights
                )
            )
        finally:
            loop.close()
        
        if not result.get('success'):
            return result
        
        # Save to database
        content = GeneratedContent.objects.create(
            content_type='email_sequence',
            title=result['sequence_name'],
            slug=slugify(result['sequence_name']),
            brand=data['brand'],
            content_text=json.dumps(result),
            prompt_version=agent.PROMPT_VERSION,
            generation_cost=result.get('cost', 0),
            created_by=self.request.user if self.request.user.is_authenticated else None
        )
        
        # Create EmailSequence and Email objects
        sequence = EmailSequence.objects.create(
            sequence_name=result['sequence_name'],
            target_persona=result['target_persona'],
            stage=result['stage'],
            brand=data['brand'],
            sequence_goal=result.get('sequence_goal', ''),
            success_metrics=result.get('success_metrics', []),
            generated_content=content
        )
        
        for email_data in result.get('emails', []):
            Email.objects.create(
                sequence=sequence,
                position=email_data['position'],
                delay_days=email_data['delay_days'],
                subject_line=email_data['subject_line'],
                preview_text=email_data.get('preview_text', ''),
                body_html=email_data['body'],
                body_text=email_data['body'],  # Would need text conversion
                cta_text=email_data.get('cta_text', ''),
                cta_url_param=email_data.get('cta_url_param', ''),
                purpose=email_data.get('purpose', '')
            )
        
        result['content_id'] = content.id
        result['sequence_id'] = sequence.id
        return result
    
    async def _generate_social_posts(self, agent: WriterAgent, data: Dict) -> Dict:
        """Generate social media posts."""
        
        # Get PAA question if provided
        paa_question = None
        if data.get('paa_question_id'):
            try:
                paa = PAA.objects.get(id=data['paa_question_id'])
                paa_question = {
                    'question_text': paa.question_text,
                    'primary_interpretation': paa.primary_intent,
                    'emotional_core': paa.emotional_trigger
                }
            except PAA.DoesNotExist:
                pass
        
        # Run async generation
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            result = loop.run_until_complete(
                agent.write_social_posts(
                    theme=data['theme'],
                    platforms=data['platforms'],
                    brand=data['brand'],
                    count_per_platform=data.get('count_per_platform', 1),
                    paa_question=paa_question,
                    customer_comment=data.get('customer_comment')
                )
            )
        finally:
            loop.close()
        
        if not result.get('success'):
            return result
        
        # Save to database
        content = GeneratedContent.objects.create(
            content_type='social_post',
            title=f"Social Posts: {result['theme']}",
            slug=slugify(f"social-{result['theme']}"),
            brand=data['brand'],
            content_text=json.dumps(result),
            prompt_version=agent.PROMPT_VERSION,
            generation_cost=result.get('cost', 0),
            created_by=self.request.user if self.request.user.is_authenticated else None
        )
        
        # Create SocialPost objects
        for post_data in result.get('posts', []):
            SocialPost.objects.create(
                platform=post_data['platform'],
                theme=result['theme'],
                post_text=post_data['post_text'],
                hashtags=post_data.get('hashtags', []),
                image_suggestion=post_data.get('image_suggestion', ''),
                best_time_to_post=post_data.get('best_time_to_post', ''),
                engagement_hook=post_data.get('engagement_hook', ''),
                generated_content=content
            )
        
        result['content_id'] = content.id
        return result
    
    async def _generate_ad_copy(self, agent: WriterAgent, data: Dict) -> Dict:
        """Generate ad copy variants."""
        
        # Run async generation
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        
        try:
            result = loop.run_until_complete(
                agent.write_ad_copy(
                    campaign_name=data['campaign_name'],
                    campaign_objective=data['campaign_objective'],
                    target_audience=data['target_audience'],
                    brand=data['brand'],
                    offer=data['offer'],
                    variant_count=data.get('variant_count', 5)
                )
            )
        finally:
            loop.close()
        
        if not result.get('success'):
            return result
        
        # Save to database
        content = GeneratedContent.objects.create(
            content_type='ad_copy',
            title=f"Ad Copy: {result['campaign_name']}",
            slug=slugify(f"ad-{result['campaign_name']}"),
            brand=data['brand'],
            content_text=json.dumps(result),
            prompt_version=agent.PROMPT_VERSION,
            generation_cost=result.get('cost', 0),
            created_by=self.request.user if self.request.user.is_authenticated else None
        )
        
        # Create AdCopy objects
        for variant_data in result.get('variants', []):
            AdCopy.objects.create(
                campaign_name=result['campaign_name'],
                campaign_objective=data['campaign_objective'],
                target_audience=data['target_audience'],
                offer=data['offer'],
                variant_id=variant_data['variant_id'],
                approach=variant_data['approach'],
                primary_text=variant_data['primary_text'],
                headline=variant_data['headline'],
                description=variant_data['description'],
                cta_button=variant_data['cta_button'],
                hook_element=variant_data.get('hook_element', ''),
                test_hypothesis=variant_data.get('test_hypothesis', ''),
                generated_content=content
            )
        
        result['content_id'] = content.id
        return result

@api_view(['GET'])
def list_content(request):
    """
    List generated content with filtering options.
    """
    try:
        content_type = request.GET.get('content_type')
        brand = request.GET.get('brand')
        status_filter = request.GET.get('status')
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        
        queryset = GeneratedContent.objects.all()
        
        if content_type:
            queryset = queryset.filter(content_type=content_type)
        if brand:
            queryset = queryset.filter(brand=brand)
        if status_filter:
            queryset = queryset.filter(status=status_filter)
        
        # Pagination
        start = (page - 1) * page_size
        end = start + page_size
        content_items = queryset[start:end]
        
        # Serialize data
        data = []
        for item in content_items:
            data.append({
                'id': item.id,
                'content_type': item.content_type,
                'title': item.title,
                'brand': item.brand,
                'status': item.status,
                'word_count': item.word_count,
                'generation_cost': float(item.generation_cost),
                'created_at': item.created_at.isoformat(),
                'created_by': item.created_by.username if item.created_by else None
            })
        
        return Response({
            'status': 'success',
            'content': data,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total': queryset.count()
            }
        })
        
    except Exception as e:
        logger.error(f"Error in list_content: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@api_view(['GET'])
def get_content(request, content_id):
    """
    Get specific content by ID.
    """
    try:
        content = GeneratedContent.objects.get(id=content_id)
        
        # Get related PAA questions
        paa_questions = list(content.source_paa_questions.values(
            'id', 'question_text', 'primary_intent'
        ))
        
        return Response({
            'status': 'success',
            'content': {
                'id': content.id,
                'content_type': content.content_type,
                'title': content.title,
                'slug': content.slug,
                'brand': content.brand,
                'content_text': content.content_text,
                'content_html': content.content_html,
                'meta_title': content.meta_title,
                'meta_description': content.meta_description,
                'target_keywords': content.target_keywords,
                'source_paa_questions': paa_questions,
                'status': content.status,
                'word_count': content.word_count,
                'generation_cost': float(content.generation_cost),
                'created_at': content.created_at.isoformat(),
                'created_by': content.created_by.username if content.created_by else None,
                'review_notes': content.review_notes
            }
        })
        
    except GeneratedContent.DoesNotExist:
        return Response({
            'status': 'error',
            'message': 'Content not found'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.error(f"Error in get_content: {str(e)}")
        return Response({
            'status': 'error',
            'message': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
