"""
Customer Profile API Views
Based on Document 27: Customer Profile Service Specification
"""

import json
import logging
from decimal import Decimal
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.views import View
from django.utils.decorators import method_decorator
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .customer_profile_service import CustomerProfileService
from .models import CustomerProfile

logger = logging.getLogger(__name__)

# Initialize service
profile_service = CustomerProfileService()


@method_decorator(csrf_exempt, name='dispatch')
class CustomerCreditsView(View):
    """Get credit summary for customer."""
    
    def get(self, request, customer_id):
        try:
            credits = profile_service.get_customer_credits(customer_id)
            
            return JsonResponse({
                "success": True,
                "data": credits.to_dict()
            })
            
        except ValueError as e:
            return JsonResponse({
                "success": False,
                "error": str(e)
            }, status=404)
        except Exception as e:
            logger.exception(f"Error getting credits for {customer_id}")
            return JsonResponse({
                "success": False,
                "error": "Internal server error"
            }, status=500)


@method_decorator(csrf_exempt, name='dispatch')
class AwardCreditView(View):
    """Award credits to customer."""
    
    def post(self, request, customer_id):
        try:
            data = json.loads(request.body)
            
            result = profile_service.award_credit(
                customer_id=customer_id,
                amount=Decimal(str(data['amount'])),
                source=data['source'],
                referral_id=data.get('referral_id')
            )
            
            return JsonResponse({
                "success": True,
                "data": result
            })
            
        except ValueError as e:
            return JsonResponse({
                "success": False,
                "error": str(e)
            }, status=400)
        except Exception as e:
            logger.exception(f"Error awarding credit to {customer_id}")
            return JsonResponse({
                "success": False,
                "error": "Internal server error"
            }, status=500)


@method_decorator(csrf_exempt, name='dispatch')
class PricingCalculationView(View):
    """Calculate pricing with credits and BNPL."""
    
    def get(self, request):
        try:
            tier_id = request.GET.get('tier_id')
            customer_id = request.GET.get('customer_id')
            travelers = int(request.GET.get('travelers', 1))
            departure_id = request.GET.get('departure_id')
            
            if not tier_id or not customer_id:
                return JsonResponse({
                    "success": False,
                    "error": "tier_id and customer_id are required"
                }, status=400)
            
            pricing = profile_service.calculate_pricing(
                tier_id=tier_id,
                customer_id=customer_id,
                travelers=travelers,
                departure_id=departure_id
            )
            
            return JsonResponse({
                "success": True,
                "data": pricing.to_dict()
            })
            
        except ValueError as e:
            return JsonResponse({
                "success": False,
                "error": str(e)
            }, status=400)
        except Exception as e:
            logger.exception("Error calculating pricing")
            return JsonResponse({
                "success": False,
                "error": "Internal server error"
            }, status=500)


@api_view(['GET'])
def list_customers(request):
    """List customers with filtering options."""
    try:
        # Get query parameters
        persona = request.GET.get('persona')
        stage = request.GET.get('stage')
        has_credits = request.GET.get('has_credits')
        page = int(request.GET.get('page', 1))
        page_size = int(request.GET.get('page_size', 20))
        
        # Build queryset
        queryset = CustomerProfile.objects.all()
        
        if persona:
            queryset = queryset.filter(primary_persona=persona)
        if stage:
            queryset = queryset.filter(trip_intent_stage=stage)
        if has_credits == 'true':
            queryset = queryset.filter(total_credits__gt=0)
        
        # Pagination
        start = (page - 1) * page_size
        end = start + page_size
        customers = queryset[start:end]
        
        # Serialize data
        data = []
        for customer in customers:
            data.append({
                'customer_id': str(customer.customer_id),
                'first_name': customer.first_name,
                'last_name': customer.last_name,
                'email': customer.email,
                'primary_persona': customer.primary_persona,
                'trip_intent_stage': customer.trip_intent_stage,
                'total_credits': float(customer.total_credits or 0),
                'available_credits': float(customer.available_credits),
                'interaction_count': customer.interaction_count,
                'created_at': customer.created_at.isoformat()
            })
        
        return Response({
            'success': True,
            'customers': data,
            'pagination': {
                'page': page,
                'page_size': page_size,
                'total': queryset.count()
            }
        })
        
    except Exception as e:
        logger.exception("Error listing customers")
        return Response({
            'success': False,
            'error': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def get_customer(request, customer_id):
    """Get specific customer profile."""
    try:
        customer = CustomerProfile.objects.get(customer_id=customer_id)
        
        # Get credit summary
        credits = profile_service.get_customer_credits(customer_id)
        
        return Response({
            'success': True,
            'customer': {
                'customer_id': str(customer.customer_id),
                'email': customer.email,
                'phone': customer.phone,
                'first_name': customer.first_name,
                'last_name': customer.last_name,
                'preferred_name': customer.preferred_name,
                'country': customer.country,
                'state_province': customer.state_province,
                'city': customer.city,
                'primary_persona': customer.primary_persona,
                'secondary_personas': customer.secondary_personas,
                'revealed_situation': customer.revealed_situation,
                'identified_interests': customer.identified_interests,
                'identified_concerns': customer.identified_concerns,
                'brand_affinity': customer.brand_affinity,
                'brand_affinity_confidence': float(customer.brand_affinity_confidence) if customer.brand_affinity_confidence else None,
                'trip_intent_stage': customer.trip_intent_stage,
                'intended_destinations': customer.intended_destinations,
                'intended_travel_dates': customer.intended_travel_dates,
                'intended_party_size': customer.intended_party_size,
                'intended_budget_range': customer.intended_budget_range,
                'interaction_count': customer.interaction_count,
                'first_interaction_at': customer.first_interaction_at.isoformat() if customer.first_interaction_at else None,
                'last_interaction_at': customer.last_interaction_at.isoformat() if customer.last_interaction_at else None,
                'total_bookings': customer.total_bookings,
                'total_revenue': float(customer.total_revenue),
                'preferred_tier': customer.preferred_tier,
                'preferred_destinations': customer.preferred_destinations,
                'credit_summary': credits.to_dict(),
                'created_at': customer.created_at.isoformat(),
                'updated_at': customer.updated_at.isoformat()
            }
        })
        
    except CustomerProfile.DoesNotExist:
        return Response({
            'success': False,
            'error': 'Customer not found'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.exception(f"Error getting customer {customer_id}")
        return Response({
            'success': False,
            'error': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
def create_customer(request):
    """Create new customer profile."""
    try:
        data = request.data
        
        customer = CustomerProfile.objects.create(
            email=data.get('email'),
            phone=data.get('phone'),
            first_name=data.get('first_name', ''),
            last_name=data.get('last_name', ''),
            preferred_name=data.get('preferred_name', ''),
            country=data.get('country', ''),
            state_province=data.get('state_province', ''),
            city=data.get('city', ''),
            primary_persona=data.get('primary_persona'),
            revealed_situation=data.get('revealed_situation', {}),
            identified_interests=data.get('identified_interests', []),
            identified_concerns=data.get('identified_concerns', []),
            trip_intent_stage=data.get('trip_intent_stage'),
            intended_destinations=data.get('intended_destinations', []),
            intended_party_size=data.get('intended_party_size'),
            intended_budget_range=data.get('intended_budget_range'),
            source=data.get('source', 'manual')
        )
        
        return Response({
            'success': True,
            'customer_id': str(customer.customer_id),
            'message': 'Customer created successfully'
        }, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        logger.exception("Error creating customer")
        return Response({
            'success': False,
            'error': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['PUT'])
def update_customer(request, customer_id):
    """Update customer profile."""
    try:
        customer = CustomerProfile.objects.get(customer_id=customer_id)
        data = request.data
        
        # Update fields if provided
        for field in ['first_name', 'last_name', 'preferred_name', 'country', 
                     'state_province', 'city', 'primary_persona', 'revealed_situation',
                     'identified_interests', 'identified_concerns', 'trip_intent_stage',
                     'intended_destinations', 'intended_party_size', 'intended_budget_range']:
            if field in data:
                setattr(customer, field, data[field])
        
        customer.save()
        
        return Response({
            'success': True,
            'message': 'Customer updated successfully'
        })
        
    except CustomerProfile.DoesNotExist:
        return Response({
            'success': False,
            'error': 'Customer not found'
        }, status=status.HTTP_404_NOT_FOUND)
    except Exception as e:
        logger.exception(f"Error updating customer {customer_id}")
        return Response({
            'success': False,
            'error': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# =========================================================================
# HOLD MANAGEMENT ENDPOINTS
# =========================================================================

@method_decorator(csrf_exempt, name='dispatch')
class CreateHoldView(View):
    """Create 7-day free hold."""
    
    def post(self, request):
        try:
            data = json.loads(request.body)
            
            hold = profile_service.create_hold(
                customer_id=data['customer_id'],
                departure_id=data['departure_id'],
                traveler_count=data.get('traveler_count', 1)
            )
            
            return JsonResponse({
                "success": True,
                "data": hold.to_dict()
            })
            
        except ValueError as e:
            error_code = 404 if "not found" in str(e).lower() else 400
            return JsonResponse({
                "success": False,
                "error": str(e)
            }, status=error_code)
        except Exception as e:
            logger.exception("Error creating hold")
            return JsonResponse({
                "success": False,
                "error": "Internal server error"
            }, status=500)


@api_view(['GET'])
def get_customer_holds(request, customer_id):
    """Get active holds for customer."""
    try:
        holds = profile_service.get_active_holds(customer_id)
        
        return Response({
            'success': True,
            'holds': [h.to_dict() for h in holds],
            'count': len(holds)
        })
        
    except Exception as e:
        logger.exception(f"Error getting holds for {customer_id}")
        return Response({
            'success': False,
            'error': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


# =========================================================================
# REFERRAL MANAGEMENT ENDPOINTS
# =========================================================================

@method_decorator(csrf_exempt, name='dispatch')
class ValidateReferralCodeView(View):
    """Validate referral code."""
    
    def post(self, request):
        try:
            data = json.loads(request.body)
            
            result = profile_service.validate_referral_code(
                referral_code=data['referral_code'],
                referee_email=data['referee_email']
            )
            
            return JsonResponse({
                "success": True,
                "data": result
            })
            
        except Exception as e:
            logger.exception("Error validating referral code")
            return JsonResponse({
                "success": False,
                "error": "Internal server error"
            }, status=500)


# =========================================================================
# UNIFIED PROFILE ENDPOINT
# =========================================================================

@api_view(['GET'])
def get_unified_profile(request):
    """Get unified customer profile from all data sources."""
    try:
        customer_id = request.GET.get('customer_id')
        email = request.GET.get('email')
        phone = request.GET.get('phone')
        skip_cache = request.GET.get('skip_cache', 'false').lower() == 'true'
        
        if not any([customer_id, email, phone]):
            return Response({
                'success': False,
                'error': 'Must provide customer_id, email, or phone'
            }, status=status.HTTP_400_BAD_REQUEST)
        
        profile = profile_service.get_unified_profile(
            customer_id=customer_id,
            email=email,
            phone=phone,
            skip_cache=skip_cache
        )
        
        return Response({
            'success': True,
            'profile': profile.to_dict()
        })
        
    except Exception as e:
        logger.exception("Error getting unified profile")
        return Response({
            'success': False,
            'error': 'Internal server error'
        }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
