from django.urls import path
from . import views

urlpatterns = [
    # Content generation
    path('generate/', views.ContentGenerationView.as_view(), name='generate_content'),
    
    # Content management
    path('content/', views.list_content, name='list_content'),
    path('content/<int:content_id>/', views.get_content, name='get_content'),
]
