from django.core.management.base import BaseCommand
from agents.models import CustomerInquiry
from datetime import datetime
import json

class Command(BaseCommand):
    help = 'Create sample customer inquiries for testing'

    def handle(self, *args, **options):
        sample_questions = [
            {
                'question_text': 'Is Ghana safe for a Black American woman traveling alone?',
                'channel': 'whatsapp',
                'customer_id': 'customer_001',
                'primary_interpretation': 'diaspora_anxiety',
                'primary_confidence': 0.75,
                'brand_fit': 'motherland_discovery',
                'interpretations': [
                    {'category': 'diaspora_anxiety', 'probability': 0.75, 'reasoning': 'Seeking reassurance about belonging and acceptance'},
                    {'category': 'safety_concern', 'probability': 0.20, 'reasoning': 'Genuine safety questions about travel'},
                    {'category': 'solo_female_travel', 'probability': 0.05, 'reasoning': 'Gender-specific travel concerns'}
                ]
            },
            {
                'question_text': 'How much does a Tanzania safari cost for a family of four?',
                'channel': 'email',
                'customer_id': 'customer_002',
                'primary_interpretation': 'budget_inquiry',
                'primary_confidence': 0.85,
                'brand_fit': 'majestic_africa',
                'interpretations': [
                    {'category': 'budget_inquiry', 'probability': 0.85, 'reasoning': 'Direct question about safari pricing'},
                    {'category': 'family_travel', 'probability': 0.10, 'reasoning': 'Family-specific considerations'},
                    {'category': 'value_seeking', 'probability': 0.05, 'reasoning': 'Understanding value proposition'}
                ]
            },
            {
                'question_text': 'What documents do I need to visit Kenya from the US?',
                'channel': 'chat',
                'customer_id': 'customer_003',
                'primary_interpretation': 'logistics_inquiry',
                'primary_confidence': 0.90,
                'brand_fit': 'either',
                'interpretations': [
                    {'category': 'logistics_inquiry', 'probability': 0.90, 'reasoning': 'Clear documentation requirements question'},
                    {'category': 'travel_preparation', 'probability': 0.08, 'reasoning': 'General travel preparation'},
                    {'category': 'visa_concern', 'probability': 0.02, 'reasoning': 'Specific visa-related worry'}
                ]
            },
            {
                'question_text': 'I want to connect with my African roots but don\'t know where to start',
                'channel': 'api',
                'customer_id': 'customer_004',
                'primary_interpretation': 'heritage_discovery',
                'primary_confidence': 0.80,
                'brand_fit': 'motherland_discovery',
                'interpretations': [
                    {'category': 'heritage_discovery', 'probability': 0.80, 'reasoning': 'Clear heritage connection desire'},
                    {'category': 'cultural_exploration', 'probability': 0.15, 'reasoning': 'Interest in cultural experiences'},
                    {'category': 'identity_journey', 'probability': 0.05, 'reasoning': 'Personal identity exploration'}
                ]
            },
            {
                'question_text': 'Are there luxury safari lodges in Botswana with good wildlife viewing?',
                'channel': 'phone',
                'customer_id': 'customer_005',
                'primary_interpretation': 'luxury_safari_inquiry',
                'primary_confidence': 0.88,
                'brand_fit': 'majestic_africa',
                'interpretations': [
                    {'category': 'luxury_safari_inquiry', 'probability': 0.88, 'reasoning': 'Specific luxury safari request'},
                    {'category': 'accommodation_preference', 'probability': 0.10, 'reasoning': 'Focus on lodging quality'},
                    {'category': 'wildlife_priority', 'probability': 0.02, 'reasoning': 'Wildlife viewing emphasis'}
                ]
            }
        ]

        created_count = 0
        for question_data in sample_questions:
            # Check if question already exists
            if not CustomerInquiry.objects.filter(question_text=question_data['question_text']).exists():
                inquiry = CustomerInquiry.objects.create(
                    question_text=question_data['question_text'],
                    channel=question_data['channel'],
                    customer_id=question_data['customer_id'],
                    analysis_result={
                        'status': 'success',
                        'interpretations': question_data['interpretations'],
                        'primary_confidence': question_data['primary_confidence'],
                        'brand_fit': question_data['brand_fit']
                    },
                    primary_interpretation=question_data['primary_interpretation'],
                    primary_confidence=question_data['primary_confidence'],
                    brand_fit=question_data['brand_fit'],
                    model_used='claude-opus-4.5-20250514',
                    effort_level='medium',
                    tokens_used=1500,
                    processing_time_ms=2000
                )
                created_count += 1
                self.stdout.write(f"Created inquiry: {inquiry.id}")

        self.stdout.write(
            self.style.SUCCESS(f'Successfully created {created_count} sample inquiries')
        )
