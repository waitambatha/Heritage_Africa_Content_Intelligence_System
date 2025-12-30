from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import AllowAny
from django.db.models import Count, Q
from .models import AutocompleteSuggestion, IntentCluster
from .serializers import (
    AutocompleteSuggestionSerializer, 
    IntentClusterSerializer,
    AutocompleteMatchSerializer
)
from .services import AutocompleteMatcher, AutocompletePipeline

class AutocompleteSuggestionViewSet(viewsets.ModelViewSet):
    queryset = AutocompleteSuggestion.objects.all()
    serializer_class = AutocompleteSuggestionSerializer
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        queryset = AutocompleteSuggestion.objects.all()
        
        # Filter by processing status
        processed = self.request.query_params.get('processed')
        if processed is not None:
            queryset = queryset.filter(processed=processed.lower() == 'true')
        
        # Filter by market segment
        market_segment = self.request.query_params.get('market_segment')
        if market_segment:
            queryset = queryset.filter(market_segment=market_segment)
        
        # Filter by destination
        destination = self.request.query_params.get('destination')
        if destination:
            queryset = queryset.filter(destination_country__icontains=destination)
        
        return queryset.select_related('intent_cluster').order_by('-harvested_at')
    
    @action(detail=False, methods=['post'])
    def match_query(self, request):
        """Match a query against autocomplete patterns"""
        serializer = AutocompleteMatchSerializer(data=request.data)
        if serializer.is_valid():
            query_text = serializer.validated_data['query_text']
            matcher = AutocompleteMatcher()
            match_result = matcher.match(query_text)
            
            response_data = {
                'query_text': query_text,
                'matched': match_result.matched,
                'cluster_id': match_result.cluster_id,
                'cluster_name': match_result.cluster_name,
                'confidence_boost': match_result.confidence_boost,
                'interpretation_signals': match_result.interpretation_signals,
                'market_segment': match_result.market_segment
            }
            
            return Response(response_data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    @action(detail=False, methods=['get'])
    def analytics(self, request):
        """Get autocomplete analytics"""
        total_suggestions = AutocompleteSuggestion.objects.count()
        processed_suggestions = AutocompleteSuggestion.objects.filter(processed=True).count()
        
        # Market segment distribution
        market_segments = AutocompleteSuggestion.objects.filter(
            processed=True
        ).values('market_segment').annotate(
            count=Count('id')
        ).order_by('-count')
        
        # Top destinations
        destinations = AutocompleteSuggestion.objects.filter(
            processed=True,
            destination_country__isnull=False
        ).exclude(
            destination_country=''
        ).values('destination_country').annotate(
            count=Count('id')
        ).order_by('-count')[:10]
        
        # Intent clusters
        cluster_count = IntentCluster.objects.count()
        top_clusters = IntentCluster.objects.order_by('-variant_count')[:10]
        
        return Response({
            'total_suggestions': total_suggestions,
            'processed_suggestions': processed_suggestions,
            'processing_rate': processed_suggestions / total_suggestions if total_suggestions > 0 else 0,
            'market_segments': list(market_segments),
            'top_destinations': list(destinations),
            'cluster_count': cluster_count,
            'top_clusters': IntentClusterSerializer(top_clusters, many=True).data
        })

class IntentClusterViewSet(viewsets.ModelViewSet):
    queryset = IntentCluster.objects.all()
    serializer_class = IntentClusterSerializer
    permission_classes = [AllowAny]
    
    def get_queryset(self):
        queryset = IntentCluster.objects.all()
        
        # Filter by market segment
        market_segment = self.request.query_params.get('market_segment')
        if market_segment:
            queryset = queryset.filter(market_segment=market_segment)
        
        return queryset.order_by('-variant_count')
    
    @action(detail=True, methods=['get'])
    def suggestions(self, request, pk=None):
        """Get all suggestions in this cluster"""
        cluster = self.get_object()
        suggestions = AutocompleteSuggestion.objects.filter(intent_cluster=cluster)
        serializer = AutocompleteSuggestionSerializer(suggestions, many=True)
        return Response(serializer.data)
