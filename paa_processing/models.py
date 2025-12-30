import uuid
import hashlib
from django.db import models
from django.contrib.postgres.fields import ArrayField

class Seed(models.Model):
    """Initial keyword seeds for PAA extraction"""
    category = models.TextField(blank=True, null=True)
    seed = models.TextField(blank=True, null=True, unique=True)
    processed = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'seeds'

    def __str__(self):
        return f"{self.category}: {self.seed}"

class Keyword(models.Model):
    """Extracted keywords with metrics"""
    category = models.TextField(blank=True, null=True)
    keyword = models.TextField()
    competition = models.FloatField(null=True, blank=True)
    competition_level = models.CharField(max_length=20, blank=True)
    extraction_date = models.DateTimeField(auto_now_add=True)
    cpc = models.FloatField(null=True, blank=True)
    high_top_of_page_bid = models.FloatField(null=True, blank=True)
    low_top_of_page_bid = models.FloatField(null=True, blank=True)
    search_volume = models.FloatField(null=True, blank=True)

    class Meta:
        db_table = 'keywords'

    def __str__(self):
        return self.keyword

class RelatedKeyword(models.Model):
    """Related keywords linking"""
    keyword = models.TextField()
    parent_keyword = models.IntegerField(null=True, blank=True)  # Changed from ForeignKey to IntegerField
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'relatedkeywords'

class MonthlySearch(models.Model):
    """Monthly search volume data"""
    keyword_id = models.IntegerField()  # Changed from ForeignKey to IntegerField
    year = models.IntegerField()
    month = models.IntegerField()
    search_volume = models.FloatField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'monthlysearches'

class ScoredSeed(models.Model):
    """Scored seeds for keyword generation"""
    category = models.TextField(blank=True, null=True)
    total_keywords_found = models.IntegerField(null=True, blank=True)
    score = models.FloatField(null=True, blank=True)
    processed = models.BooleanField(default=False)
    parent_keyword = models.IntegerField(null=True, blank=True)  # Changed from ForeignKey to IntegerField
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'scoredseeds'

class Category(models.Model):
    """Content categories"""
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'category'

class ContentCluster(models.Model):
    """Content clustering for organization"""
    cluster_name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    keywords = ArrayField(models.TextField(), blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'content_clusters'

class Country(models.Model):
    """Countries for source tracking"""
    country_code = models.CharField(max_length=10, unique=True)
    country = models.TextField()
    processed = models.BooleanField(default=True)

    class Meta:
        db_table = 'countries'

    def __str__(self):
        return f"{self.country_code}: {self.country}"

class SearchJourneyPath(models.Model):
    """User search journey tracking"""
    user_session = models.CharField(max_length=255, blank=True)
    search_sequence = models.IntegerField()
    search_query = models.TextField()
    paa_question_id = models.IntegerField(null=True, blank=True)  # Changed from ForeignKey to IntegerField
    timestamp = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'search_journey_paths'

class TokenList(models.Model):
    """Token frequency analysis"""
    token = models.TextField(unique=True)
    frequency = models.IntegerField(default=1)
    category = models.CharField(max_length=100, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'token_list'

class PAA(models.Model):
    """People Also Ask questions - matches original Data-for-SEO structure exactly"""
    
    # Core question data
    question_text = models.TextField(unique=True)
    question_hash = models.TextField(unique=True)
    
    # CRITICAL: Source country field - where the PAA question originated from
    source_country = models.CharField(max_length=50, blank=True, null=True, 
                                    help_text="Country code where this PAA question originated (US, IN, SG, etc.)")
    
    # Geographic dimensions (1-3)
    destination_country = models.CharField(max_length=100, blank=True, null=True)
    destination_region = models.CharField(max_length=100, blank=True, null=True)
    destination_specifics = models.TextField(blank=True, null=True)
    
    # Temporal dimensions (4-6)
    time_of_year = models.CharField(max_length=50, blank=True, null=True)
    trip_duration = models.CharField(max_length=50, blank=True, null=True)
    booking_timeline = models.CharField(max_length=50, blank=True, null=True)
    
    # Traveler dimensions (7-10)
    traveler_type = models.CharField(max_length=100, blank=True, null=True)
    group_size = models.CharField(max_length=50, blank=True, null=True)
    age_categories = models.TextField(blank=True, null=True)
    special_requirements = models.TextField(blank=True, null=True)
    
    # Intent dimensions (11-14)
    primary_intent = models.CharField(max_length=50, blank=True, null=True)
    secondary_intents = models.TextField(blank=True, null=True)
    booking_stage = models.TextField(blank=True, null=True)
    urgency_level = models.IntegerField(null=True, blank=True)
    
    # Concern dimensions (15-17)
    primary_concern = models.CharField(max_length=100, blank=True, null=True)
    safety_concerns = models.TextField(blank=True, null=True)
    logistical_concerns = models.TextField(blank=True, null=True)
    
    # Commercial dimensions (18-21)
    price_sensitivity = models.TextField(blank=True, null=True)
    budget_indicators = models.TextField(blank=True, null=True)
    value_expectations = models.TextField(blank=True, null=True)
    conversion_probability = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True)
    
    # Processing metadata
    processing_date = models.DateTimeField(auto_now_add=True)
    processing_model = models.CharField(max_length=50, default='claude-opus')
    confidence_score = models.DecimalField(max_digits=3, decimal_places=2, null=True, blank=True)
    
    # Additional analysis columns from original
    underlying_intent = models.TextField(blank=True, null=True)
    competition = models.FloatField(null=True, blank=True)
    competition_level = models.CharField(max_length=20, blank=True, null=True)
    category = models.TextField(blank=True, null=True)
    keyword_seed = models.TextField(blank=True, null=True)
    processed = models.BooleanField(default=False)
    duplicated = models.BooleanField(default=False)
    
    # Related searches processing status
    related_searches_processed = models.BooleanField(default=False)
    
    # Relationships - fix field names to match database columns
    seed_id = models.IntegerField(null=True, blank=True)  # Changed from ForeignKey to IntegerField
    parent_question = models.IntegerField(null=True, blank=True)  # Changed from ForeignKey to IntegerField
    
    # Additional fields from existing schema
    duplicated_id = models.IntegerField(null=True, blank=True)
    
    # Source country fields
    source_country_code = models.CharField(max_length=10, blank=True, null=True)

    class Meta:
        db_table = 'paa'
        ordering = ['-processing_date']
        indexes = [
            models.Index(fields=['destination_country', 'primary_intent']),
            models.Index(fields=['traveler_type', 'primary_concern']),
            models.Index(fields=['conversion_probability', 'price_sensitivity']),
            models.Index(fields=['source_country']),  # Critical index for source country analysis
            models.Index(fields=['processed']),
        ]

    def __str__(self):
        return f"PAA {self.id}: {self.question_text[:50]}... (from {self.source_country})"

class RelatedSearch(models.Model):
    """Related searches - matches existing heritage_africa.related_searches schema"""
    
    search_id = models.UUIDField(primary_key=True, default=uuid.uuid4)
    parent_paa_id = models.UUIDField(null=True, blank=True)
    search_text = models.TextField()
    # Removed search_text_normalized - it's a generated column in database
    search_hash = models.CharField(max_length=64, blank=True, null=True)
    search_position = models.IntegerField(null=True, blank=True)
    
    # Geographic and platform data
    source_country = models.CharField(max_length=10, blank=True, null=True)
    source_platform = models.CharField(max_length=50, blank=True, null=True)
    
    # Analysis results (JSONB and Arrays)
    interpretations = models.JSONField(default=dict, blank=True)
    primary_interpretation = models.CharField(max_length=100, blank=True, null=True)
    interpretation_confidence = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    anticipates_questions = ArrayField(models.TextField(), blank=True, null=True)
    journey_stage = models.CharField(max_length=50, blank=True, null=True)
    
    # Clustering data
    content_cluster_id = models.UUIDField(null=True, blank=True)
    cluster_keywords = ArrayField(models.TextField(), blank=True, null=True)
    semantic_similarity_to_parent = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    co_occurrence_frequency = models.IntegerField(null=True, blank=True)
    
    # Processing metadata
    processing_status = models.CharField(max_length=20, choices=[
        ('pending', 'Pending'),
        ('completed', 'Completed'),
        ('failed', 'Failed')
    ], blank=True, null=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'related_searches'

    def __str__(self):
        return f"{self.search_text[:50]}..."

class FacebookComment(models.Model):
    """Facebook comments for social intelligence - KEEP THIS"""
    comment_id = models.CharField(max_length=100, unique=True)
    post_id = models.CharField(max_length=100, blank=True)
    ad_id = models.CharField(max_length=100, blank=True)
    comment_text = models.TextField()
    author_name = models.CharField(max_length=255, blank=True)
    created_time = models.DateTimeField(null=True, blank=True)
    like_count = models.IntegerField(default=0)
    reply_count = models.IntegerField(default=0)
    sentiment_score = models.FloatField(null=True, blank=True)
    extracted_date = models.DateTimeField(auto_now_add=True)
    processed = models.BooleanField(default=False)
    embedding_vector = models.TextField(blank=True)

    class Meta:
        db_table = 'paa_processing_facebookcomment'  # Keep the prefix for this one

    def __str__(self):
        return f"Comment {self.comment_id}: {self.comment_text[:50]}..."
