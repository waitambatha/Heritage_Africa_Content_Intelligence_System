from django.contrib import admin
from django.urls import path, include, re_path
from django.conf import settings
from django.conf.urls.static import static
from . import views

# Swagger imports
from rest_framework import permissions
from drf_yasg.views import get_schema_view
from drf_yasg import openapi

# Swagger schema view
schema_view = get_schema_view(
    openapi.Info(
        title="Heritage Africa Content Intelligence API",
        default_version='v1',
        description="API for Heritage Africa Content Intelligence System with all-Opus architecture",
        contact=openapi.Contact(email="api@heritageafrica.com"),
        license=openapi.License(name="Proprietary License"),
    ),
    public=True,
    permission_classes=[permissions.AllowAny],
)

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('paa-analysis/', views.paa_analysis, name='paa_analysis'),
    path('autocomplete-insights/', views.autocomplete_insights, name='autocomplete_insights'),
    
    # API Documentation
    path('swagger.json', schema_view.without_ui(cache_timeout=0), name='schema-json'),
    path('swagger/', schema_view.with_ui('swagger', cache_timeout=0), name='schema-swagger-ui'),
    path('redoc/', schema_view.with_ui('redoc', cache_timeout=0), name='schema-redoc'),
    
    # Human Review API endpoints
    path('api/review/queue/', views.get_review_queue, name='review_queue'),
    path('api/review/analyze/', views.analyze_paa_question, name='analyze_paa'),
    path('api/review/submit/', views.submit_human_review, name='submit_review'),
    
    # API endpoints
    path('api/v1/', include('agents.urls')),
    path('api/paa/', include('paa_processing.urls')),
    path('api/autocomplete/', include('autocomplete.urls')),
    path('api/travel_advisor/', include('travel_advisor.urls')),
    path('api/content/', include('content_production.urls')),
    path('api/v1/customer-profiles/', include('customer_profiles.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
