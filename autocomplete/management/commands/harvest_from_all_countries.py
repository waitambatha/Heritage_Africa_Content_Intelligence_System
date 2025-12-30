from django.core.management.base import BaseCommand
from autocomplete.services import GoogleSuggestHarvester
from autocomplete.models import AutocompleteSuggestion
import requests
import json
import hashlib
import time

class Command(BaseCommand):
    help = 'Harvest autocomplete suggestions from all 35 source countries in database'

    def add_arguments(self, parser):
        parser.add_argument(
            '--seed-terms',
            type=int,
            default=5,
            help='Number of seed terms to process'
        )
        parser.add_argument(
            '--countries',
            type=int,
            default=3,
            help='Number of source countries to process'
        )

    def handle(self, *args, **options):
        harvester = GoogleSuggestHarvester()
        
        # Get source countries from database
        source_countries = harvester.get_source_countries()
        seed_terms = harvester.get_seed_terms()
        
        # Limit based on options
        source_countries = source_countries[:options['countries']]
        seed_terms = seed_terms[:options['seed_terms']]
        
        self.stdout.write(f"🌍 Harvesting from {len(source_countries)} countries")
        self.stdout.write(f"🔍 Using {len(seed_terms)} seed terms")
        self.stdout.write(f"📊 Total API calls: {len(source_countries) * len(seed_terms)}")
        
        # Run synchronous harvesting
        self.harvest_all_sync(harvester, seed_terms, source_countries)

    def harvest_all_sync(self, harvester, seed_terms, source_countries):
        """Harvest suggestions from all countries synchronously"""
        
        total_suggestions = 0
        created_count = 0
        
        for country_code in source_countries:
            self.stdout.write(f"\n🔄 Processing country: {country_code}")
            
            for seed_term in seed_terms:
                try:
                    # Harvest suggestions synchronously
                    suggestions_data = self.harvest_seed_sync(seed_term, country_code)
                    
                    for suggestion_data in suggestions_data:
                        # Extract destination info
                        dest_country, dest_region = harvester.extract_destination_info(
                            suggestion_data['suggestion_text']
                        )
                        
                        # Create or update suggestion
                        suggestion, created = AutocompleteSuggestion.objects.get_or_create(
                            suggestion_hash=suggestion_data['suggestion_hash'],
                            seed_term=seed_term,
                            defaults={
                                **suggestion_data,
                                'destination_country': dest_country,
                                'destination_region': dest_region,
                            }
                        )
                        
                        if created:
                            created_count += 1
                        
                        total_suggestions += 1
                    
                    self.stdout.write(f"  ✅ {seed_term}: {len(suggestions_data)} suggestions")
                    
                except Exception as e:
                    self.stdout.write(f"  ❌ {seed_term}: {e}")
        
        self.stdout.write(
            self.style.SUCCESS(f'\n🎉 Harvesting complete!')
        )
        self.stdout.write(f"📊 Total suggestions processed: {total_suggestions}")
        self.stdout.write(f"🆕 New suggestions created: {created_count}")
        
        # Show destination statistics
        self.show_stats()

    def harvest_seed_sync(self, seed_term: str, source_country: str):
        """Synchronous version of harvest_seed_term"""
        url = "http://suggestqueries.google.com/complete/search"
        params = {
            "client": "firefox",
            "q": seed_term,
            "hl": "en", 
            "gl": source_country
        }
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        try:
            response = requests.get(url, params=params, headers=headers, timeout=10)
            
            if response.status_code != 200:
                return []
            
            text = response.text
            
            # Handle different response formats
            if 'window.google.ac.h(' in text:
                # JSONP format - extract JSON
                start = text.find('[')
                end = text.rfind(']') + 1
                if start != -1 and end > start:
                    json_str = text[start:end]
                    data = json.loads(json_str)
                else:
                    return []
            else:
                # Try direct JSON parsing
                try:
                    data = json.loads(text)
                except:
                    return []
        
            # Extract suggestions from response
            suggestions = data[1] if len(data) > 1 and isinstance(data[1], list) else []
            
            results = []
            for position, suggestion in enumerate(suggestions[:10], 1):  # Limit to 10
                if isinstance(suggestion, str) and suggestion.strip():
                    suggestion_hash = hashlib.sha256(suggestion.lower().strip().encode()).hexdigest()
                    results.append({
                        "seed_term": seed_term,
                        "suggestion_text": suggestion.strip(),
                        "suggestion_position": position,
                        "source_country": source_country,
                        "suggestion_hash": suggestion_hash
                    })
            
            # Rate limiting
            time.sleep(2.0)
            return results
            
        except Exception as e:
            print(f"Error harvesting {seed_term} from {source_country}: {e}")
            return []

    def show_stats(self):
        """Show harvesting statistics"""
        from django.db import connection
        cursor = connection.cursor()
        
        self.stdout.write("\n=== HARVESTING STATISTICS ===")
        
        # Source countries
        cursor.execute("""
            SELECT source_country, COUNT(*) 
            FROM autocomplete_autocompletesuggestion 
            GROUP BY source_country 
            ORDER BY COUNT(*) DESC
            LIMIT 10
        """)
        
        self.stdout.write("Top Source Countries:")
        for row in cursor.fetchall():
            self.stdout.write(f"  {row[0]}: {row[1]} suggestions")
        
        # Destination regions
        cursor.execute("""
            SELECT destination_region, COUNT(*) 
            FROM autocomplete_autocompletesuggestion 
            WHERE destination_region != '' 
            GROUP BY destination_region 
            ORDER BY COUNT(*) DESC
        """)
        
        self.stdout.write("\nDestination Regions:")
        for row in cursor.fetchall():
            self.stdout.write(f"  {row[0]}: {row[1]} suggestions")
