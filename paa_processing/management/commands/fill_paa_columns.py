from django.core.management.base import BaseCommand
from paa_processing.models import PAA
from django.utils import timezone

class Command(BaseCommand):
    help = 'Fill all PAA columns using existing question_text analysis'

    def handle(self, *args, **options):
        paa_questions = PAA.objects.all()
        self.stdout.write(f"Processing {paa_questions.count()} PAA questions...")
        
        updated_count = 0
        
        for paa in paa_questions:
            if paa.question_text:
                # Analyze the question
                analysis = self.analyze_paa_question(paa.question_text)
                
                # Update fields
                for field, value in analysis.items():
                    setattr(paa, field, value)
                
                paa.save()
                updated_count += 1
                
                if updated_count % 10 == 0:
                    self.stdout.write(f"Updated {updated_count} records...")
        
        self.stdout.write(
            self.style.SUCCESS(f'✅ Updated {updated_count} PAA records')
        )
        
        # Show analysis results
        self.show_paa_analysis()

    def analyze_paa_question(self, question_text):
        """Analyze PAA question and return field values"""
        text = question_text.lower()
        
        # Geographic dimensions
        countries = {
            'ghana': 'Ghana', 'kenya': 'Kenya', 'tanzania': 'Tanzania', 'south africa': 'South Africa',
            'botswana': 'Botswana', 'rwanda': 'Rwanda', 'uganda': 'Uganda', 'ethiopia': 'Ethiopia',
            'senegal': 'Senegal', 'nigeria': 'Nigeria', 'morocco': 'Morocco', 'egypt': 'Egypt'
        }
        
        destination_country = ''
        destination_region = ''
        for country_key, country_name in countries.items():
            if country_key in text:
                destination_country = country_name
                if country_key in ['ghana', 'senegal', 'nigeria']:
                    destination_region = 'West Africa'
                elif country_key in ['kenya', 'tanzania', 'uganda', 'rwanda', 'ethiopia']:
                    destination_region = 'East Africa'
                elif country_key in ['south africa', 'botswana']:
                    destination_region = 'Southern Africa'
                elif country_key in ['morocco', 'egypt']:
                    destination_region = 'North Africa'
                break
        
        # Traveler dimensions
        traveler_type = ''
        if any(word in text for word in ['family', 'kids', 'children']):
            traveler_type = 'Family with children'
        elif any(word in text for word in ['african american', 'diaspora', 'black']):
            traveler_type = 'African diaspora'
        elif any(word in text for word in ['solo', 'alone']):
            traveler_type = 'Solo traveler'
        
        # Intent dimensions
        primary_intent = ''
        if any(word in text for word in ['safari', 'wildlife', 'animals']):
            primary_intent = 'Safari/Wildlife'
        elif any(word in text for word in ['heritage', 'roots', 'ancestry', 'culture']):
            primary_intent = 'Heritage/Cultural'
        elif any(word in text for word in ['business', 'conference']):
            primary_intent = 'Business'
        else:
            primary_intent = 'General travel'
        
        # Booking stage
        booking_stage = ''
        if any(word in text for word in ['cost', 'price', 'expensive', 'budget']):
            booking_stage = 'Price research'
        elif any(word in text for word in ['safe', 'safety', 'dangerous']):
            booking_stage = 'Safety evaluation'
        elif any(word in text for word in ['best time', 'when to']):
            booking_stage = 'Timing research'
        else:
            booking_stage = 'Initial research'
        
        # Concern dimensions
        primary_concern = ''
        if 'safe' in text or 'safety' in text:
            primary_concern = 'Safety concerns'
        elif 'cost' in text or 'expensive' in text:
            primary_concern = 'Cost concerns'
        elif 'visa' in text:
            primary_concern = 'Documentation'
        
        # Commercial dimensions
        conversion_probability = 0.5
        if booking_stage == 'Price research':
            conversion_probability = 0.7
        elif booking_stage == 'Safety evaluation':
            conversion_probability = 0.4
        
        return {
            'destination_country': destination_country,
            'destination_region': destination_region,
            'traveler_type': traveler_type,
            'primary_intent': primary_intent,
            'booking_stage': booking_stage,
            'primary_concern': primary_concern,
            'conversion_probability': conversion_probability,
            'processed': True,
            'processing_date': timezone.now(),
            'confidence_score': 0.7
        }

    def show_paa_analysis(self):
        """Show PAA analysis results"""
        from django.db import connection
        cursor = connection.cursor()
        
        self.stdout.write("\n=== PAA Analysis Results ===")
        
        # Destination countries
        cursor.execute("""
            SELECT destination_country, COUNT(*) 
            FROM paa_processing_paa 
            WHERE destination_country != '' 
            GROUP BY destination_country 
            ORDER BY COUNT(*) DESC
        """)
        self.stdout.write("Top Destinations:")
        for row in cursor.fetchall():
            self.stdout.write(f"  {row[0]}: {row[1]}")
        
        # Primary intents
        cursor.execute("""
            SELECT primary_intent, COUNT(*) 
            FROM paa_processing_paa 
            WHERE primary_intent != '' 
            GROUP BY primary_intent 
            ORDER BY COUNT(*) DESC
        """)
        self.stdout.write("\nPrimary Intents:")
        for row in cursor.fetchall():
            self.stdout.write(f"  {row[0]}: {row[1]}")
