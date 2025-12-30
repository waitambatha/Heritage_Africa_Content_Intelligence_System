from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.db.models import Q, Count, Avg
from .models import PAA, Seed, FacebookComment, RelatedSearch
# from .services import PAAPipeline, WeaviateService  # Temporarily commented out
from .serializers import PAASerializer, SeedSerializer, FacebookCommentSerializer

class PAAViewSet(viewsets.ModelViewSet):
    """ViewSet for PAA questions"""
    queryset = PAA.objects.all()
    serializer_class = PAASerializer
    
    def get_queryset(self):
        queryset = PAA.objects.all()
        
        # Filter by processing status
        processed = self.request.query_params.get('processed')
        if processed is not None:
            queryset = queryset.filter(processed=processed.lower() == 'true')
        
        # Filter by destination
        destination = self.request.query_params.get('destination')
        if destination:
            queryset = queryset.filter(destination_country__icontains=destination)
        
        # Filter by traveler type
        traveler_type = self.request.query_params.get('traveler_type')
        if traveler_type:
            queryset = queryset.filter(traveler_type__icontains=traveler_type)
        
        # Filter by commercial value
        min_value = self.request.query_params.get('min_commercial_value')
        if min_value:
            queryset = queryset.filter(commercial_value__gte=float(min_value))
        
        return queryset.order_by('-confidence_score', '-processing_date')
    
    @action(detail=False, methods=['post'])
    def process_question(self, request):
        """Process a new PAA question through the pipeline"""
        question_text = request.data.get('question_text')
        if not question_text:
            return Response(
                {'error': 'question_text is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            pipeline = PAAPipeline()
            paa = pipeline.process_paa_question(question_text)
            serializer = self.get_serializer(paa)
            return Response(serializer.data, status=status.HTTP_201_CREATED)
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=True, methods=['post'])
    def reprocess(self, request, pk=None):
        """Reprocess an existing PAA question"""
        paa = self.get_object()
        
        try:
            pipeline = PAAPipeline()
            updated_paa = pipeline.process_paa_question(paa.question_text)
            serializer = self.get_serializer(updated_paa)
            return Response(serializer.data)
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
    
    @action(detail=False, methods=['get'])
    def analytics(self, request):
        """Get PAA analytics and insights"""
        queryset = self.get_queryset()
        
        analytics = {
            'total_questions': queryset.count(),
            'processed_questions': queryset.filter(processed=True).count(),
            'avg_commercial_value': queryset.aggregate(
                avg_value=Avg('commercial_value')
            )['avg_value'] or 0,
            'avg_conversion_probability': queryset.aggregate(
                avg_prob=Avg('conversion_probability')
            )['avg_prob'] or 0,
            'top_destinations': list(
                queryset.values('destination_country')
                .annotate(count=Count('id'))
                .order_by('-count')[:10]
            ),
            'top_traveler_types': list(
                queryset.values('traveler_type')
                .annotate(count=Count('id'))
                .order_by('-count')[:10]
            ),
            'high_value_opportunities': queryset.filter(
                commercial_value__gte=5000,
                conversion_probability__gte=0.7
            ).count()
        }
        
        return Response(analytics)
    
    @action(detail=False, methods=['get'])
    def search_similar(self, request):
        """Search for similar PAA questions using semantic search"""
        query = request.query_params.get('q')
        if not query:
            return Response(
                {'error': 'Query parameter "q" is required'}, 
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            weaviate_service = WeaviateService()
            similar_paas = weaviate_service.find_similar_paas(query, limit=10)
            return Response({'similar_questions': similar_paas})
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class SeedViewSet(viewsets.ModelViewSet):
    """ViewSet for seed keywords"""
    queryset = Seed.objects.all()
    serializer_class = SeedSerializer
    
    @action(detail=True, methods=['post'])
    def process_seed(self, request, pk=None):
        """Process PAA questions for a specific seed"""
        seed = self.get_object()
        
        try:
            pipeline = PAAPipeline()
            
            # Get real PAA questions from DataForSEO API
            dataforseo = pipeline.dataforseo
            questions = dataforseo.get_paa_questions(seed.seed)
            
            processed_paas = []
            for question in questions:
                paa = pipeline.process_paa_question(question, seed)
                processed_paas.append(paa)
            
            seed.processed = True
            seed.save()
            
            serializer = PAASerializer(processed_paas, many=True)
            return Response({
                'message': f'Processed {len(processed_paas)} questions for seed: {seed.seed}',
                'paas': serializer.data
            })
            
        except Exception as e:
            return Response(
                {'error': str(e)}, 
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

class FacebookCommentViewSet(viewsets.ModelViewSet):
    """ViewSet for Facebook comments"""
    queryset = FacebookComment.objects.all()
    serializer_class = FacebookCommentSerializer
    
    def get_queryset(self):
        queryset = FacebookComment.objects.all()
        
        # Filter by processing status
        processed = self.request.query_params.get('processed')
        if processed is not None:
            queryset = queryset.filter(processed=processed.lower() == 'true')
        
        # Filter by sentiment
        sentiment = self.request.query_params.get('sentiment')
        if sentiment == 'positive':
            queryset = queryset.filter(sentiment_score__gt=0.1)
        elif sentiment == 'negative':
            queryset = queryset.filter(sentiment_score__lt=-0.1)
        elif sentiment == 'neutral':
            queryset = queryset.filter(sentiment_score__gte=-0.1, sentiment_score__lte=0.1)
        
        return queryset.order_by('-created_time')
    
    @action(detail=False, methods=['get'])
    def analytics(self, request):
        """Get Facebook comments analytics"""
        queryset = self.get_queryset()
        
        analytics = {
            'total_comments': queryset.count(),
            'avg_sentiment': queryset.aggregate(
                avg_sentiment=Avg('sentiment_score')
            )['avg_sentiment'] or 0,
            'positive_comments': queryset.filter(sentiment_score__gt=0.1).count(),
            'negative_comments': queryset.filter(sentiment_score__lt=-0.1).count(),
            'neutral_comments': queryset.filter(
                sentiment_score__gte=-0.1, sentiment_score__lte=0.1
            ).count(),
            'avg_engagement': queryset.aggregate(
                avg_likes=Avg('like_count'),
                avg_replies=Avg('reply_count')
            )
        }
        
        return Response(analytics)
