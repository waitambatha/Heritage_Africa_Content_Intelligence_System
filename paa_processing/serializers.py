from rest_framework import serializers
from .models import PAA, Seed, FacebookComment, RelatedSearch

class RelatedSearchSerializer(serializers.ModelSerializer):
    class Meta:
        model = RelatedSearch
        fields = ['search_text', 'search_position', 'source_country']

class PAASerializer(serializers.ModelSerializer):
    
    class Meta:
        model = PAA
        fields = [
            'id', 'question_text', 'question_hash', 'source_country',
            # Geographic dimensions
            'destination_country', 'destination_region', 'destination_specifics',
            # Temporal dimensions  
            'time_of_year', 'trip_duration', 'booking_timeline',
            # Traveler dimensions
            'traveler_type', 'group_size', 'age_categories', 'special_requirements',
            # Intent dimensions
            'primary_intent', 'secondary_intents', 'booking_stage', 'urgency_level',
            # Concern dimensions
            'primary_concern', 'safety_concerns', 'logistical_concerns',
            # Commercial dimensions
            'price_sensitivity', 'budget_indicators', 'value_expectations', 'conversion_probability',
            # Processing metadata
            'processing_date', 'processing_model', 'confidence_score', 'underlying_intent',
            # Additional analysis
            'competition', 'competition_level', 'category', 'keyword_seed', 'processed',
            # Relationships and duplicates
            'duplicated', 'related_searches_processed', 'seed_id', 'parent_question', 
            'duplicated_id', 'source_country_code'
        ]
        read_only_fields = ['id', 'question_hash', 'processing_date']

class SeedSerializer(serializers.ModelSerializer):
    paa_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Seed
        fields = ['id', 'category', 'seed', 'processed', 'paa_count']
        read_only_fields = ['id']
    
    def get_paa_count(self, obj):
        return obj.paa_set.count()

class FacebookCommentSerializer(serializers.ModelSerializer):
    class Meta:
        model = FacebookComment
        fields = [
            'id', 'comment_id', 'post_id', 'ad_id', 'comment_text',
            'author_name', 'created_time', 'like_count', 'reply_count',
            'sentiment_score', 'extracted_date', 'processed'
        ]
        read_only_fields = ['id', 'extracted_date']

class PAAAnalyticsSerializer(serializers.Serializer):
    """Serializer for PAA analytics data"""
    total_questions = serializers.IntegerField()
    processed_questions = serializers.IntegerField()
    avg_commercial_value = serializers.FloatField()
    avg_conversion_probability = serializers.FloatField()
    top_destinations = serializers.ListField()
    top_traveler_types = serializers.ListField()
    high_value_opportunities = serializers.IntegerField()

class SimilarPAASerializer(serializers.Serializer):
    """Serializer for similar PAA search results"""
    question_text = serializers.CharField()
    distance = serializers.FloatField()
    commercial_value = serializers.FloatField()
    priority_score = serializers.FloatField()
