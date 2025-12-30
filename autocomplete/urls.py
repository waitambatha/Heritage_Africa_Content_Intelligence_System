from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import AutocompleteSuggestionViewSet, IntentClusterViewSet

router = DefaultRouter()
router.register(r'suggestions', AutocompleteSuggestionViewSet)
router.register(r'clusters', IntentClusterViewSet)

urlpatterns = [
    path('api/v1/autocomplete/', include(router.urls)),
]
