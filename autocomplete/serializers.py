from rest_framework import serializers
from .models import AutocompleteSuggestion, IntentCluster

class IntentClusterSerializer(serializers.ModelSerializer):
    class Meta:
        model = IntentCluster
        fields = [
            'id', 'cluster_name', 'canonical_phrase', 'market_segment',
            'primary_interpretation', 'secondary_interpretations',
            'typical_journey_stage', 'variant_count', 'created_at'
        ]

class AutocompleteSuggestionSerializer(serializers.ModelSerializer):
    intent_cluster = IntentClusterSerializer(read_only=True)
    
    class Meta:
        model = AutocompleteSuggestion
        fields = [
            'id', 'seed_term', 'suggestion_text', 'suggestion_position',
            'market_segment', 'destination_country', 'destination_region',
            'interpretation_signals', 'journey_stage', 'intent_cluster',
            'canonical_phrase', 'source_country', 'harvested_at',
            'analyzed_at', 'processed'
        ]

class AutocompleteMatchSerializer(serializers.Serializer):
    query_text = serializers.CharField()
    matched = serializers.BooleanField(read_only=True)
    cluster_id = serializers.CharField(read_only=True, allow_null=True)
    cluster_name = serializers.CharField(read_only=True, allow_null=True)
    confidence_boost = serializers.FloatField(read_only=True)
    interpretation_signals = serializers.DictField(read_only=True)
    market_segment = serializers.CharField(read_only=True, allow_null=True)
