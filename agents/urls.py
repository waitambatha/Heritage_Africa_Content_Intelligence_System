from django.urls import path
from . import views

urlpatterns = [
    # Main analysis endpoint
    path('analyze/', views.analyze_question, name='analyze_question'),
    
    # Full system integration endpoint
    path('complete/', views.full_system_integration, name='full_system_integration'),
    
    # Inquiry management
    path('inquiries/', views.list_inquiries, name='list_inquiries'),
    path('inquiries/<int:inquiry_id>/', views.get_inquiry, name='get_inquiry'),
    path('inquiries/<int:inquiry_id>/context/', views.get_context_panel, name='get_context_panel'),
    path('inquiries/<int:inquiry_id>/review/', views.submit_human_review, name='submit_human_review'),
    
    # Enhanced human review system
    path('review/queue/', views.review_queue, name='review_queue'),
    path('review/question/<int:inquiry_id>/', views.review_question, name='review_question'),
    path('review/question/<int:inquiry_id>/submit/', views.submit_enhanced_review, name='submit_enhanced_review'),
    path('review/interface/', views.human_review_interface, name='human_review_interface'),
    path('review/interface/<int:inquiry_id>/', views.human_review_interface, name='human_review_interface_with_id'),
    
    # Question submission
    path('submit/', views.submit_question_page, name='submit_question_page'),
    
    # System monitoring
    path('stats/', views.system_stats, name='system_stats'),
]
