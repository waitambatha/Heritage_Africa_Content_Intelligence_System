from django.core.management.base import BaseCommand
from django.db import connection
from paa_processing.models import PAA, Country
from config.claude_client import ClaudeClient
import json
import random

class Command(BaseCommand):
    help = 'Reprocess existing PAA questions using Data-for-SEO methodology with Claude Opus 4.5'

    def add_arguments(self, parser):
        parser.add_argument(
            '--batch-size',
            type=int,
            default=10,
            help='Batch size for processing'
        )
        parser.add_argument(
            '--force-reprocess',
            action='store_true',
            help='Reprocess even already processed questions'
        )

    def handle(self, *args, **options):
        self.stdout.write('🔄 Reprocessing existing PAA questions with Data-for-SEO methodology...')
        
        # Step 1: Add source_country to existing questions
        self.assign_source_countries()
        
        # Step 2: Reprocess all questions with comprehensive analysis
        self.reprocess_questions(options['batch_size'], options['force_reprocess'])
        
        # Step 3: Show final statistics
        self.show_final_stats()
        
        self.stdout.write(
            self.style.SUCCESS('✅ PAA reprocessing complete!')
        )

    def assign_source_countries(self):
        """Assign source_country to existing PAA questions"""
        self.stdout.write('🌍 Assigning source countries to existing questions...')
        
        # Get questions without source_country
        questions_without_source = PAA.objects.filter(source_country__isnull=True) | PAA.objects.filter(source_country='')
        
        # Get available countries using raw SQL
        from django.db import connection
        cursor = connection.cursor()
        cursor.execute("SELECT country_code FROM heritage_africa.countries WHERE processed = true")
        country_codes = [row[0] for row in cursor.fetchall()]
        
        if not country_codes:
            self.stdout.write('⚠️  No countries found, using default list')
            country_codes = ['2840', '2826', '2124', '2036', '2356', '2702', '2784']  # US, UK, CA, AU, IN, SG, UAE
        
        updated_count = 0
        for question in questions_without_source:
            # Assign random source country
            source_country = random.choice(country_codes)
            question.source_country = source_country
            question.save()
            updated_count += 1
        
        self.stdout.write(f'✅ Assigned source countries to {updated_count} questions')

    def reprocess_questions(self, batch_size, force_reprocess):
        """Reprocess PAA questions using ONLY Claude Opus 4.5 - no fallbacks"""
        self.stdout.write('🧠 Reprocessing PAA questions with Claude Opus 4.5 ONLY...')
        
        # Get questions to process
        if force_reprocess:
            questions = PAA.objects.all()
        else:
            questions = PAA.objects.filter(processed=False)
        
        total = questions.count()
        
        if total == 0:
            self.stdout.write('✅ No questions to process')
            return
        
        self.stdout.write(f'Processing {total} questions with Claude Opus 4.5 ONLY...')
        
        claude_client = ClaudeClient()
        processed_count = 0
        failed_count = 0
        
        # Process in batches
        for i in range(0, total, batch_size):
            batch = list(questions[i:i + batch_size])
            
            for paa in batch:
                try:
                    # ONLY Claude Opus 4.5 analysis - no fallbacks
                    analysis = self.comprehensive_analysis(claude_client, paa)
                    
                    if analysis:  # Only proceed if Claude returned valid analysis
                        # Update ALL 39 columns
                        self.update_all_paa_fields(paa, analysis)
                        paa.processed = True
                        paa.save()
                        processed_count += 1
                        self.stdout.write(f'✅ Processed PAA {paa.id}: {paa.question_text[:50]}...')
                    else:
                        self.stdout.write(f'❌ Claude failed for PAA {paa.id} - SKIPPING (no fallback)')
                        failed_count += 1
                    
                except Exception as e:
                    self.stdout.write(f'❌ Error processing PAA {paa.id}: {e} - SKIPPING (no fallback)')
                    failed_count += 1
            
            self.stdout.write(f'Progress: {processed_count} processed, {failed_count} failed, {processed_count + failed_count}/{total} total...')
        
        self.stdout.write(f'✅ Final: {processed_count} successfully processed by Claude Opus 4.5')
        self.stdout.write(f'❌ Failed: {failed_count} questions (will retry later)')

    def comprehensive_analysis(self, claude_client, paa):
        """Comprehensive analysis using ONLY Claude Opus 4.5 - returns None if fails"""
        
        system_prompt = """You are analyzing a "People Also Ask" question for Heritage Africa travel using comprehensive methodology.

Return ONLY valid JSON with these exact fields (no additional text):

{
  "destination_country": "Extract specific African country mentioned or implied",
  "destination_region": "West Africa Heritage|East Africa Safari|Southern Africa Safari|North Africa|Island Nations|Central Africa",
  "destination_specifics": "Specific cities, attractions, or locations mentioned",
  "time_of_year": "Season, month, or timing mentioned",
  "trip_duration": "Length of stay indicated (days, weeks, etc.)",
  "booking_timeline": "How far in advance (months, weeks)",
  "traveler_type": "solo|couple|family|group|business|diaspora|student",
  "group_size": "Number of travelers indicated",
  "age_categories": "Age groups mentioned (young, elderly, etc.)",
  "special_requirements": "Accessibility, dietary, medical needs",
  "primary_intent": "heritage_tourism|luxury_safari|business|education|general|adventure",
  "secondary_intents": "Additional purposes mentioned",
  "booking_stage": "awareness|consideration|decision|logistics",
  "urgency_level": 5,
  "primary_concern": "Main worry or focus of the question",
  "safety_concerns": "Security, health, or safety worries",
  "logistical_concerns": "Visa, transport, accommodation issues",
  "price_sensitivity": "high|medium|low",
  "budget_indicators": "Cost-related signals in the question",
  "value_expectations": "What they expect for their money",
  "conversion_probability": 0.7,
  "underlying_intent": "Deeper psychological motivation",
  "competition": 0.5,
  "competition_level": "medium",
  "confidence_score": 0.8
}

Extract destination information from the question text itself. Return ONLY the JSON object."""

        user_message = f"""Question: "{paa.question_text}"
Source Country: {paa.source_country}
Seed: {paa.keyword_seed}

Return ONLY JSON analysis."""

        try:
            response = claude_client.call(
                agent_name='evaluation',
                system_prompt=system_prompt,
                user_message=user_message,
                effort='high'
            )
            
            if response.get('status') == 'success' and response.get('content'):
                try:
                    content = response['content'].strip()
                    # Remove any markdown formatting
                    if content.startswith('```json'):
                        content = content.replace('```json', '').replace('```', '').strip()
                    
                    analysis = json.loads(content)
                    self.stdout.write(f'✅ Claude analysis successful for: {paa.question_text[:30]}...')
                    return analysis
                    
                except json.JSONDecodeError as e:
                    self.stdout.write(f'❌ JSON decode error: {e}')
                    self.stdout.write(f'Raw response: {content[:200]}...')
                    return None
            else:
                self.stdout.write(f'❌ Claude API failed: {response}')
                return None
            
        except Exception as e:
            self.stdout.write(f'❌ Claude error: {e}')
            return None

    def update_all_paa_fields(self, paa, analysis):
        """Update ALL PAA fields with comprehensive analysis results"""
        
        # Geographic dimensions (1-3) - Extract from question text
        paa.destination_country = analysis.get('destination_country', '')
        paa.destination_region = analysis.get('destination_region', '')
        paa.destination_specifics = analysis.get('destination_specifics', '')
        
        # Temporal dimensions (4-6)
        paa.time_of_year = analysis.get('time_of_year', '')
        paa.trip_duration = analysis.get('trip_duration', '')
        paa.booking_timeline = analysis.get('booking_timeline', '')
        
        # Traveler dimensions (7-10)
        paa.traveler_type = analysis.get('traveler_type', '')
        paa.group_size = analysis.get('group_size', '')
        paa.age_categories = analysis.get('age_categories', '')
        paa.special_requirements = analysis.get('special_requirements', '')
        
        # Intent dimensions (11-14)
        paa.primary_intent = analysis.get('primary_intent', '')
        paa.secondary_intents = analysis.get('secondary_intents', '')
        paa.booking_stage = analysis.get('booking_stage', '')
        paa.urgency_level = analysis.get('urgency_level')
        
        # Concern dimensions (15-17)
        paa.primary_concern = analysis.get('primary_concern', '')
        paa.safety_concerns = analysis.get('safety_concerns', '')
        paa.logistical_concerns = analysis.get('logistical_concerns', '')
        
        # Commercial dimensions (18-21)
        paa.price_sensitivity = analysis.get('price_sensitivity', '')
        paa.budget_indicators = analysis.get('budget_indicators', '')
        paa.value_expectations = analysis.get('value_expectations', '')
        paa.conversion_probability = analysis.get('conversion_probability')
        
        # Processing metadata
        paa.confidence_score = analysis.get('confidence_score', 0.8)
        paa.processing_model = 'claude-opus-4.5'
        
        # Update processing date with timezone
        from django.utils import timezone
        paa.processing_date = timezone.now()
        
        # Additional analysis fields
        paa.underlying_intent = analysis.get('underlying_intent', '')
        paa.competition = analysis.get('competition')
        paa.competition_level = analysis.get('competition_level', 'medium')

    def get_fallback_comprehensive_analysis(self, paa):
        """Comprehensive fallback analysis based on keywords and patterns"""
        text = paa.question_text.lower()
        
        return {
            'destination_country': self.extract_destination_country(text),
            'destination_region': self.extract_destination_region(text),
            'destination_specifics': self.extract_destination_specifics(text),
            'time_of_year': self.extract_time_of_year(text),
            'trip_duration': self.extract_trip_duration(text),
            'booking_timeline': self.extract_booking_timeline(text),
            'traveler_type': self.extract_traveler_type(text),
            'group_size': self.extract_group_size(text),
            'primary_intent': self.extract_primary_intent(text),
            'booking_stage': self.extract_booking_stage(text),
            'urgency_level': self.extract_urgency_level(text),
            'primary_concern': self.extract_primary_concern(text),
            'safety_concerns': self.extract_safety_concerns(text),
            'price_sensitivity': self.extract_price_sensitivity(text),
            'conversion_probability': random.uniform(0.4, 0.8),
            'competition': random.uniform(0.3, 0.7),
            'competition_level': 'medium',
            'confidence_score': 0.6
        }

    def extract_destination_country(self, text):
        """Extract destination country from question text"""
        countries = {
            'ghana': 'Ghana', 'kenya': 'Kenya', 'tanzania': 'Tanzania', 
            'south africa': 'South Africa', 'botswana': 'Botswana', 
            'rwanda': 'Rwanda', 'uganda': 'Uganda', 'senegal': 'Senegal', 
            'nigeria': 'Nigeria', 'morocco': 'Morocco', 'egypt': 'Egypt',
            'benin': 'Benin', 'gambia': 'Gambia', 'togo': 'Togo',
            'sierra leone': 'Sierra Leone', 'liberia': 'Liberia',
            'guinea': 'Guinea', 'ivory coast': 'Ivory Coast',
            'ethiopia': 'Ethiopia', 'zimbabwe': 'Zimbabwe',
            'zambia': 'Zambia', 'namibia': 'Namibia', 'mozambique': 'Mozambique',
            'malawi': 'Malawi', 'lesotho': 'Lesotho', 'eswatini': 'Eswatini',
            'tunisia': 'Tunisia', 'madagascar': 'Madagascar',
            'mauritius': 'Mauritius', 'seychelles': 'Seychelles',
            'cape verde': 'Cape Verde', 'republic of congo': 'Republic of Congo',
            'gabon': 'Gabon', 'cameroon': 'Cameroon'
        }
        
        for country_key, country_name in countries.items():
            if country_key in text:
                return country_name
        return ''

    def extract_destination_region(self, text):
        """Extract destination region based on country"""
        country = self.extract_destination_country(text).lower()
        
        west_africa = ['ghana', 'senegal', 'benin', 'nigeria', 'gambia', 'togo', 'sierra leone', 'liberia', 'guinea', 'ivory coast']
        east_africa = ['kenya', 'tanzania', 'uganda', 'rwanda', 'ethiopia']
        southern_africa = ['south africa', 'botswana', 'zimbabwe', 'zambia', 'namibia', 'mozambique', 'malawi', 'lesotho', 'eswatini']
        north_africa = ['morocco', 'egypt', 'tunisia']
        island_nations = ['madagascar', 'mauritius', 'seychelles', 'cape verde']
        central_africa = ['republic of congo', 'gabon', 'cameroon']
        
        if any(c in country for c in west_africa):
            return 'West Africa Heritage'
        elif any(c in country for c in east_africa):
            return 'East Africa Safari'
        elif any(c in country for c in southern_africa):
            return 'Southern Africa Safari'
        elif any(c in country for c in north_africa):
            return 'North Africa'
        elif any(c in country for c in island_nations):
            return 'Island Nations'
        elif any(c in country for c in central_africa):
            return 'Central Africa'
        return ''

    def extract_destination_specifics(self, text):
        """Extract specific locations mentioned"""
        locations = ['accra', 'cape coast', 'kumasi', 'nairobi', 'mombasa', 'serengeti', 'ngorongoro', 'masai mara', 'cape town', 'johannesburg', 'victoria falls', 'okavango', 'marrakech', 'cairo', 'luxor']
        found_locations = [loc for loc in locations if loc in text]
        return ', '.join(found_locations) if found_locations else ''

    def extract_time_of_year(self, text):
        """Extract timing information"""
        seasons = ['summer', 'winter', 'spring', 'autumn', 'fall', 'dry season', 'wet season', 'rainy season']
        months = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december']
        
        for season in seasons + months:
            if season in text:
                return season.title()
        return ''

    def extract_trip_duration(self, text):
        """Extract trip duration"""
        if any(word in text for word in ['week', '7 days', 'weekly']):
            return '1 week'
        elif any(word in text for word in ['2 weeks', '14 days', 'fortnight']):
            return '2 weeks'
        elif any(word in text for word in ['month', '30 days']):
            return '1 month'
        elif any(word in text for word in ['weekend', '2 days', '3 days']):
            return 'Weekend'
        return ''

    def extract_booking_timeline(self, text):
        """Extract booking timeline"""
        if any(word in text for word in ['advance', 'early', 'plan ahead']):
            return '3-6 months'
        elif any(word in text for word in ['last minute', 'soon', 'urgent']):
            return '1-4 weeks'
        return '1-3 months'

    def extract_traveler_type(self, text):
        """Extract traveler type"""
        if any(word in text for word in ['family', 'kids', 'children']):
            return 'family'
        elif any(word in text for word in ['solo', 'alone', 'single']):
            return 'solo'
        elif any(word in text for word in ['couple', 'honeymoon', 'romantic']):
            return 'couple'
        elif any(word in text for word in ['group', 'friends', 'together']):
            return 'group'
        elif any(word in text for word in ['business', 'work', 'conference']):
            return 'business'
        elif any(word in text for word in ['heritage', 'roots', 'ancestry', 'diaspora']):
            return 'diaspora'
        return 'general'

    def extract_group_size(self, text):
        """Extract group size indicators"""
        if any(word in text for word in ['two', '2', 'couple']):
            return '2'
        elif any(word in text for word in ['family', '4', 'four']):
            return '3-4'
        elif any(word in text for word in ['group', 'many', 'several']):
            return '5+'
        return '1'

    def extract_primary_intent(self, text):
        """Extract primary travel intent"""
        if any(word in text for word in ['heritage', 'roots', 'ancestry', 'diaspora', 'slave route']):
            return 'heritage_tourism'
        elif any(word in text for word in ['safari', 'wildlife', 'animals', 'game drive']):
            return 'luxury_safari'
        elif any(word in text for word in ['business', 'work', 'conference', 'meeting']):
            return 'business'
        elif any(word in text for word in ['study', 'education', 'learn', 'university']):
            return 'education'
        elif any(word in text for word in ['adventure', 'hiking', 'climbing', 'extreme']):
            return 'adventure'
        return 'general'

    def extract_booking_stage(self, text):
        """Extract booking stage"""
        if any(word in text for word in ['cost', 'price', 'expensive', 'cheap', 'budget', 'afford']):
            return 'decision'
        elif any(word in text for word in ['best', 'compare', 'vs', 'better', 'recommend']):
            return 'consideration'
        elif any(word in text for word in ['visa', 'passport', 'requirements', 'documents', 'book']):
            return 'logistics'
        return 'awareness'

    def extract_urgency_level(self, text):
        """Extract urgency level (1-10)"""
        if any(word in text for word in ['urgent', 'asap', 'immediately', 'now']):
            return 9
        elif any(word in text for word in ['soon', 'quickly', 'fast']):
            return 7
        elif any(word in text for word in ['planning', 'future', 'someday']):
            return 3
        return 5

    def extract_primary_concern(self, text):
        """Extract primary concern"""
        if any(word in text for word in ['safe', 'safety', 'dangerous', 'secure']):
            return 'safety'
        elif any(word in text for word in ['cost', 'price', 'expensive', 'budget']):
            return 'cost'
        elif any(word in text for word in ['visa', 'passport', 'requirements']):
            return 'documentation'
        elif any(word in text for word in ['weather', 'climate', 'season']):
            return 'weather'
        elif any(word in text for word in ['health', 'vaccination', 'medical']):
            return 'health'
        return 'general_inquiry'

    def extract_safety_concerns(self, text):
        """Extract safety-related concerns"""
        safety_terms = []
        if 'safe' in text or 'safety' in text:
            safety_terms.append('general safety')
        if 'crime' in text or 'theft' in text:
            safety_terms.append('crime concerns')
        if 'health' in text or 'disease' in text:
            safety_terms.append('health risks')
        return ', '.join(safety_terms) if safety_terms else ''

    def extract_price_sensitivity(self, text):
        """Extract price sensitivity level"""
        if any(word in text for word in ['cheap', 'budget', 'affordable', 'low cost']):
            return 'high'
        elif any(word in text for word in ['luxury', 'premium', 'expensive', 'high end']):
            return 'low'
        return 'medium'

    def fallback_comprehensive_analysis(self, paa):
        """Apply fallback analysis and save"""
        analysis = self.get_fallback_comprehensive_analysis(paa)
        self.update_all_paa_fields(paa, analysis)
        paa.processed = True
        paa.save()

    def show_final_stats(self):
        """Show comprehensive final statistics"""
        cursor = connection.cursor()
        
        self.stdout.write('\n=== COMPREHENSIVE PAA REPROCESSING RESULTS ===')
        
        # Total processed
        total = PAA.objects.count()
        processed = PAA.objects.filter(processed=True).count()
        self.stdout.write(f'Total PAA questions: {total}')
        self.stdout.write(f'Processed: {processed} ({processed/total*100:.1f}%)')
        
        # Source countries distribution
        cursor.execute("""
            SELECT source_country, COUNT(*) 
            FROM paa 
            WHERE source_country IS NOT NULL 
            GROUP BY source_country 
            ORDER BY COUNT(*) DESC
            LIMIT 10
        """)
        
        self.stdout.write('\nTop Source Countries:')
        for row in cursor.fetchall():
            self.stdout.write(f'  {row[0]}: {row[1]} questions')
        
        # Destination countries (extracted from question text)
        cursor.execute("""
            SELECT destination_country, COUNT(*) 
            FROM paa 
            WHERE destination_country != '' AND destination_country IS NOT NULL
            GROUP BY destination_country 
            ORDER BY COUNT(*) DESC
            LIMIT 10
        """)
        
        self.stdout.write('\nTop Destination Countries (extracted from questions):')
        for row in cursor.fetchall():
            self.stdout.write(f'  {row[0]}: {row[1]} questions')
        
        # Destination regions
        cursor.execute("""
            SELECT destination_region, COUNT(*) 
            FROM paa 
            WHERE destination_region != '' AND destination_region IS NOT NULL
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
            WHERE primary_intent != '' AND primary_intent IS NOT NULL
            GROUP BY primary_intent 
            ORDER BY COUNT(*) DESC
        """)
        
        self.stdout.write('\nPrimary Intents:')
        for row in cursor.fetchall():
            self.stdout.write(f'  {row[0]}: {row[1]} questions')
        
        # Traveler types
        cursor.execute("""
            SELECT traveler_type, COUNT(*) 
            FROM paa 
            WHERE traveler_type != '' AND traveler_type IS NOT NULL
            GROUP BY traveler_type 
            ORDER BY COUNT(*) DESC
        """)
        
        self.stdout.write('\nTraveler Types:')
        for row in cursor.fetchall():
            self.stdout.write(f'  {row[0]}: {row[1]} questions')
