from django.urls import path
from . import views, new_views

app_name = 'customer_profiles'

urlpatterns = [
    # Legacy endpoints (keep for backward compatibility)
    path('profile/', views.get_customer_profile, name='get_profile'),
    path('profile/create/', views.create_customer_profile, name='create_profile'),
    path('interactions/', views.record_interaction, name='record_interaction'),
    path('insights/', views.extract_insights, name='extract_insights'),
    path('stats/', views.get_customer_stats, name='stats'),
    
    # New Gift of Africa endpoints
    path('customers/', new_views.list_customers, name='list_customers'),
    path('customers/create/', new_views.create_customer, name='create_customer'),
    path('customers/<uuid:customer_id>/', new_views.get_customer, name='get_customer'),
    path('customers/<uuid:customer_id>/update/', new_views.update_customer, name='update_customer'),
    
    # Credit management
    path('customers/<uuid:customer_id>/credits/', new_views.CustomerCreditsView.as_view(), name='customer_credits'),
    path('customers/<uuid:customer_id>/award-credit/', new_views.AwardCreditView.as_view(), name='award_credit'),
    
    # Pricing
    path('pricing/calculate/', new_views.PricingCalculationView.as_view(), name='calculate_pricing'),
    
    # Hold management
    path('holds/create/', new_views.CreateHoldView.as_view(), name='create_hold'),
    path('customers/<uuid:customer_id>/holds/', new_views.get_customer_holds, name='customer_holds'),
    
    # Referral management
    path('referrals/validate-code/', new_views.ValidateReferralCodeView.as_view(), name='validate_referral_code'),
    
    # Unified profile
    path('profile/unified/', new_views.get_unified_profile, name='unified_profile'),
]
