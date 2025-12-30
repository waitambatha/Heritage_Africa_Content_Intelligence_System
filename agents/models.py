from django.db import models
from django.contrib.auth.models import User
import json

class CustomerInquiry(models.Model):
    """
    Stores customer inquiries with raw content and analysis results.
    """
    # Basic inquiry data
    question_text = models.TextField(help_text="Original customer question")
    channel = models.CharField(max_length=50, default='api', help_text="Source channel (whatsapp, email, chat, api)")
    customer_id = models.CharField(max_length=100, blank=True, null=True, help_text="Customer identifier if available")
    
    # Analysis results
    analysis_result = models.JSONField(help_text="EvaluationAgent analysis results")
    primary_interpretation = models.CharField(max_length=100, help_text="Primary interpretation category")
    primary_confidence = models.FloatField(help_text="Confidence in primary interpretation")
    brand_fit = models.CharField(max_length=50, help_text="Brand fit assessment")
    
    # Processing metadata
    model_used = models.CharField(max_length=100, default='claude-opus-4.5-20250514')
    effort_level = models.CharField(max_length=10, help_text="Effort level used (low, medium, high)")
    tokens_used = models.IntegerField(help_text="Total tokens consumed")
    processing_time_ms = models.IntegerField(help_text="Processing time in milliseconds")
    
    # Human review
    human_reviewed = models.BooleanField(default=False)
    human_selected_interpretation = models.CharField(max_length=100, blank=True, null=True)
    human_reviewer = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    review_notes = models.TextField(blank=True, help_text="Human reviewer notes")
    contrastive_reasoning = models.TextField(blank=True, help_text="Why human selection differs from AI")
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['primary_interpretation']),
            models.Index(fields=['brand_fit']),
            models.Index(fields=['human_reviewed']),
            models.Index(fields=['created_at']),
        ]
    
    def __str__(self):
        return f"Inquiry {self.id}: {self.question_text[:50]}..."

class AgentResponse(models.Model):
    """
    Stores generated responses from various agents.
    """
    inquiry = models.ForeignKey(CustomerInquiry, on_delete=models.CASCADE, related_name='responses')
    agent_name = models.CharField(max_length=50, help_text="Agent that generated response")
    response_content = models.TextField(help_text="Generated response content")
    
    # Generation metadata
    model_used = models.CharField(max_length=100, default='claude-opus-4.5-20250514')
    effort_level = models.CharField(max_length=10)
    tokens_used = models.IntegerField()
    generation_time_ms = models.IntegerField()
    
    # Quality tracking
    human_approved = models.BooleanField(default=False)
    human_edited = models.BooleanField(default=False)
    final_response = models.TextField(blank=True, help_text="Human-edited final response")
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Response {self.id} by {self.agent_name}"

class CalibrationData(models.Model):
    """
    Tracks prediction accuracy for confidence calibration.
    """
    inquiry = models.OneToOneField(CustomerInquiry, on_delete=models.CASCADE)
    predicted_interpretation = models.CharField(max_length=100)
    predicted_confidence = models.FloatField()
    actual_interpretation = models.CharField(max_length=100, help_text="Human-verified correct interpretation")
    was_correct = models.BooleanField(help_text="Whether AI prediction was correct")
    
    # Calibration metrics
    confidence_bucket = models.CharField(max_length=20, help_text="e.g., '0.7-0.8' for grouping")
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['confidence_bucket']),
            models.Index(fields=['was_correct']),
        ]

class FewShotExample(models.Model):
    """
    Stores reviewed examples for dynamic few-shot learning.
    """
    inquiry = models.OneToOneField(CustomerInquiry, on_delete=models.CASCADE)
    example_text = models.TextField(help_text="Question text for similarity matching")
    correct_interpretation = models.CharField(max_length=100)
    contrastive_reasoning = models.TextField(help_text="Why this interpretation vs alternatives")
    
    # Vector embedding for similarity search (would integrate with Weaviate)
    embedding_id = models.CharField(max_length=100, blank=True, help_text="Weaviate object ID")
    
    # Usage tracking
    times_retrieved = models.IntegerField(default=0)
    last_used = models.DateTimeField(null=True, blank=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Example {self.id}: {self.correct_interpretation}"

class ReviewQueue(models.Model):
    """
    Queue for human review assignments.
    """
    PRIORITY_CHOICES = [
        ('highest', 'Highest'),
        ('high', 'High'),
        ('medium', 'Medium'),
        ('low', 'Low'),
    ]
    
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('skipped', 'Skipped'),
    ]
    
    SOURCE_CHOICES = [
        ('low_confidence', 'Low Confidence'),
        ('low_gap', 'Low Gap'),
        ('manual_flag', 'Manual Flag'),
        ('random_sample', 'Random Sample'),
        ('customer_correction', 'Customer Correction'),
    ]
    
    inquiry = models.ForeignKey(CustomerInquiry, on_delete=models.CASCADE)
    assigned_to = models.CharField(max_length=100, default='michael')
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    source = models.CharField(max_length=50, choices=SOURCE_CHOICES)
    assigned_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        indexes = [
            models.Index(fields=['assigned_to', 'status']),
            models.Index(fields=['priority', 'assigned_at']),
        ]

class HumanReview(models.Model):
    """
    Enhanced human review with quality ratings and pattern tracking.
    """
    inquiry = models.OneToOneField(CustomerInquiry, on_delete=models.CASCADE)
    reviewer_id = models.CharField(max_length=100, default='michael')
    
    # Core review
    original_interpretations = models.JSONField(help_text="What system produced")
    selected_interpretation = models.CharField(max_length=100)
    selected_codes = models.JSONField(default=list, help_text="If MULTIPLE selected")
    custom_interpretation = models.TextField(blank=True, help_text="If OTHER selected")
    contrastive_reasoning = models.TextField()
    
    # Quality ratings
    response_quality_rating = models.IntegerField(help_text="1-5 scale")
    response_quality_notes = models.TextField(blank=True)
    teaching_value = models.IntegerField(default=3, help_text="1-5 scale")
    
    # Pattern tracking
    misinterpretation_patterns = models.JSONField(default=list)
    pattern_notes = models.TextField(blank=True)
    
    # Context captured
    autocomplete_cluster = models.CharField(max_length=255, blank=True)
    journey_stage = models.CharField(max_length=50, blank=True)
    market_segment = models.CharField(max_length=20)
    
    # Timestamps
    review_started_at = models.DateTimeField()
    review_completed_at = models.DateTimeField(auto_now_add=True)
    review_duration_seconds = models.IntegerField()
    
    class Meta:
        indexes = [
            models.Index(fields=['teaching_value']),
            models.Index(fields=['response_quality_rating']),
            models.Index(fields=['reviewer_id']),
            models.Index(fields=['market_segment']),
        ]
