from django.db import models
from django.contrib.auth.models import User
from paa_processing.models import RelatedSearch

class TravelAdvisorResponse(models.Model):
    """
    Stores generated responses from TravelAdvisorAgent with anticipatory content tracking.
    """
    # Link to original inquiry
    inquiry_id = models.CharField(max_length=100, help_text="Reference to CustomerInquiry")
    
    # Core response data
    response_text = models.TextField(help_text="Generated customer-facing response")
    original_message = models.TextField(help_text="Original customer question")
    
    # Anticipatory response tracking
    anticipatory_topics_included = models.JSONField(default=list, help_text="Topics proactively addressed")
    anticipatory_content_used = models.BooleanField(default=False, help_text="Whether anticipatory content was included")
    related_searches_used = models.ManyToManyField(RelatedSearch, blank=True, help_text="Related searches used for anticipatory content")
    
    # Strategy and interpretation coverage
    disambiguation_strategy = models.CharField(max_length=50, default='none', 
                                             choices=[('none', 'None'), ('embedded', 'Embedded'), ('direct_question', 'Direct Question')])
    disambiguation_question = models.TextField(blank=True, help_text="Question to clarify customer intent")
    primary_interpretation_served = models.CharField(max_length=100, help_text="Primary interpretation addressed")
    secondary_interpretations_served = models.JSONField(default=list, help_text="Secondary interpretations addressed")
    
    # Brand and tone
    brand_voice = models.CharField(max_length=50, choices=[
        ('motherland_discovery', 'Motherland Discovery'),
        ('majestic_africa', 'Majestic Africa')
    ], help_text="Brand voice used")
    emotional_tone = models.CharField(max_length=50, default='warm_professional', help_text="Emotional tone of response")
    
    # Quality metrics
    confidence_in_response = models.FloatField(help_text="Agent confidence in response appropriateness (0-1)")
    
    # Gift of Africa tracking
    referral_mentioned = models.BooleanField(default=False, help_text="Whether referral program was mentioned")
    credits_mentioned = models.BooleanField(default=False, help_text="Whether customer credits were mentioned")
    bnpl_mentioned = models.BooleanField(default=False, help_text="Whether BNPL options were mentioned")
    savings_suggestions_made = models.JSONField(default=list, help_text="List of savings suggestions made")
    
    # Processing metadata
    model_used = models.CharField(max_length=100, default='claude-opus-4.5-20250514')
    effort_level = models.CharField(max_length=10, default='medium')
    tokens_used = models.IntegerField(default=0, help_text="Total tokens consumed")
    generation_time_ms = models.IntegerField(default=0, help_text="Response generation time in milliseconds")
    
    # Human review
    human_approved = models.BooleanField(default=False)
    human_edited = models.BooleanField(default=False)
    final_response = models.TextField(blank=True, help_text="Human-edited final response")
    reviewer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    review_notes = models.TextField(blank=True, help_text="Human reviewer feedback")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['inquiry_id']),
            models.Index(fields=['brand_voice']),
            models.Index(fields=['primary_interpretation_served']),
            models.Index(fields=['anticipatory_content_used']),
            models.Index(fields=['human_approved']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"Response {self.id}: {self.primary_interpretation_served} ({self.brand_voice})"

class AnticipatoryCoverage(models.Model):
    """
    Tracks which anticipatory topics are commonly included for different interpretation patterns.
    """
    interpretation_pattern = models.CharField(max_length=100, help_text="Primary interpretation code")
    journey_stage = models.CharField(max_length=50, choices=[
        ('awareness', 'Awareness'),
        ('consideration', 'Consideration'),
        ('decision', 'Decision'),
        ('logistics', 'Logistics')
    ])
    
    # Anticipatory topic tracking
    topic = models.CharField(max_length=200, help_text="Anticipatory topic addressed")
    inclusion_frequency = models.FloatField(help_text="How often this topic is included (0-1)")
    effectiveness_score = models.FloatField(null=True, blank=True, help_text="Human-rated effectiveness")
    
    # Usage statistics
    times_included = models.IntegerField(default=0)
    times_rated_helpful = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        unique_together = ['interpretation_pattern', 'journey_stage', 'topic']
        indexes = [
            models.Index(fields=['interpretation_pattern', 'journey_stage']),
            models.Index(fields=['effectiveness_score']),
        ]
    
    def __str__(self):
        return f"{self.interpretation_pattern} ({self.journey_stage}): {self.topic}"
