import uuid
import hashlib
from django.db import models

class IntentCluster(models.Model):
    """Intent clusters for grouping similar autocomplete suggestions"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    cluster_name = models.CharField(max_length=255)
    canonical_phrase = models.CharField(max_length=500)
    market_segment = models.CharField(max_length=50, choices=[
        ('diaspora_heritage', 'Diaspora Heritage'),
        ('luxury_safari', 'Luxury Safari'),
        ('business_travel', 'Business Travel'),
        ('educational_travel', 'Educational Travel'),
        ('general_travel', 'General Travel')
    ])
    primary_interpretation = models.CharField(max_length=100)
    secondary_interpretations = models.JSONField(default=dict, blank=True)
    typical_journey_stage = models.CharField(max_length=50, choices=[
        ('awareness', 'Awareness'),
        ('consideration', 'Consideration'),
        ('decision', 'Decision'),
        ('logistics', 'Logistics')
    ])
    variant_count = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['canonical_phrase', 'market_segment']
        indexes = [
            models.Index(fields=['market_segment']),
        ]

    def __str__(self):
        return f"{self.cluster_name} ({self.market_segment})"

class AutocompleteSuggestion(models.Model):
    """Google autocomplete suggestions with analysis"""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    seed_term = models.CharField(max_length=255)
    suggestion_text = models.CharField(max_length=500)
    suggestion_position = models.IntegerField()
    
    # Link to PAA questions
    parent_paa_id = models.UUIDField(null=True, blank=True, help_text="Links to PAA question that generated this suggestion")
    
    market_segment = models.CharField(max_length=50, choices=[
        ('diaspora_heritage', 'Diaspora Heritage'),
        ('luxury_safari', 'Luxury Safari'),
        ('business_travel', 'Business Travel'),
        ('educational_travel', 'Educational Travel'),
        ('general_travel', 'General Travel')
    ], null=True, blank=True)
    destination_country = models.CharField(max_length=100, blank=True)
    destination_region = models.CharField(max_length=100, blank=True)
    interpretation_signals = models.JSONField(default=dict, blank=True)
    journey_stage = models.CharField(max_length=50, choices=[
        ('awareness', 'Awareness'),
        ('consideration', 'Consideration'),
        ('decision', 'Decision'),
        ('logistics', 'Logistics')
    ], blank=True)
    intent_cluster = models.ForeignKey(IntentCluster, on_delete=models.SET_NULL, null=True, blank=True)
    canonical_phrase = models.CharField(max_length=500, blank=True)
    source_country = models.CharField(max_length=10, default='US')
    harvested_at = models.DateTimeField(auto_now_add=True)
    analyzed_at = models.DateTimeField(null=True, blank=True)
    suggestion_hash = models.CharField(max_length=64)
    processed = models.BooleanField(default=False)

    class Meta:
        unique_together = ['suggestion_hash', 'seed_term']
        indexes = [
            models.Index(fields=['suggestion_hash']),
            models.Index(fields=['market_segment']),
            models.Index(fields=['intent_cluster']),
            models.Index(fields=['processed']),
            models.Index(fields=['parent_paa_id']),
        ]

    def save(self, *args, **kwargs):
        if not self.suggestion_hash:
            self.suggestion_hash = hashlib.sha256(
                self.suggestion_text.lower().strip().encode()
            ).hexdigest()
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.suggestion_text} ({self.market_segment})"
