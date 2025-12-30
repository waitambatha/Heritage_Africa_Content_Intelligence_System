"""
DynamoDB Service for External Booking Data
Connects to DynamoDB table in separate AWS project
"""
import boto3
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from django.conf import settings

logger = logging.getLogger(__name__)

class DynamoDBBookingService:
    """Service to retrieve booking data from external DynamoDB table"""
    
    def __init__(self):
        # Initialize DynamoDB client
        # Uses AWS credentials from environment or IAM role
        self.dynamodb = boto3.resource('dynamodb', region_name='us-east-1')  # Adjust region
        self.table_name = 'heritage_africa_bookings'  # Adjust table name
        self.table = None
        
        try:
            self.table = self.dynamodb.Table(self.table_name)
            logger.info(f"Connected to DynamoDB table: {self.table_name}")
        except Exception as e:
            logger.error(f"Failed to connect to DynamoDB: {e}")
    
    def get_customer_bookings(self, customer_email: str) -> Dict[str, List[Dict]]:
        """
        Get booking history for customer by email
        Returns dict with 'past_bookings' and 'upcoming_bookings'
        """
        if not self.table:
            return {'past_bookings': [], 'upcoming_bookings': []}
        
        try:
            # Query bookings by customer email
            response = self.table.query(
                IndexName='email-index',  # Adjust if different
                KeyConditionExpression=boto3.dynamodb.conditions.Key('email').eq(customer_email)
            )
            
            bookings = response.get('Items', [])
            now = datetime.now().date()
            
            past_bookings = []
            upcoming_bookings = []
            
            for booking in bookings:
                # Parse booking data
                booking_data = {
                    'booking_id': booking.get('booking_id'),
                    'destination': booking.get('destination'),
                    'trip_name': booking.get('trip_name'),
                    'departure_date': booking.get('departure_date'),
                    'return_date': booking.get('return_date'),
                    'party_size': int(booking.get('party_size', 1)),
                    'total_amount': float(booking.get('total_amount', 0)),
                    'currency': booking.get('currency', 'USD'),
                    'booking_status': booking.get('status'),
                    'accommodation_tier': booking.get('accommodation_tier'),
                    'special_requests': booking.get('special_requests', ''),
                    'satisfaction_rating': booking.get('satisfaction_rating'),
                    'booked_at': booking.get('created_at')
                }
                
                # Categorize by date
                try:
                    departure_date = datetime.strptime(booking.get('departure_date', ''), '%Y-%m-%d').date()
                    if departure_date < now:
                        past_bookings.append(booking_data)
                    else:
                        upcoming_bookings.append(booking_data)
                except (ValueError, TypeError):
                    # If date parsing fails, assume past booking
                    past_bookings.append(booking_data)
            
            # Sort bookings
            past_bookings.sort(key=lambda x: x.get('departure_date', ''), reverse=True)
            upcoming_bookings.sort(key=lambda x: x.get('departure_date', ''))
            
            logger.info(f"Retrieved {len(past_bookings)} past and {len(upcoming_bookings)} upcoming bookings for {customer_email}")
            
            return {
                'past_bookings': past_bookings[:5],  # Last 5 trips
                'upcoming_bookings': upcoming_bookings
            }
            
        except Exception as e:
            logger.error(f"Error retrieving bookings for {customer_email}: {e}")
            return {'past_bookings': [], 'upcoming_bookings': []}
    
    def get_customer_lifetime_value(self, customer_email: str) -> float:
        """Calculate customer lifetime value from booking history"""
        try:
            bookings = self.get_customer_bookings(customer_email)
            total_value = 0.0
            
            for booking in bookings['past_bookings'] + bookings['upcoming_bookings']:
                if booking.get('booking_status') in ['confirmed', 'completed']:
                    total_value += booking.get('total_amount', 0)
            
            return total_value
            
        except Exception as e:
            logger.error(f"Error calculating LTV for {customer_email}: {e}")
            return 0.0
    
    def is_service_available(self) -> bool:
        """Check if DynamoDB service is available"""
        return self.table is not None

# Global service instance
dynamodb_booking_service = DynamoDBBookingService()
