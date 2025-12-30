from django.core.management.base import BaseCommand
from django.db import connection
from paa_processing.models import PAA, Seed, Country
from config.claude_client import ClaudeClient
import hashlib
import json
import random

class Command(BaseCommand):
    help = 'Generate new PAA questions without clearing existing data'

    def add_arguments(self, parser):
        parser.add_argument(
            '--seeds',
            type=int,
            default=10,
            help='Number of seeds to process'
        )
        parser.add_argument(
            '--countries',
            type=int,
            default=5,
            help='Number of countries to process'
        )

    def handle(self, *args, **options):
        self.stdout.write('🚀 Generating new PAA questions...')
        
        # Generate new PAA questions
        self.generate_paa_questions(options['seeds'], options['countries'])
        
        # Analyze unprocessed questions
        self.analyze_unprocessed_questions()
        
        # Show statistics
        self.show_stats()
        
        self.stdout.write(
            self.style.SUCCESS('✅ PAA generation complete!')
        )

    def generate_paa_questions(self, max_seeds, max_countries):
        """Generate PAA questions from seeds and countries"""
        self.stdout.write('📋 Generating PAA questions...')
        
        # Get seeds and countries
        seeds = list(Seed.objects.all()[:max_seeds])
        countries = list(Country.objects.filter(processed=True)[:max_countries])
        
        self.stdout.write(f'Using {len(seeds)} seeds × {len(countries)} countries')
        
        claude_client = ClaudeClient()
        created_count = 0
        
        for seed in seeds:
            for country in countries:
                try:
                    # Generate questions for this seed/country combination
                    questions = self.generate_questions_for_combination(
                        claude_client, seed, country
                    )
                    
                    for question_text in questions:
                        # Create unique hash
                        question_hash = hashlib.sha256(
                            f"{question_text}_{country.country_code}".encode()
                        ).hexdigest()
                        
                        # Create PAA record if it doesn't exist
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
                            self.stdout.write(f'✅ Created: {question_text[:50]}... (from {country.country_code})')
                
                except Exception as e:
                    self.stdout.write(f'❌ Error: {seed.seed} + {country.country}: {e}')
        
        self.stdout.write(f'🎉 Generated {created_count} new PAA questions')

    def generate_questions_for_combination(self, claude_client, seed, country):
        """Generate questions for seed/country combination"""
        
        system_prompt = f"""Generate "People Also Ask" questions for Heritage Africa travel.

Create 2-3 realistic PAA questions that someone from {country.country} would ask about "{seed.seed}".

Consider cultural context:
- How people from {country.country} typically phrase travel questions
- Economic considerations relevant to {country.country}
- Regional travel patterns and concerns

Heritage Africa focuses on:
- Diaspora Heritage: Ghana, Senegal, Nigeria, Benin
- Luxury Safari: Kenya, Tanzania, Botswana, South Africa

Return only the questions, one per line."""

        user_message = f"""Generate PAA questions for "{seed.seed}" from {country.country} perspective.

Seed: {seed.seed}
Category: {seed.category}
Source Country: {country.country}"""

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
                return questions[:3]
            
        except Exception as e:
            self.stdout.write(f'Claude error: {e}')
        
        # Fallback questions
        return [
            f"How much does {seed.seed} cost from {country.country}?",
            f"Is {seed.seed} safe for travelers from {country.country}?"
        ]

    def analyze_unprocessed_questions(self):
        """Analyze unprocessed PAA questions"""
        self.stdout.write('🧠 Analyzing unprocessed questions...')
        
        unprocessed = PAA.objects.filter(processed=False)
        total = unprocessed.count()
        
        if total == 0:
            self.stdout.write('✅ No unprocessed questions')
            return
        
        claude_client = ClaudeClient()
        processed_count = 0
        
        for paa in unprocessed:
            try:
                # Comprehensive analysis
                analysis = self.analyze_single_question(claude_client, paa)
                
                # Update fields
                self.update_paa_with_analysis(paa, analysis)
                
                paa.processed = True
                paa.save()
                processed_count += 1
                
                if processed_count % 5 == 0:
                    self.stdout.write(f'Analyzed {processed_count}/{total}...')
                
            except Exception as e:
                self.stdout.write(f'❌ Analysis error for PAA {paa.id}: {e}')
                # Simple fallback
                self.simple_analysis(paa)
                processed_count += 1
        
        self.stdout.write(f'✅ Analyzed {processed_count} questions')

    def analyze_single_question(self, claude_client, paa):
        """Analyze a single PAA question comprehensively"""
        
        system_prompt = """Analyze this PAA question for Heritage Africa travel. Return JSON with these fields:

{
  "destination_country": "country mentioned or implied",
  "destination_region": "West Africa Heritage|East Africa Safari|Southern Africa Safari|North Africa|Island Nations|Central Africa",
  "primary_intent": "heritage_tourism|luxury_safari|business|education|general",
  "traveler_type": "solo|couple|family|group|diaspora|business",
  "booking_stage": "awareness|consideration|decision|logistics",
  "primary_concern": "main concern or question focus",
  "conversion_probability": 0.0-1.0,
  "confidence_score": 0.0-1.0
}"""

        user_message = f"""Question: "{paa.question_text}"
Source Country: {paa.source_country}
Seed: {paa.keyword_seed}

Analyze considering the source country perspective."""

        try:
            response = claude_client.call(
                agent_name='evaluation',
                system_prompt=system_prompt,
                user_message=user_message,
                effort='medium'
            )
            
            if response.get('status') == 'success':
                return json.loads(response['content'])
            
        except Exception as e:
            self.stdout.write(f'Claude analysis error: {e}')
        
        return self.get_simple_analysis(paa)

    def update_paa_with_analysis(self, paa, analysis):
        """Update PAA with analysis results"""
        paa.destination_country = analysis.get('destination_country', '')
        paa.destination_region = analysis.get('destination_region', '')
        paa.primary_intent = analysis.get('primary_intent', '')
        paa.traveler_type = analysis.get('traveler_type', '')
        paa.booking_stage = analysis.get('booking_stage', '')
        paa.primary_concern = analysis.get('primary_concern', '')
        paa.conversion_probability = analysis.get('conversion_probability')
        paa.confidence_score = analysis.get('confidence_score')

    def get_simple_analysis(self, paa):
        """Simple keyword-based analysis"""
        text = paa.question_text.lower()
        
        return {
            'destination_country': self.extract_country(text),
            'destination_region': self.extract_region(text),
            'primary_intent': self.extract_intent(text),
            'traveler_type': 'general',
            'booking_stage': self.extract_stage(text),
            'primary_concern': 'general_inquiry',
            'conversion_probability': random.uniform(0.4, 0.7),
            'confidence_score': 0.6
        }

    def simple_analysis(self, paa):
        """Apply simple analysis and save"""
        analysis = self.get_simple_analysis(paa)
        self.update_paa_with_analysis(paa, analysis)
        paa.processed = True
        paa.save()

    def extract_country(self, text):
        countries = ['ghana', 'kenya', 'tanzania', 'south africa', 'botswana', 'rwanda', 'senegal', 'nigeria']
        for country in countries:
            if country in text:
                return country.title()
        return ''

    def extract_region(self, text):
        if any(c in text for c in ['ghana', 'senegal', 'nigeria']):
            return 'West Africa Heritage'
        elif any(c in text for c in ['kenya', 'tanzania', 'rwanda']):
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

    def show_stats(self):
        """Show generation statistics"""
        cursor = connection.cursor()
        
        self.stdout.write('\n=== PAA GENERATION STATISTICS ===')
        
        # Total questions
        total = PAA.objects.count()
        processed = PAA.objects.filter(processed=True).count()
        self.stdout.write(f'Total PAA questions: {total}')
        self.stdout.write(f'Processed: {processed}')
        
        # By source country
        cursor.execute("""
            SELECT source_country, COUNT(*) 
            FROM paa 
            WHERE source_country IS NOT NULL 
            GROUP BY source_country 
            ORDER BY COUNT(*) DESC
        """)
        
        self.stdout.write('\nBy Source Country:')
        for row in cursor.fetchall():
            self.stdout.write(f'  {row[0]}: {row[1]} questions')
        
        # By destination region
        cursor.execute("""
            SELECT destination_region, COUNT(*) 
            FROM paa 
            WHERE destination_region != '' 
            GROUP BY destination_region 
            ORDER BY COUNT(*) DESC
        """)
        
        self.stdout.write('\nBy Destination Region:')
        for row in cursor.fetchall():
            self.stdout.write(f'  {row[0]}: {row[1]} questions')
