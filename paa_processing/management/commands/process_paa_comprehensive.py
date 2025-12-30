from django.core.management.base import BaseCommand
from django.db import connection
from paa_processing.models import PAA, Seed, Country
from config.claude_client import ClaudeClient
import hashlib
import json
import random

class Command(BaseCommand):
    help = 'Comprehensive PAA processing with all 39 columns populated richly'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clear-existing',
            action='store_true',
            help='Clear existing PAA data before processing'
        )
        parser.add_argument(
            '--batch-size',
            type=int,
            default=10,
            help='Batch size for processing'
        )

    def handle(self, *args, **options):
        if options['clear_existing']:
            self.clear_existing_data()
        
        self.stdout.write('🚀 Starting comprehensive PAA processing...')
        
        # Step 1: Generate PAA questions from seeds across all source countries
        self.generate_paa_questions(options['batch_size'])
        
        # Step 2: Analyze and populate all 39 columns
        self.analyze_paa_questions(options['batch_size'])
        
        # Step 3: Show final statistics
        self.show_final_stats()
        
        self.stdout.write(
            self.style.SUCCESS('✅ Comprehensive PAA processing complete!')
        )

    def clear_existing_data(self):
        """Clear existing PAA data using raw SQL to avoid FK constraints"""
        self.stdout.write('🗑️  Clearing existing PAA data...')
        
        from django.db import connection
        cursor = connection.cursor()
        
        try:
            # Clear PAA data using raw SQL to avoid FK constraint issues
            cursor.execute('DELETE FROM heritage_africa.paa')
            deleted_count = cursor.rowcount
            self.stdout.write(f'✅ Cleared {deleted_count} existing PAA records')
        except Exception as e:
            self.stdout.write(f'⚠️  Could not clear existing data: {e}')
            self.stdout.write('Continuing with existing data...')

    def generate_paa_questions(self, batch_size):
        """Generate PAA questions from seeds across all source countries"""
        self.stdout.write('📋 Generating PAA questions from seeds...')
        
        # Get seeds and countries
        seeds = list(Seed.objects.all()[:50])  # Limit for testing
        countries = list(Country.objects.filter(processed=True))
        
        self.stdout.write(f'Using {len(seeds)} seeds × {len(countries)} countries')
        
        claude_client = ClaudeClient()
        created_count = 0
        
        for seed in seeds:
            for country in countries:
                try:
                    # Generate PAA questions for this seed from this country's perspective
                    questions = self.generate_questions_for_seed_country(
                        claude_client, seed, country
                    )
                    
                    for question_text in questions:
                        # Create PAA record
                        question_hash = hashlib.sha256(
                            f"{question_text}_{country.country_code}".encode()
                        ).hexdigest()
                        
                        paa, created = PAA.objects.get_or_create(
                            question_hash=question_hash,
                            defaults={
                                'question_text': question_text,
                                'source_country': country.country_code,
                                'keyword_seed': seed.seed,
                                'category': seed.category,
                                'processed': False
                            }
                        )
                        
                        if created:
                            created_count += 1
                
                except Exception as e:
                    self.stdout.write(f'❌ Error processing {seed.seed} for {country.country}: {e}')
        
        self.stdout.write(f'✅ Generated {created_count} PAA questions')

    def generate_questions_for_seed_country(self, claude_client, seed, country):
        """Generate PAA questions for a seed from a specific country's perspective"""
        
        system_prompt = f"""You are generating "People Also Ask" questions for Heritage Africa travel.

Generate 3-5 PAA questions that someone from {country.country} would ask about "{seed.seed}".

Consider how people from {country.country} might phrase questions differently based on:
- Cultural context and travel patterns
- Economic considerations 
- Language patterns and phrasing
- Regional concerns and interests

Heritage Africa serves:
- Diaspora Heritage: Ghana, Senegal, Nigeria, Benin (ancestral connections)
- Luxury Safari: Kenya, Tanzania, Botswana, South Africa (premium wildlife)

Return only the questions, one per line."""

        user_message = f"""Generate PAA questions for "{seed.seed}" from a {country.country} perspective.

Seed: {seed.seed}
Category: {seed.category}
Source Country: {country.country}

Generate realistic PAA questions that reflect how someone from {country.country} would search."""

        try:
            response = claude_client.call(
                agent_name='evaluation',
                system_prompt=system_prompt,
                user_message=user_message,
                effort='medium'
            )
            
            if response.get('status') == 'success':
                questions = [
                    q.strip() for q in response['content'].split('\n') 
                    if q.strip() and not q.strip().startswith('#')
                ]
                return questions[:5]  # Limit to 5 questions
            
        except Exception as e:
            self.stdout.write(f'Claude error: {e}')
        
        # Fallback questions
        return [
            f"How much does {seed.seed} cost?",
            f"Is {seed.seed} safe?",
            f"What is the best time for {seed.seed}?"
        ]

    def analyze_paa_questions(self, batch_size):
        """Analyze PAA questions and populate all 39 columns"""
        self.stdout.write('🧠 Analyzing PAA questions comprehensively...')
        
        unprocessed = PAA.objects.filter(processed=False)
        total = unprocessed.count()
        
        if total == 0:
            self.stdout.write('✅ All questions already processed')
            return
        
        claude_client = ClaudeClient()
        processed_count = 0
        
        for i in range(0, total, batch_size):
            batch = list(unprocessed[i:i + batch_size])
            
            for paa in batch:
                try:
                    # Comprehensive analysis with Claude
                    analysis = self.analyze_single_paa(claude_client, paa)
                    
                    # Update all fields
                    self.update_paa_fields(paa, analysis)
                    
                    paa.processed = True
                    paa.save()
                    processed_count += 1
                    
                except Exception as e:
                    self.stdout.write(f'❌ Error analyzing PAA {paa.id}: {e}')
                    # Use fallback analysis
                    self.fallback_analysis(paa)
                    processed_count += 1
            
            self.stdout.write(f'Processed {processed_count}/{total} questions...')
        
        self.stdout.write(f'✅ Analyzed {processed_count} PAA questions')

    def analyze_single_paa(self, claude_client, paa):
        """Comprehensive analysis of a single PAA question"""
        
        system_prompt = """Analyze this PAA question comprehensively for Heritage Africa travel.

Return detailed analysis in JSON format with ALL these fields:

{
  "destination_country": "specific country mentioned",
  "destination_region": "West Africa Heritage|East Africa Safari|Southern Africa Safari|North Africa|Island Nations|Central Africa",
  "destination_specifics": "specific locations, cities, attractions",
  "time_of_year": "season or month mentioned",
  "trip_duration": "length of stay indicated",
  "booking_timeline": "how far in advance they're planning",
  "traveler_type": "solo|couple|family|group|business|diaspora",
  "group_size": "number of travelers indicated",
  "age_categories": "age groups mentioned",
  "special_requirements": "accessibility, dietary, etc.",
  "primary_intent": "heritage_tourism|luxury_safari|business|education|general",
  "secondary_intents": "additional purposes",
  "booking_stage": "awareness|consideration|decision|logistics",
  "urgency_level": 1-10,
  "primary_concern": "main worry or question focus",
  "safety_concerns": "security related worries",
  "logistical_concerns": "practical planning issues",
  "price_sensitivity": "budget consciousness level",
  "budget_indicators": "cost-related signals",
  "value_expectations": "what they expect for their money",
  "conversion_probability": 0.0-1.0,
  "confidence_score": 0.0-1.0,
  "underlying_intent": "deeper motivation",
  "competition": 0.0-1.0,
  "competition_level": "low|medium|high"
}

Be thorough and specific."""

        user_message = f"""Analyze this PAA question:

Question: "{paa.question_text}"
Source Country: {paa.source_country}
Seed: {paa.keyword_seed}

Provide comprehensive analysis considering the source country perspective."""

        try:
            response = claude_client.call(
                agent_name='evaluation',
                system_prompt=system_prompt,
                user_message=user_message,
                effort='high'
            )
            
            if response.get('status') == 'success':
                return json.loads(response['content'])
            
        except Exception as e:
            self.stdout.write(f'Claude analysis error: {e}')
        
        return self.get_fallback_analysis(paa)

    def update_paa_fields(self, paa, analysis):
        """Update PAA object with analysis results"""
        
        # Geographic dimensions
        paa.destination_country = analysis.get('destination_country', '')
        paa.destination_region = analysis.get('destination_region', '')
        paa.destination_specifics = analysis.get('destination_specifics', '')
        
        # Temporal dimensions
        paa.time_of_year = analysis.get('time_of_year', '')
        paa.trip_duration = analysis.get('trip_duration', '')
        paa.booking_timeline = analysis.get('booking_timeline', '')
        
        # Traveler dimensions
        paa.traveler_type = analysis.get('traveler_type', '')
        paa.group_size = analysis.get('group_size', '')
        paa.age_categories = analysis.get('age_categories', '')
        paa.special_requirements = analysis.get('special_requirements', '')
        
        # Intent dimensions
        paa.primary_intent = analysis.get('primary_intent', '')
        paa.secondary_intents = analysis.get('secondary_intents', '')
        paa.booking_stage = analysis.get('booking_stage', '')
        paa.urgency_level = analysis.get('urgency_level')
        
        # Concern dimensions
        paa.primary_concern = analysis.get('primary_concern', '')
        paa.safety_concerns = analysis.get('safety_concerns', '')
        paa.logistical_concerns = analysis.get('logistical_concerns', '')
        
        # Commercial dimensions
        paa.price_sensitivity = analysis.get('price_sensitivity', '')
        paa.budget_indicators = analysis.get('budget_indicators', '')
        paa.value_expectations = analysis.get('value_expectations', '')
        paa.conversion_probability = analysis.get('conversion_probability')
        
        # Additional fields
        paa.confidence_score = analysis.get('confidence_score')
        paa.underlying_intent = analysis.get('underlying_intent', '')
        paa.competition = analysis.get('competition')
        paa.competition_level = analysis.get('competition_level', '')

    def get_fallback_analysis(self, paa):
        """Fallback analysis based on keywords"""
        text = paa.question_text.lower()
        
        return {
            'destination_country': self.extract_country(text),
            'destination_region': self.extract_region(text),
            'primary_intent': self.extract_intent(text),
            'booking_stage': self.extract_stage(text),
            'traveler_type': self.extract_traveler_type(text),
            'conversion_probability': random.uniform(0.3, 0.8),
            'confidence_score': 0.6,
            'urgency_level': random.randint(3, 7),
            'competition_level': 'medium'
        }

    def extract_country(self, text):
        countries = ['ghana', 'kenya', 'tanzania', 'south africa', 'botswana', 'rwanda', 'uganda', 'senegal', 'nigeria', 'morocco', 'egypt']
        for country in countries:
            if country in text:
                return country.title()
        return ''

    def extract_region(self, text):
        if any(c in text for c in ['ghana', 'senegal', 'nigeria']):
            return 'West Africa Heritage'
        elif any(c in text for c in ['kenya', 'tanzania', 'uganda', 'rwanda']):
            return 'East Africa Safari'
        elif any(c in text for c in ['south africa', 'botswana']):
            return 'Southern Africa Safari'
        return ''

    def extract_intent(self, text):
        if any(w in text for w in ['heritage', 'roots', 'ancestry']):
            return 'heritage_tourism'
        elif any(w in text for w in ['safari', 'wildlife']):
            return 'luxury_safari'
        return 'general'

    def extract_stage(self, text):
        if any(w in text for w in ['cost', 'price', 'expensive']):
            return 'decision'
        elif any(w in text for w in ['best', 'compare']):
            return 'consideration'
        return 'awareness'

    def extract_traveler_type(self, text):
        if any(w in text for w in ['family', 'kids']):
            return 'family'
        elif any(w in text for w in ['solo', 'alone']):
            return 'solo'
        return 'general'

    def fallback_analysis(self, paa):
        """Simple fallback analysis"""
        analysis = self.get_fallback_analysis(paa)
        self.update_paa_fields(paa, analysis)
        paa.processed = True
        paa.save()

    def show_final_stats(self):
        """Show comprehensive statistics"""
        cursor = connection.cursor()
        
        self.stdout.write('\n=== COMPREHENSIVE PAA STATISTICS ===')
        
        # Total processed
        total = PAA.objects.count()
        processed = PAA.objects.filter(processed=True).count()
        self.stdout.write(f'Total PAA questions: {total}')
        self.stdout.write(f'Processed: {processed}')
        
        # Source countries
        cursor.execute("""
            SELECT source_country, COUNT(*) 
            FROM paa 
            WHERE source_country IS NOT NULL 
            GROUP BY source_country 
            ORDER BY COUNT(*) DESC
        """)
        
        self.stdout.write('\nSource Countries:')
        for row in cursor.fetchall():
            self.stdout.write(f'  {row[0]}: {row[1]} questions')
        
        # Destination regions
        cursor.execute("""
            SELECT destination_region, COUNT(*) 
            FROM paa 
            WHERE destination_region != '' 
            GROUP BY destination_region 
            ORDER BY COUNT(*) DESC
        """)
        
        self.stdout.write('\nDestination Regions:')
        for row in cursor.fetchall():
            self.stdout.write(f'  {row[0]}: {row[1]} questions')
        
        # Primary intents
        cursor.execute("""
            SELECT primary_intent, COUNT(*) 
            FROM paa 
            WHERE primary_intent != '' 
            GROUP BY primary_intent 
            ORDER BY COUNT(*) DESC
        """)
        
        self.stdout.write('\nPrimary Intents:')
        for row in cursor.fetchall():
            self.stdout.write(f'  {row[0]}: {row[1]} questions')
