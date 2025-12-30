"""
Swagger/OpenAPI Documentation Setup for Heritage Africa API
"""

from drf_yasg import openapi
from drf_yasg.views import get_schema_view
from rest_framework import permissions

schema_view = get_schema_view(
    openapi.Info(
        title="Heritage Africa Content Intelligence API",
        default_version='v1',
        description="""
        # Heritage Africa Content Intelligence System API

        This API provides endpoints for the Heritage Africa Content Intelligence System,
        implementing the all-Opus architecture for analyzing customer inquiries about
        African heritage tourism and wildlife travel.

        ## Key Features
        - **Customer Profile Management**: Unified profiles from multiple data sources
        - **Credit & Referral System**: Gift of Africa program management
        - **Hold System**: 7-day free holds on departures
        - **Pricing Calculations**: With tier-based credit caps and BNPL options
        - **AI Analysis**: Customer inquiry interpretation and response generation
        - **Content Production**: Automated content creation workflows

        ## Authentication
        Most endpoints require authentication. Include your API key in the Authorization header:
        ```
        Authorization: Bearer your-api-key-here
        ```

        ## Feature Flags
        Some features are controlled by feature flags:
        - `enable_bnpl`: BNPL payment options (currently disabled for WeTravel compatibility)
        - `enable_gift_of_africa`: Referral program features
        - `enable_holds`: 7-day hold system

        ## Data Sources
        The system integrates data from:
        - **PostgreSQL**: Customer profiles, interactions, credits
        - **DynamoDB**: Booking history from WeTravel
        - **Redis**: Session data and caching
        """,
        terms_of_service="https://heritageafrica.com/terms/",
        contact=openapi.Contact(email="api@heritageafrica.com"),
        license=openapi.License(name="Proprietary License"),
    ),
    public=True,
    permission_classes=[permissions.AllowAny],
)
