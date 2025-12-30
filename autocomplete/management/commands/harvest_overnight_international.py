from django.core.management.base import BaseCommand
from django.db import connection
from autocomplete.models import AutocompleteSuggestion
from autocomplete.services import GoogleSuggestHarvester, AutocompletePipeline
import requests
import json
import hashlib
import time

class Command(BaseCommand):
    help = 'Overnight harvest: Full autocomplete suggestions from all countries'

    def add_arguments(self, parser):
        parser.add_argument('--suggestions-per-country', type=int, default=100)
        parser.add_argument('--analyze', action='store_true', help='Analyze suggestions after harvest')
        parser.add_argument('--cluster', action='store_true', help='Build clusters after analysis')

    def handle(self, *args, **options):
        self.stdout.write('🌙 Overnight international autocomplete harvest...')
        
        # Get country mapping
        country_mapping = self.get_country_mapping()
        
        # Get comprehensive seed terms
        seed_terms = self.get_comprehensive_seeds()
        
        suggestions_per_country = options['suggestions_per_country']
        
        self.stdout.write(f'Harvesting from {len(country_mapping)} countries')
        self.stdout.write(f'Target: {suggestions_per_country} suggestions per country')
        self.stdout.write(f'Total target: {len(country_mapping) * suggestions_per_country} suggestions')
        
        total_created = 0
        
        for country_code, country_name in country_mapping.items():
            if country_name == 'United States':  # Skip US
                continue
                
            self.stdout.write(f'\n🌍 Processing {country_name} ({country_code})...')
            country_created = 0
            
            for seed_term in seed_terms:
                if country_created >= suggestions_per_country:
                    break
                    
                try:
                    suggestions = self.harvest_suggestions(seed_term, country_code)
                    
                    for suggestion_data in suggestions:
                        if country_created >= suggestions_per_country:
                            break
                            
                        # Extract destination info
                        dest_country, dest_region = self.extract_destination_info(suggestion_data['suggestion_text'])
                        
                        # Create suggestion with country NAME
                        suggestion, created = AutocompleteSuggestion.objects.get_or_create(
                            suggestion_hash=suggestion_data['suggestion_hash'],
                            seed_term=seed_term,
                            defaults={
                                **suggestion_data,
                                'source_country': country_name,  # Use country NAME
                                'destination_country': dest_country,
                                'destination_region': dest_region,
                            }
                        )
                        
                        if created:
                            country_created += 1
                            total_created += 1
                
                except Exception as e:
                    self.stdout.write(f'  ❌ Error with {seed_term}: {e}')
            
            self.stdout.write(f'  📊 {country_name}: {country_created} suggestions created')
        
        self.stdout.write(f'\n🎉 Overnight harvest complete: {total_created} new suggestions')
        
        # Analysis and clustering
        if options['analyze']:
            self.analyze_suggestions()
        
        if options['cluster']:
            self.build_clusters()
        
        self.show_final_stats()

    def get_country_mapping(self):
        """Get country code to name mapping"""
        cursor = connection.cursor()
        cursor.execute("SELECT country_code, country FROM heritage_africa.countries WHERE processed = true")
        
        country_mapping = {}
        for code, name in cursor.fetchall():
            country_mapping[code] = name
        
        return country_mapping

    def get_comprehensive_seeds(self):
        """Get comprehensive seed terms for overnight harvest"""
        return [
            # Heritage destinations
            "Ghana travel", "Ghana heritage tour", "Ghana roots journey",
            "Senegal travel", "Senegal heritage", "Goree Island",
            "Nigeria travel", "Nigeria heritage", "Lagos travel",
            "Benin travel", "Benin heritage", "Cotonou travel",
            
            # Safari destinations  
            "Kenya safari", "Kenya travel", "Masai Mara safari",
            "Tanzania safari", "Tanzania travel", "Serengeti safari",
            "Uganda safari", "Uganda travel", "gorilla trekking",
            "Rwanda safari", "Rwanda travel", "Rwanda gorillas",
            "Botswana safari", "Botswana travel", "Okavango Delta",
            
            # Southern Africa
            "South Africa travel", "South Africa safari", "Cape Town travel",
            "Zimbabwe travel", "Victoria Falls", "Zambia travel",
            "Namibia travel", "Namibia safari", "Etosha safari",
            
            # North Africa
            "Morocco travel", "Morocco tour", "Marrakech travel",
            "Egypt travel", "Egypt tour", "Cairo travel",
            "Tunisia travel", "Tunisia tour",
            
            # Island nations
            "Madagascar travel", "Mauritius travel", "Seychelles travel",
            "Cape Verde travel",
            
            # General African travel
            "Africa travel", "African safari", "Africa tour",
            "African heritage", "Africa vacation", "Africa holiday"
        ]

    def harvest_suggestions(self, seed_term, country_code):
        """Harvest suggestions for seed term from specific country"""
        url = "http://suggestqueries.google.com/complete/search"
        params = {
            "client": "firefox",
            "q": seed_term,
            "hl": "en",
            "gl": country_code
        }
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        try:
            response = requests.get(url, params=params, headers=headers, timeout=10)
            
            if response.status_code != 200:
                return []
            
            text = response.text
            
            # Parse response
            if 'window.google.ac.h(' in text:
                start = text.find('[')
                end = text.rfind(']') + 1
                if start != -1 and end > start:
                    json_str = text[start:end]
                    data = json.loads(json_str)
                else:
                    return []
            else:
                try:
                    data = json.loads(text)
                except:
                    return []
            
            suggestions = data[1] if len(data) > 1 and isinstance(data[1], list) else []
            
            results = []
            for position, suggestion in enumerate(suggestions[:10], 1):
                if isinstance(suggestion, str) and suggestion.strip():
                    suggestion_hash = hashlib.sha256(suggestion.lower().strip().encode()).hexdigest()
                    results.append({
                        "seed_term": seed_term,
                        "suggestion_text": suggestion.strip(),
                        "suggestion_position": position,
                        "suggestion_hash": suggestion_hash
                    })
            
            time.sleep(2.0)  # Rate limiting
            return results
            
        except Exception as e:
            return []

    def extract_destination_info(self, text):
        """Extract destination country and region"""
        text_lower = text.lower()
        
        destinations = {
            'ghana': ('Ghana', 'West Africa Heritage'),
            'senegal': ('Senegal', 'West Africa Heritage'),
            'nigeria': ('Nigeria', 'West Africa Heritage'),
            'benin': ('Benin', 'West Africa Heritage'),
            'kenya': ('Kenya', 'East Africa Safari'),
            'tanzania': ('Tanzania', 'East Africa Safari'),
            'uganda': ('Uganda', 'East Africa Safari'),
            'rwanda': ('Rwanda', 'East Africa Safari'),
            'ethiopia': ('Ethiopia', 'East Africa Safari'),
            'south africa': ('South Africa', 'Southern Africa Safari'),
            'botswana': ('Botswana', 'Southern Africa Safari'),
            'zimbabwe': ('Zimbabwe', 'Southern Africa Safari'),
            'zambia': ('Zambia', 'Southern Africa Safari'),
            'namibia': ('Namibia', 'Southern Africa Safari'),
            'morocco': ('Morocco', 'North Africa'),
            'egypt': ('Egypt', 'North Africa'),
            'tunisia': ('Tunisia', 'North Africa'),
            'madagascar': ('Madagascar', 'Island Nations'),
            'mauritius': ('Mauritius', 'Island Nations'),
            'seychelles': ('Seychelles', 'Island Nations'),
            'cape verde': ('Cape Verde', 'Island Nations')
        }
        
        for country_key, (country_name, region) in destinations.items():
            if country_key in text_lower:
                return country_name, region
        
        return '', ''

    def analyze_suggestions(self):
        """Analyze unprocessed suggestions"""
        self.stdout.write('🧠 Analyzing new suggestions...')
        
        pipeline = AutocompletePipeline()
        unprocessed = AutocompleteSuggestion.objects.filter(processed=False)
        
        if unprocessed.exists():
            pipeline.analyze_unprocessed(batch_size=50)
            self.stdout.write('✅ Analysis complete')
        else:
            self.stdout.write('✅ No new suggestions to analyze')

    def build_clusters(self):
        """Build intent clusters"""
        self.stdout.write('🔗 Building intent clusters...')
        
        pipeline = AutocompletePipeline()
        pipeline.build_intent_clusters()
        self.stdout.write('✅ Clustering complete')

    def show_final_stats(self):
        """Show final statistics"""
        cursor = connection.cursor()
        
        self.stdout.write('\n=== FINAL AUTOCOMPLETE STATISTICS ===')
        
        # By source country
        cursor.execute("""
            SELECT source_country, COUNT(*) 
            FROM autocomplete_autocompletesuggestion 
            GROUP BY source_country 
            ORDER BY COUNT(*) DESC
        """)
        
        self.stdout.write('Suggestions by Source Country:')
        for row in cursor.fetchall():
            self.stdout.write(f'  {row[0]}: {row[1]} suggestions')
        
        # By destination region
        cursor.execute("""
            SELECT destination_region, COUNT(*) 
            FROM autocomplete_autocompletesuggestion 
            WHERE destination_region != '' 
            GROUP BY destination_region 
            ORDER BY COUNT(*) DESC
        """)
        
        self.stdout.write('\nBy Destination Region:')
        for row in cursor.fetchall():
            self.stdout.write(f'  {row[0]}: {row[1]} suggestions')
        
        total = AutocompleteSuggestion.objects.count()
        processed = AutocompleteSuggestion.objects.filter(processed=True).count()
        self.stdout.write(f'\nTotal: {total} suggestions ({processed} analyzed)')
