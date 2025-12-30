from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import PAAViewSet, SeedViewSet, FacebookCommentViewSet

router = DefaultRouter()
router.register(r'paas', PAAViewSet)
router.register(r'seeds', SeedViewSet)
router.register(r'facebook-comments', FacebookCommentViewSet)

urlpatterns = [
    path('api/v1/paa/', include(router.urls)),
]
