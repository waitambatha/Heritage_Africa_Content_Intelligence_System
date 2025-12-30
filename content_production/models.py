from django.db import models
from django.contrib.auth.models import User
from paa_processing.models import PAA

class GeneratedContent(models.Model):
    """
    Stores all generated content from WriterAgent.
    """
    CONTENT_TYPES = [
        ('article', 'Article'),
        ('email_sequence', 'Email Sequence'),
        ('social_post', 'Social Post'),
        ('ad_copy', 'Ad Copy'),
        ('landing_page', 'Landing Page'),
    ]
    
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('review', 'Under Review'),
        ('approved', 'Approved'),
        ('published', 'Published'),
        ('archived', 'Archived'),
    ]
    
    BRAND_CHOICES = [
        ('motherland_discovery', 'Motherland Discovery'),
        ('majestic_africa', 'Majestic Africa'),
    ]
    
    # Basic content info
    content_type = models.CharField(max_length=50, choices=CONTENT_TYPES)
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)
    brand = models.CharField(max_length=50, choices=BRAND_CHOICES)
    
    # Content data
    content_text = models.TextField(help_text="Raw content in markdown")
    content_html = models.TextField(blank=True, help_text="HTML version of content")
    
    # SEO metadata
    meta_title = models.CharField(max_length=60, blank=True)
    meta_description = models.CharField(max_length=155, blank=True)
    target_keywords = models.JSONField(default=list, help_text="Target keywords for SEO")
    
    # Source tracking
    source_paa_questions = models.ManyToManyField(PAA, blank=True, help_text="PAA questions that inspired this content")
    source_data = models.JSONField(default=dict, help_text="Additional source data and insights")
    
    # Generation metadata
    prompt_version = models.CharField(max_length=20, help_text="WriterAgent prompt version used")
    model_version = models.CharField(max_length=50, help_text="Claude model version used")
    generation_cost = models.DecimalField(max_digits=8, decimal_places=4, default=0, help_text="Cost in USD")
    tokens_used = models.IntegerField(default=0)
    
    # Content metrics
    word_count = models.IntegerField(default=0)
    readability_score = models.FloatField(null=True, blank=True)
    seo_score = models.FloatField(null=True, blank=True)
    
    # Workflow
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    created_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='created_content')
    reviewed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviewed_content')
    published_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='published_content')
    
    # Timestamps
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    published_at = models.DateTimeField(null=True, blank=True)
    
    # Review feedback
    review_notes = models.TextField(blank=True)
    revision_count = models.IntegerField(default=0)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['content_type', 'brand']),
            models.Index(fields=['status']),
            models.Index(fields=['created_at']),
            models.Index(fields=['published_at']),
        ]
    
    def __str__(self):
        return f"{self.get_content_type_display()}: {self.title}"

class EmailSequence(models.Model):
    """
    Stores email sequences with individual emails.
    """
    SEQUENCE_STAGES = [
        ('awareness', 'Awareness'),
        ('consideration', 'Consideration'),
        ('decision', 'Decision'),
        ('retention', 'Retention'),
    ]
    
    # Sequence info
    sequence_name = models.CharField(max_length=100)
    target_persona = models.CharField(max_length=100)
    stage = models.CharField(max_length=20, choices=SEQUENCE_STAGES)
    brand = models.CharField(max_length=50, choices=GeneratedContent.BRAND_CHOICES)
    
    # Sequence metadata
    sequence_goal = models.TextField(help_text="Overall goal of the sequence")
    success_metrics = models.JSONField(default=list, help_text="Success metrics to track")
    
    # Source content reference
    generated_content = models.OneToOneField(GeneratedContent, on_delete=models.CASCADE)
    
    # Performance tracking
    total_sends = models.IntegerField(default=0)
    total_opens = models.IntegerField(default=0)
    total_clicks = models.IntegerField(default=0)
    total_conversions = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['sequence_name', 'brand']
    
    def __str__(self):
        return f"{self.sequence_name} ({self.brand})"

class Email(models.Model):
    """
    Individual emails within a sequence.
    """
    sequence = models.ForeignKey(EmailSequence, on_delete=models.CASCADE, related_name='emails')
    
    # Email details
    position = models.IntegerField(help_text="Order in sequence")
    delay_days = models.IntegerField(help_text="Days after previous email")
    subject_line = models.CharField(max_length=100)
    preview_text = models.CharField(max_length=90, blank=True)
    body_html = models.TextField(help_text="Email body in HTML")
    body_text = models.TextField(help_text="Plain text version")
    
    # CTA
    cta_text = models.CharField(max_length=50, blank=True)
    cta_url_param = models.CharField(max_length=100, blank=True, help_text="UTM parameters")
    
    # Email metadata
    purpose = models.TextField(help_text="What this email accomplishes")
    
    # Performance tracking
    sends = models.IntegerField(default=0)
    opens = models.IntegerField(default=0)
    clicks = models.IntegerField(default=0)
    conversions = models.IntegerField(default=0)
    
    class Meta:
        unique_together = ['sequence', 'position']
        ordering = ['sequence', 'position']
    
    def __str__(self):
        return f"{self.sequence.sequence_name} - Email {self.position}"

class SocialPost(models.Model):
    """
    Social media posts generated by WriterAgent.
    """
    PLATFORMS = [
        ('facebook', 'Facebook'),
        ('instagram', 'Instagram'),
        ('linkedin', 'LinkedIn'),
        ('twitter', 'Twitter/X'),
    ]
    
    # Post details
    platform = models.CharField(max_length=20, choices=PLATFORMS)
    theme = models.CharField(max_length=100)
    post_text = models.TextField()
    hashtags = models.JSONField(default=list)
    
    # Content suggestions
    image_suggestion = models.TextField(blank=True)
    best_time_to_post = models.CharField(max_length=50, blank=True)
    engagement_hook = models.TextField(blank=True)
    
    # Source content reference
    generated_content = models.ForeignKey(GeneratedContent, on_delete=models.CASCADE, related_name='social_posts')
    
    # Performance tracking
    posted_at = models.DateTimeField(null=True, blank=True)
    likes = models.IntegerField(default=0)
    shares = models.IntegerField(default=0)
    comments = models.IntegerField(default=0)
    clicks = models.IntegerField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.get_platform_display()}: {self.theme}"

class AdCopy(models.Model):
    """
    Advertisement copy variants for campaigns.
    """
    APPROACHES = [
        ('emotional', 'Emotional'),
        ('logical', 'Logical'),
        ('social_proof', 'Social Proof'),
        ('urgency', 'Urgency'),
        ('story', 'Story'),
    ]
    
    # Campaign info
    campaign_name = models.CharField(max_length=100)
    campaign_objective = models.CharField(max_length=100)
    target_audience = models.CharField(max_length=200)
    offer = models.TextField()
    
    # Ad variant details
    variant_id = models.IntegerField()
    approach = models.CharField(max_length=20, choices=APPROACHES)
    primary_text = models.TextField(help_text="Main ad text (500 chars max)")
    headline = models.CharField(max_length=40)
    description = models.CharField(max_length=30)
    cta_button = models.CharField(max_length=20)
    
    # Testing metadata
    hook_element = models.TextField(help_text="What makes this stop scrolling")
    test_hypothesis = models.TextField(help_text="What we're testing with this variant")
    
    # Source content reference
    generated_content = models.ForeignKey(GeneratedContent, on_delete=models.CASCADE, related_name='ad_copies')
    
    # Performance tracking
    impressions = models.IntegerField(default=0)
    clicks = models.IntegerField(default=0)
    conversions = models.IntegerField(default=0)
    cost = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        unique_together = ['campaign_name', 'variant_id']
        ordering = ['campaign_name', 'variant_id']
    
    def __str__(self):
        return f"{self.campaign_name} - Variant {self.variant_id}"

class ContentPerformance(models.Model):
    """
    Tracks performance metrics for published content.
    """
    content = models.OneToOneField(GeneratedContent, on_delete=models.CASCADE)
    
    # Traffic metrics
    page_views = models.IntegerField(default=0)
    unique_visitors = models.IntegerField(default=0)
    bounce_rate = models.FloatField(default=0)
    avg_time_on_page = models.IntegerField(default=0, help_text="Seconds")
    
    # SEO metrics
    organic_traffic = models.IntegerField(default=0)
    keyword_rankings = models.JSONField(default=dict, help_text="Keyword -> position mapping")
    backlinks = models.IntegerField(default=0)
    
    # Conversion metrics
    leads_generated = models.IntegerField(default=0)
    bookings_attributed = models.IntegerField(default=0)
    revenue_attributed = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    
    # Social metrics
    social_shares = models.IntegerField(default=0)
    social_comments = models.IntegerField(default=0)
    
    # Last updated
    last_updated = models.DateTimeField(auto_now=True)
    
    def __str__(self):
        return f"Performance: {self.content.title}"
