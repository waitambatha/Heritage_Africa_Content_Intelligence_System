from django.urls import path
from . import views

urlpatterns = [
    # Generate travel advisor response
    path('generate/', views.TravelAdvisorView.as_view(), name='generate_response'),
    
    # Standalone travel advisor endpoint
    path('ask/', views.generate_standalone_response, name='standalone_response'),
    
    # List and retrieve responses
    path('responses/', views.list_responses, name='list_responses'),
    path('responses/<int:response_id>/', views.get_response, name='get_response'),
    
    # Human review
    path('responses/<int:response_id>/review/', views.review_response, name='review_response'),
    
    # Analytics and metrics
    path('metrics/anticipatory/', views.anticipatory_metrics, name='anticipatory_metrics'),
]
