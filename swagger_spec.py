"""
Heritage Africa API Documentation
Complete OpenAPI/Swagger specification for all endpoints
"""

openapi_spec = {
    "openapi": "3.0.0",
    "info": {
        "title": "Heritage Africa Content Intelligence API",
        "version": "1.0.0",
        "description": "API for Heritage Africa Content Intelligence System with all-Opus architecture",
        "contact": {
            "email": "api@heritageafrica.com"
        }
    },
    "servers": [
        {
            "url": "http://localhost:8000",
            "description": "Development server"
        },
        {
            "url": "https://api.heritageafrica.com",
            "description": "Production server"
        }
    ],
    "paths": {
        # Customer Analysis Endpoints
        "/api/v1/analyze/": {
            "post": {
                "tags": ["Customer Analysis"],
                "summary": "Analyze customer question",
                "description": "Analyze customer inquiry using EvaluationAgent and generate weighted interpretations",
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "required": ["question"],
                                "properties": {
                                    "question": {
                                        "type": "string",
                                        "description": "Customer's question or inquiry",
                                        "example": "What if I don't feel African enough to go to Ghana?"
                                    },
                                    "context": {
                                        "type": "object",
                                        "properties": {
                                            "customer_id": {"type": "string"},
                                            "conversation_id": {"type": "string"}
                                        }
                                    }
                                }
                            }
                        }
                    }
                },
                "responses": {
                    "200": {
                        "description": "Analysis completed successfully",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "status": {"type": "string", "example": "success"},
                                        "interpretations": {
                                            "type": "array",
                                            "items": {
                                                "type": "object",
                                                "properties": {
                                                    "category": {"type": "string"},
                                                    "probability": {"type": "number"},
                                                    "reasoning": {"type": "string"},
                                                    "signals": {"type": "array", "items": {"type": "string"}}
                                                }
                                            }
                                        },
                                        "primary_confidence": {"type": "number"},
                                        "brand_fit": {"type": "string"},
                                        "inquiry_id": {"type": "integer"}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        },
        
        # Travel Advisor Endpoints
        "/api/v1/travel-advisor/respond/": {
            "post": {
                "tags": ["Travel Advisor"],
                "summary": "Generate travel advisor response",
                "description": "Generate personalized response using TravelAdvisorAgent with customer context",
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "required": ["customer_message"],
                                "properties": {
                                    "customer_message": {"type": "string"},
                                    "customer_id": {"type": "string"},
                                    "evaluation_result": {"type": "object"},
                                    "conversation_history": {"type": "array"}
                                }
                            }
                        }
                    }
                },
                "responses": {
                    "200": {
                        "description": "Response generated successfully",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "success": {"type": "boolean"},
                                        "response": {"type": "string"},
                                        "response_type": {"type": "string"},
                                        "confidence": {"type": "number"}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        },

        # Customer Profile Endpoints
        "/api/v1/customer-profiles/customers/": {
            "get": {
                "tags": ["Customer Profiles"],
                "summary": "List customers",
                "description": "Get paginated list of customers with filtering options",
                "parameters": [
                    {
                        "name": "persona",
                        "in": "query",
                        "schema": {"type": "string"},
                        "description": "Filter by primary persona"
                    },
                    {
                        "name": "stage", 
                        "in": "query",
                        "schema": {"type": "string"},
                        "description": "Filter by trip intent stage"
                    },
                    {
                        "name": "has_credits",
                        "in": "query", 
                        "schema": {"type": "boolean"},
                        "description": "Filter customers with credits"
                    },
                    {
                        "name": "page",
                        "in": "query",
                        "schema": {"type": "integer", "default": 1}
                    },
                    {
                        "name": "page_size",
                        "in": "query", 
                        "schema": {"type": "integer", "default": 20}
                    }
                ],
                "responses": {
                    "200": {
                        "description": "Customers retrieved successfully",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "success": {"type": "boolean"},
                                        "customers": {
                                            "type": "array",
                                            "items": {"$ref": "#/components/schemas/CustomerSummary"}
                                        },
                                        "pagination": {"$ref": "#/components/schemas/Pagination"}
                                    }
                                }
                            }
                        }
                    }
                }
            },
            "post": {
                "tags": ["Customer Profiles"],
                "summary": "Create customer",
                "description": "Create new customer profile",
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {"$ref": "#/components/schemas/CustomerCreate"}
                        }
                    }
                },
                "responses": {
                    "201": {
                        "description": "Customer created successfully",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "success": {"type": "boolean"},
                                        "customer_id": {"type": "string"},
                                        "message": {"type": "string"}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        },

        "/api/v1/customer-profiles/customers/{customer_id}/": {
            "get": {
                "tags": ["Customer Profiles"],
                "summary": "Get customer",
                "description": "Get detailed customer profile",
                "parameters": [
                    {
                        "name": "customer_id",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "string", "format": "uuid"}
                    }
                ],
                "responses": {
                    "200": {
                        "description": "Customer retrieved successfully",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "success": {"type": "boolean"},
                                        "customer": {"$ref": "#/components/schemas/CustomerProfile"}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        },

        "/api/v1/customer-profiles/customers/{customer_id}/credits/": {
            "get": {
                "tags": ["Credits & Referrals"],
                "summary": "Get customer credits",
                "description": "Get credit summary including referral information",
                "parameters": [
                    {
                        "name": "customer_id",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "string", "format": "uuid"}
                    }
                ],
                "responses": {
                    "200": {
                        "description": "Credits retrieved successfully",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "success": {"type": "boolean"},
                                        "data": {"$ref": "#/components/schemas/CreditSummary"}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        },

        "/api/v1/customer-profiles/customers/{customer_id}/award-credit/": {
            "post": {
                "tags": ["Credits & Referrals"],
                "summary": "Award credits",
                "description": "Award credits to customer for referrals or promotions",
                "parameters": [
                    {
                        "name": "customer_id",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "string", "format": "uuid"}
                    }
                ],
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "required": ["amount", "source"],
                                "properties": {
                                    "amount": {"type": "number", "example": 350.00},
                                    "source": {"type": "string", "enum": ["referral", "promotion", "adjustment"]},
                                    "referral_id": {"type": "string"}
                                }
                            }
                        }
                    }
                },
                "responses": {
                    "200": {
                        "description": "Credits awarded successfully"
                    }
                }
            }
        },

        "/api/v1/customer-profiles/pricing/calculate/": {
            "get": {
                "tags": ["Pricing"],
                "summary": "Calculate pricing",
                "description": "Calculate pricing with credits applied and BNPL options",
                "parameters": [
                    {
                        "name": "tier_id",
                        "in": "query",
                        "required": True,
                        "schema": {"type": "string", "format": "uuid"}
                    },
                    {
                        "name": "customer_id", 
                        "in": "query",
                        "required": True,
                        "schema": {"type": "string", "format": "uuid"}
                    },
                    {
                        "name": "travelers",
                        "in": "query",
                        "schema": {"type": "integer", "default": 1}
                    },
                    {
                        "name": "departure_id",
                        "in": "query",
                        "schema": {"type": "string", "format": "uuid"}
                    }
                ],
                "responses": {
                    "200": {
                        "description": "Pricing calculated successfully",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "success": {"type": "boolean"},
                                        "data": {"$ref": "#/components/schemas/PricingCalculation"}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        },

        "/api/v1/customer-profiles/holds/create/": {
            "post": {
                "tags": ["Hold Management"],
                "summary": "Create hold",
                "description": "Create 7-day free hold on departure",
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "required": ["customer_id", "departure_id"],
                                "properties": {
                                    "customer_id": {"type": "string", "format": "uuid"},
                                    "departure_id": {"type": "string", "format": "uuid"},
                                    "traveler_count": {"type": "integer", "default": 1}
                                }
                            }
                        }
                    }
                },
                "responses": {
                    "200": {
                        "description": "Hold created successfully",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "success": {"type": "boolean"},
                                        "data": {"$ref": "#/components/schemas/HoldSummary"}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        },

        "/api/v1/customer-profiles/customers/{customer_id}/holds/": {
            "get": {
                "tags": ["Hold Management"],
                "summary": "Get customer holds",
                "description": "Get active holds for customer",
                "parameters": [
                    {
                        "name": "customer_id",
                        "in": "path",
                        "required": True,
                        "schema": {"type": "string", "format": "uuid"}
                    }
                ],
                "responses": {
                    "200": {
                        "description": "Holds retrieved successfully"
                    }
                }
            }
        },

        "/api/v1/customer-profiles/referrals/validate-code/": {
            "post": {
                "tags": ["Credits & Referrals"],
                "summary": "Validate referral code",
                "description": "Validate referral code before applying to new customer",
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "required": ["referral_code", "referee_email"],
                                "properties": {
                                    "referral_code": {"type": "string", "example": "GIFT12345"},
                                    "referee_email": {"type": "string", "format": "email"}
                                }
                            }
                        }
                    }
                },
                "responses": {
                    "200": {
                        "description": "Validation completed",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "success": {"type": "boolean"},
                                        "data": {
                                            "type": "object",
                                            "properties": {
                                                "valid": {"type": "boolean"},
                                                "error_message": {"type": "string"},
                                                "referrer_customer_id": {"type": "string"},
                                                "referrer_first_name": {"type": "string"},
                                                "credit_amount": {"type": "number"}
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        },

        "/api/v1/customer-profiles/profile/unified/": {
            "get": {
                "tags": ["Customer Profiles"],
                "summary": "Get unified profile",
                "description": "Get complete customer profile from all data sources (PostgreSQL + DynamoDB + Redis)",
                "parameters": [
                    {
                        "name": "customer_id",
                        "in": "query",
                        "schema": {"type": "string", "format": "uuid"}
                    },
                    {
                        "name": "email",
                        "in": "query", 
                        "schema": {"type": "string", "format": "email"}
                    },
                    {
                        "name": "phone",
                        "in": "query",
                        "schema": {"type": "string"}
                    },
                    {
                        "name": "skip_cache",
                        "in": "query",
                        "schema": {"type": "boolean", "default": False}
                    }
                ],
                "responses": {
                    "200": {
                        "description": "Unified profile retrieved successfully",
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "success": {"type": "boolean"},
                                        "profile": {"$ref": "#/components/schemas/UnifiedCustomerProfile"}
                                    }
                                }
                            }
                        }
                    }
                }
            }
        },

        # Content Production Endpoints
        "/api/v1/content/generate/": {
            "post": {
                "tags": ["Content Production"],
                "summary": "Generate content",
                "description": "Generate marketing content using WriterAgent",
                "requestBody": {
                    "required": True,
                    "content": {
                        "application/json": {
                            "schema": {
                                "type": "object",
                                "required": ["content_type", "brief"],
                                "properties": {
                                    "content_type": {
                                        "type": "string",
                                        "enum": ["blog_post", "email", "social_media", "landing_page"]
                                    },
                                    "brief": {"type": "string"},
                                    "target_audience": {"type": "string"},
                                    "brand_voice": {"type": "string"}
                                }
                            }
                        }
                    }
                },
                "responses": {
                    "200": {
                        "description": "Content generated successfully"
                    }
                }
            }
        }
    },

    "components": {
        "schemas": {
            "CustomerSummary": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "format": "uuid"},
                    "first_name": {"type": "string"},
                    "last_name": {"type": "string"},
                    "email": {"type": "string", "format": "email"},
                    "primary_persona": {"type": "string"},
                    "trip_intent_stage": {"type": "string"},
                    "total_credits": {"type": "number"},
                    "available_credits": {"type": "number"},
                    "interaction_count": {"type": "integer"},
                    "created_at": {"type": "string", "format": "date-time"}
                }
            },

            "CustomerProfile": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string", "format": "uuid"},
                    "email": {"type": "string", "format": "email"},
                    "phone": {"type": "string"},
                    "first_name": {"type": "string"},
                    "last_name": {"type": "string"},
                    "preferred_name": {"type": "string"},
                    "country": {"type": "string"},
                    "state_province": {"type": "string"},
                    "city": {"type": "string"},
                    "primary_persona": {"type": "string"},
                    "secondary_personas": {"type": "array", "items": {"type": "string"}},
                    "revealed_situation": {"type": "object"},
                    "identified_interests": {"type": "array", "items": {"type": "string"}},
                    "identified_concerns": {"type": "array", "items": {"type": "string"}},
                    "brand_affinity": {"type": "string"},
                    "brand_affinity_confidence": {"type": "number"},
                    "trip_intent_stage": {"type": "string"},
                    "intended_destinations": {"type": "array", "items": {"type": "string"}},
                    "intended_travel_dates": {"type": "object"},
                    "intended_party_size": {"type": "integer"},
                    "intended_budget_range": {"type": "string"},
                    "interaction_count": {"type": "integer"},
                    "total_bookings": {"type": "integer"},
                    "total_revenue": {"type": "number"},
                    "preferred_tier": {"type": "string"},
                    "preferred_destinations": {"type": "array", "items": {"type": "string"}},
                    "credit_summary": {"$ref": "#/components/schemas/CreditSummary"},
                    "created_at": {"type": "string", "format": "date-time"},
                    "updated_at": {"type": "string", "format": "date-time"}
                }
            },

            "CustomerCreate": {
                "type": "object",
                "required": ["email"],
                "properties": {
                    "email": {"type": "string", "format": "email"},
                    "phone": {"type": "string"},
                    "first_name": {"type": "string"},
                    "last_name": {"type": "string"},
                    "preferred_name": {"type": "string"},
                    "country": {"type": "string"},
                    "state_province": {"type": "string"},
                    "city": {"type": "string"},
                    "primary_persona": {"type": "string"},
                    "revealed_situation": {"type": "object"},
                    "identified_interests": {"type": "array", "items": {"type": "string"}},
                    "identified_concerns": {"type": "array", "items": {"type": "string"}},
                    "trip_intent_stage": {"type": "string"},
                    "intended_destinations": {"type": "array", "items": {"type": "string"}},
                    "intended_party_size": {"type": "integer"},
                    "intended_budget_range": {"type": "string"},
                    "source": {"type": "string", "default": "manual"}
                }
            },

            "CreditSummary": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string"},
                    "total_credits": {"type": "number"},
                    "pending_credits": {"type": "number"},
                    "credits_used": {"type": "number"},
                    "available_credits": {"type": "number"},
                    "referral_code": {"type": "string"},
                    "referral_url": {"type": "string"},
                    "referral_count": {"type": "integer"},
                    "pending_referrals": {"type": "integer"}
                }
            },

            "PricingCalculation": {
                "type": "object",
                "properties": {
                    "tier_id": {"type": "string"},
                    "tier_name": {"type": "string"},
                    "series": {"type": "string"},
                    "base_price_per_person": {"type": "number"},
                    "total_base_price": {"type": "number"},
                    "travelers": {"type": "integer"},
                    "available_credits": {"type": "number"},
                    "credit_cap_percentage": {"type": "number"},
                    "max_applicable_credits": {"type": "number"},
                    "credits_to_apply": {"type": "number"},
                    "credits_remaining_after": {"type": "number"},
                    "subtotal_after_credits": {"type": "number"},
                    "deposit_required": {"type": "number"},
                    "balance_due": {"type": "number"},
                    "bnpl_eligible": {"type": "boolean"},
                    "bnpl_options": {"type": "object"},
                    "per_day_framing": {"type": "object"},
                    "credit_message": {"type": "string"},
                    "tier_message": {"type": "string"}
                }
            },

            "HoldSummary": {
                "type": "object",
                "properties": {
                    "hold_id": {"type": "string"},
                    "customer_id": {"type": "string"},
                    "departure_id": {"type": "string"},
                    "traveler_count": {"type": "integer"},
                    "hold_type": {"type": "string"},
                    "hold_status": {"type": "string"},
                    "created_at": {"type": "string", "format": "date-time"},
                    "expires_at": {"type": "string", "format": "date-time"},
                    "hours_until_expiry": {"type": "integer"},
                    "is_challenged": {"type": "boolean"},
                    "challenger_customer_id": {"type": "string"},
                    "challenge_expires_at": {"type": "string", "format": "date-time"},
                    "hours_to_respond": {"type": "integer"},
                    "destination": {"type": "string"},
                    "departure_date": {"type": "string"},
                    "tier_name": {"type": "string"},
                    "tier_id": {"type": "string"},
                    "base_price": {"type": "number"}
                }
            },

            "UnifiedCustomerProfile": {
                "type": "object",
                "properties": {
                    "customer_id": {"type": "string"},
                    "email": {"type": "string"},
                    "phone": {"type": "string"},
                    "first_name": {"type": "string"},
                    "last_name": {"type": "string"},
                    "preferred_name": {"type": "string"},
                    "country": {"type": "string"},
                    "state_province": {"type": "string"},
                    "city": {"type": "string"},
                    "timezone": {"type": "string"},
                    "is_new_customer": {"type": "boolean"},
                    "is_warm_lead": {"type": "boolean"},
                    "is_past_traveler": {"type": "boolean"},
                    "is_repeat_traveler": {"type": "boolean"},
                    "has_upcoming_trip": {"type": "boolean"},
                    "interaction_count": {"type": "integer"},
                    "first_interaction_at": {"type": "string", "format": "date-time"},
                    "last_interaction_at": {"type": "string", "format": "date-time"},
                    "channel_preference": {"type": "string"},
                    "primary_persona": {"type": "string"},
                    "secondary_personas": {"type": "array", "items": {"type": "string"}},
                    "revealed_situation": {"type": "object"},
                    "identified_interests": {"type": "array", "items": {"type": "string"}},
                    "identified_concerns": {"type": "array", "items": {"type": "string"}},
                    "brand_affinity": {"type": "string"},
                    "brand_affinity_confidence": {"type": "number"},
                    "trip_intent_stage": {"type": "string"},
                    "intended_destinations": {"type": "array", "items": {"type": "string"}},
                    "intended_travel_dates": {"type": "object"},
                    "intended_party_size": {"type": "integer"},
                    "intended_budget_range": {"type": "string"},
                    "booking_history": {"type": "array", "items": {"type": "object"}},
                    "total_bookings": {"type": "integer"},
                    "total_revenue": {"type": "number"},
                    "most_recent_trip": {"type": "object"},
                    "upcoming_trips": {"type": "array", "items": {"type": "object"}},
                    "preferred_tier": {"type": "string"},
                    "preferred_destinations": {"type": "array", "items": {"type": "string"}},
                    "credit_summary": {"$ref": "#/components/schemas/CreditSummary"},
                    "active_holds": {"type": "array", "items": {"$ref": "#/components/schemas/HoldSummary"}},
                    "waitlist_positions": {"type": "array", "items": {"type": "object"}},
                    "data_sources_used": {"type": "array", "items": {"type": "string"}},
                    "profile_freshness": {"type": "string"}
                }
            },

            "Pagination": {
                "type": "object",
                "properties": {
                    "page": {"type": "integer"},
                    "page_size": {"type": "integer"},
                    "total": {"type": "integer"}
                }
            }
        }
    }
}
