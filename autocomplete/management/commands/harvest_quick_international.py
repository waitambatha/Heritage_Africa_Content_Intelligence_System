from django.core.management.base import BaseCommand
from django.db import connection
from autocomplete.models import AutocompleteSuggestion
from autocomplete.services import GoogleSuggestHarvester
import requests
import json
import hashlib
import time

class Command(BaseCommand):
    help = 'Quick harvest: 5 autocomplete suggestions per country (excluding US)'

    def handle(self, *args, **options):
        self.stdout.write('🚀 Quick international autocomplete harvest...')
        
        # Get country mapping (code to name)
        country_mapping = self.get_country_mapping()
        
        # Get seed terms (Heritage Africa destinations)
        seed_terms = [
            "Ghana travel", "Kenya safari", "Tanzania safari", "South Africa travel",
            "Botswana safari", "Rwanda travel", "Uganda safari", "Senegal travel",
            "Nigeria travel", "Morocco travel"
        ]
        
        self.stdout.write(f'Harvesting from {len(country_mapping)} countries × {len(seed_terms)} seeds')
        self.stdout.write('Target: 5 suggestions per country (quick demo)')
        
        total_created = 0
        
        for country_code, country_name in country_mapping.items():
            if country_name == 'United States':  # Skip US
                continue
                
            self.stdout.write(f'\n🌍 Processing {country_name} ({country_code})...')
            country_created = 0
            
            for seed_term in seed_terms:
                if country_created >= 5:  # Limit to 5 per country
                    break
                    
                try:
                    suggestions = self.harvest_suggestions(seed_term, country_code)
                    
                    for suggestion_data in suggestions:
                        if country_created >= 5:
                            break
                            
                        # Extract destination info
                        dest_country, dest_region = self.extract_destination_info(suggestion_data['suggestion_text'])
                        
                        # Create suggestion with country NAME (not code)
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
                            self.stdout.write(f'  ✅ {suggestion_data["suggestion_text"][:50]}...')
                
                except Exception as e:
                    self.stdout.write(f'  ❌ Error: {e}')
            
            self.stdout.write(f'  📊 {country_name}: {country_created} suggestions created')
        
        self.stdout.write(f'\n🎉 Quick harvest complete: {total_created} new suggestions')
        self.show_stats()

    def get_country_mapping(self):
        """Get country code to name mapping from database"""
        cursor = connection.cursor()
        cursor.execute("SELECT country_code, country FROM heritage_africa.countries WHERE processed = true")
        
        country_mapping = {}
        for code, name in cursor.fetchall():
            country_mapping[code] = name
        
        return country_mapping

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
            for position, suggestion in enumerate(suggestions[:3], 1):  # Limit to 3 per seed
                if isinstance(suggestion, str) and suggestion.strip():
                    suggestion_hash = hashlib.sha256(suggestion.lower().strip().encode()).hexdigest()
                    results.append({
                        "seed_term": seed_term,
                        "suggestion_text": suggestion.strip(),
                        "suggestion_position": position,
                        "suggestion_hash": suggestion_hash
                    })
            
            time.sleep(1.0)  # Rate limiting
            return results
            
        except Exception as e:
            print(f"Error harvesting {seed_term} from {country_code}: {e}")
            return []

    def extract_destination_info(self, text):
        """Extract destination country and region"""
        text_lower = text.lower()
        
        # Heritage Africa destinations
        destinations = {
            'ghana': ('Ghana', 'West Africa Heritage'),
            'kenya': ('Kenya', 'East Africa Safari'),
            'tanzania': ('Tanzania', 'East Africa Safari'),
            'south africa': ('South Africa', 'Southern Africa Safari'),
            'botswana': ('Botswana', 'Southern Africa Safari'),
            'rwanda': ('Rwanda', 'East Africa Safari'),
            'uganda': ('Uganda', 'East Africa Safari'),
            'senegal': ('Senegal', 'West Africa Heritage'),
            'nigeria': ('Nigeria', 'West Africa Heritage'),
            'morocco': ('Morocco', 'North Africa')
        }
        
        for country_key, (country_name, region) in destinations.items():
            if country_key in text_lower:
                return country_name, region
        
        return '', ''

    def show_stats(self):
        """Show current statistics"""
        cursor = connection.cursor()
        
        self.stdout.write('\n=== CURRENT AUTOCOMPLETE STATISTICS ===')
        
        # Total by source country
        cursor.execute("""
            SELECT source_country, COUNT(*) 
            FROM autocomplete_autocompletesuggestion 
            GROUP BY source_country 
            ORDER BY COUNT(*) DESC
        """)
        
        self.stdout.write('Suggestions by Source Country:')
        for row in cursor.fetchall():
            self.stdout.write(f'  {row[0]}: {row[1]} suggestions')
        
        # Total suggestions
        total = AutocompleteSuggestion.objects.count()
        self.stdout.write(f'\nTotal suggestions: {total}')
