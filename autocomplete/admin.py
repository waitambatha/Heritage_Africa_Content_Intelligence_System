from django.contrib import admin
from .models import AutocompleteSuggestion, IntentCluster

@admin.register(AutocompleteSuggestion)
class AutocompleteSuggestionAdmin(admin.ModelAdmin):
    list_display = [
        'suggestion_text', 'market_segment', 'destination_country',
        'journey_stage', 'processed', 'harvested_at'
    ]
    list_filter = [
        'processed', 'market_segment', 'journey_stage', 
        'destination_country', 'source_country'
    ]
    search_fields = ['suggestion_text', 'seed_term', 'destination_country']
    readonly_fields = ['suggestion_hash', 'harvested_at', 'analyzed_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('suggestion_text', 'seed_term', 'suggestion_position', 'source_country')
        }),
        ('Analysis Results', {
            'fields': ('market_segment', 'destination_country', 'destination_region', 
                      'journey_stage', 'canonical_phrase', 'interpretation_signals')
        }),
        ('Clustering', {
            'fields': ('intent_cluster',)
        }),
        ('Processing Metadata', {
            'fields': ('processed', 'suggestion_hash', 'harvested_at', 'analyzed_at'),
            'classes': ('collapse',)
        })
    )
    
    actions = ['mark_as_processed', 'mark_as_unprocessed']
    
    def mark_as_processed(self, request, queryset):
        queryset.update(processed=True)
    mark_as_processed.short_description = "Mark selected suggestions as processed"
    
    def mark_as_unprocessed(self, request, queryset):
        queryset.update(processed=False)
    mark_as_unprocessed.short_description = "Mark selected suggestions as unprocessed"

@admin.register(IntentCluster)
class IntentClusterAdmin(admin.ModelAdmin):
    list_display = [
        'cluster_name', 'market_segment', 'primary_interpretation',
        'variant_count', 'created_at'
    ]
    list_filter = ['market_segment', 'typical_journey_stage']
    search_fields = ['cluster_name', 'canonical_phrase', 'primary_interpretation']
    readonly_fields = ['created_at']
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('cluster_name', 'canonical_phrase', 'market_segment')
        }),
        ('Analysis', {
            'fields': ('primary_interpretation', 'secondary_interpretations', 'typical_journey_stage')
        }),
        ('Metrics', {
            'fields': ('variant_count', 'created_at')
        })
    )
