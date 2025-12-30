from django.core.management.base import BaseCommand
from autocomplete.models import AutocompleteSuggestion
from autocomplete.services import GoogleSuggestHarvester

class Command(BaseCommand):
    help = 'Update existing autocomplete suggestions with destination_country and destination_region'

    def add_arguments(self, parser):
        parser.add_argument(
            '--batch-size',
            type=int,
            default=100,
            help='Number of suggestions to process at once'
        )

    def handle(self, *args, **options):
        harvester = GoogleSuggestHarvester()
        
        # Get all suggestions without destination info
        suggestions = AutocompleteSuggestion.objects.filter(
            destination_country__isnull=True
        ) | AutocompleteSuggestion.objects.filter(
            destination_country=''
        )
        
        total = suggestions.count()
        self.stdout.write(f"Found {total} suggestions to update")
        
        updated_count = 0
        batch_size = options['batch_size']
        
        for i in range(0, total, batch_size):
            batch = suggestions[i:i + batch_size]
            
            for suggestion in batch:
                # Extract destination info
                dest_country, dest_region = harvester.extract_destination_info(
                    suggestion.suggestion_text
                )
                
                if dest_country:  # Only update if we found a destination
                    suggestion.destination_country = dest_country
                    suggestion.destination_region = dest_region
                    suggestion.save()
                    updated_count += 1
            
            self.stdout.write(f"Processed {min(i + batch_size, total)}/{total} suggestions...")
        
        self.stdout.write(
            self.style.SUCCESS(f'✅ Updated {updated_count} suggestions with destination info')
        )
        
        # Show statistics
        self.show_destination_stats()

    def show_destination_stats(self):
        """Show destination statistics"""
        from django.db import connection
        cursor = connection.cursor()
        
        self.stdout.write("\n=== DESTINATION STATISTICS ===")
        
        # Destination countries
        cursor.execute("""
            SELECT destination_country, COUNT(*) 
            FROM autocomplete_autocompletesuggestion 
            WHERE destination_country != '' 
            GROUP BY destination_country 
            ORDER BY COUNT(*) DESC
            LIMIT 10
        """)
        
        self.stdout.write("Top Destination Countries:")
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
