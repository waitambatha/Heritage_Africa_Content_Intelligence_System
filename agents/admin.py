from django.contrib import admin
from .models import CustomerInquiry, AgentResponse, CalibrationData, FewShotExample

@admin.register(CustomerInquiry)
class CustomerInquiryAdmin(admin.ModelAdmin):
    list_display = ['id', 'question_preview', 'primary_interpretation', 'primary_confidence', 'brand_fit', 'human_reviewed', 'created_at']
    list_filter = ['primary_interpretation', 'brand_fit', 'human_reviewed', 'effort_level', 'channel']
    search_fields = ['question_text', 'customer_id']
    readonly_fields = ['created_at', 'tokens_used', 'processing_time_ms']
    
    def question_preview(self, obj):
        return obj.question_text[:50] + '...' if len(obj.question_text) > 50 else obj.question_text
    question_preview.short_description = 'Question'

@admin.register(AgentResponse)
class AgentResponseAdmin(admin.ModelAdmin):
    list_display = ['id', 'agent_name', 'inquiry_preview', 'human_approved', 'created_at']
    list_filter = ['agent_name', 'human_approved', 'effort_level']
    search_fields = ['response_content', 'inquiry__question_text']
    
    def inquiry_preview(self, obj):
        return obj.inquiry.question_text[:30] + '...' if len(obj.inquiry.question_text) > 30 else obj.inquiry.question_text
    inquiry_preview.short_description = 'Inquiry'

@admin.register(CalibrationData)
class CalibrationDataAdmin(admin.ModelAdmin):
    list_display = ['id', 'predicted_interpretation', 'actual_interpretation', 'predicted_confidence', 'was_correct', 'confidence_bucket']
    list_filter = ['was_correct', 'confidence_bucket', 'predicted_interpretation']
    readonly_fields = ['created_at']

@admin.register(FewShotExample)
class FewShotExampleAdmin(admin.ModelAdmin):
    list_display = ['id', 'correct_interpretation', 'times_retrieved', 'last_used', 'created_at']
    list_filter = ['correct_interpretation']
    search_fields = ['example_text', 'contrastive_reasoning']
    readonly_fields = ['times_retrieved', 'last_used', 'created_at']
