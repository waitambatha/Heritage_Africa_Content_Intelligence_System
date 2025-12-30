from django.contrib import admin
from .models import Seed, Keyword, PAA, FacebookComment, RelatedSearch

@admin.register(Seed)
class SeedAdmin(admin.ModelAdmin):
    list_display = ['id', 'category', 'seed', 'processed']
    list_filter = ['processed', 'category']
    search_fields = ['seed', 'category']

@admin.register(Keyword)
class KeywordAdmin(admin.ModelAdmin):
    list_display = ['keyword', 'category', 'competition', 'search_volume', 'extraction_date']
    list_filter = ['competition_level', 'category', 'extraction_date']
    search_fields = ['keyword', 'category']

@admin.register(PAA)
class PAAAdmin(admin.ModelAdmin):
    list_display = ['id', 'question_text_short', 'destination_country', 'primary_intent', 'processed', 'processing_date']
    list_filter = ['processed', 'destination_country', 'primary_intent', 'traveler_type']
    search_fields = ['question_text', 'destination_country', 'primary_intent']
    readonly_fields = ['question_hash', 'processing_date']
    
    def question_text_short(self, obj):
        return obj.question_text[:100] + "..." if len(obj.question_text) > 100 else obj.question_text
    question_text_short.short_description = "Question"

@admin.register(FacebookComment)
class FacebookCommentAdmin(admin.ModelAdmin):
    list_display = ['comment_id', 'comment_text_short', 'author_name', 'sentiment_score', 'processed']
    list_filter = ['processed', 'sentiment_score', 'extracted_date']
    search_fields = ['comment_text', 'author_name']
    readonly_fields = ['comment_id', 'extracted_date']
    
    def comment_text_short(self, obj):
        return obj.comment_text[:50] + "..." if len(obj.comment_text) > 50 else obj.comment_text
    comment_text_short.short_description = "Comment"

@admin.register(RelatedSearch)
class RelatedSearchAdmin(admin.ModelAdmin):
    list_display = ['search_id', 'search_text_short', 'processing_status', 'primary_interpretation', 'journey_stage']
    list_filter = ['processing_status', 'source_country', 'source_platform', 'journey_stage']
    search_fields = ['search_text', 'primary_interpretation']
    readonly_fields = ['search_id', 'search_hash', 'created_at', 'updated_at']
    
    def search_text_short(self, obj):
        return obj.search_text[:50] + "..." if obj.search_text and len(obj.search_text) > 50 else obj.search_text
    search_text_short.short_description = "Search Text"
