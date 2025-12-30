from django.core.management.base import BaseCommand
from autocomplete.models import AutocompleteSuggestion, IntentCluster
from autocomplete.services import AutocompletePipeline, GoogleSuggestHarvester
from django.utils import timezone

class Command(BaseCommand):
    help = 'Process all existing autocomplete suggestions - analyze and cluster'

    def add_arguments(self, parser):
        parser.add_argument(
            '--batch-size',
            type=int,
            default=100,
            help='Batch size for processing'
        )

    def handle(self, *args, **options):
        self.stdout.write('🔄 Processing existing autocomplete data...')
        
        # Step 1: Update destination info for all suggestions
        self.update_destinations()
        
        # Step 2: Analyze unprocessed suggestions
        self.analyze_suggestions(options['batch_size'])
        
        # Step 3: Build intent clusters
        self.build_clusters()
        
        # Step 4: Show final statistics
        self.show_final_stats()
        
        self.stdout.write(
            self.style.SUCCESS('✅ All autocomplete data processed!')
        )

    def update_destinations(self):
        """Update destination_country and destination_region for all suggestions"""
        self.stdout.write('🌍 Updating destination information...')
        
        harvester = GoogleSuggestHarvester()
        
        # Get suggestions without destination info
        suggestions = AutocompleteSuggestion.objects.filter(
            destination_country__isnull=True
        ) | AutocompleteSuggestion.objects.filter(
            destination_country=''
        )
        
        updated_count = 0
        total = suggestions.count()
        
        for i, suggestion in enumerate(suggestions, 1):
            # Extract destination info
            dest_country, dest_region = harvester.extract_destination_info(
                suggestion.suggestion_text
            )
            
            if dest_country:  # Only update if we found a destination
                suggestion.destination_country = dest_country
                suggestion.destination_region = dest_region
                suggestion.save()
                updated_count += 1
            
            if i % 100 == 0:
                self.stdout.write(f'  Processed {i}/{total} suggestions...')
        
        self.stdout.write(f'✅ Updated {updated_count} suggestions with destination info')

    def analyze_suggestions(self, batch_size):
        """Analyze all unprocessed suggestions using fallback method"""
        self.stdout.write('🧠 Analyzing unprocessed suggestions...')
        
        # Get unprocessed suggestions
        unprocessed = AutocompleteSuggestion.objects.filter(processed=False)
        total = unprocessed.count()
        
        if total == 0:
            self.stdout.write('✅ All suggestions already processed')
            return
        
        self.stdout.write(f'Found {total} unprocessed suggestions')
        
        # Process all with fallback analysis (faster and more reliable)
        processed_count = 0
        for suggestion in unprocessed:
            self.fallback_analyze(suggestion)
            processed_count += 1
            
            if processed_count % 50 == 0:
                self.stdout.write(f'  Analyzed {processed_count}/{total} suggestions...')
        
        self.stdout.write(f'✅ Analyzed {processed_count} suggestions')

    def fallback_analyze(self, suggestion):
        """Simple fallback analysis for suggestions"""
        text = suggestion.suggestion_text.lower()
        
        # Determine market segment
        if any(word in text for word in ['heritage', 'roots', 'ancestry', 'diaspora', 'african american']):
            suggestion.market_segment = 'diaspora_heritage'
        elif any(word in text for word in ['safari', 'wildlife', 'luxury', 'lodge']):
            suggestion.market_segment = 'luxury_safari'
        elif any(word in text for word in ['business', 'conference', 'meeting']):
            suggestion.market_segment = 'business_travel'
        elif any(word in text for word in ['study', 'education', 'university', 'school']):
            suggestion.market_segment = 'educational_travel'
        else:
            suggestion.market_segment = 'general_travel'
        
        # Determine journey stage
        if any(word in text for word in ['cost', 'price', 'cheap', 'expensive', 'budget']):
            suggestion.journey_stage = 'decision'
        elif any(word in text for word in ['best', 'top', 'compare', 'review']):
            suggestion.journey_stage = 'consideration'
        elif any(word in text for word in ['visa', 'passport', 'requirements', 'when']):
            suggestion.journey_stage = 'logistics'
        else:
            suggestion.journey_stage = 'awareness'
        
        suggestion.processed = True
        suggestion.analyzed_at = timezone.now()
        suggestion.save()

    def build_clusters(self):
        """Build intent clusters from processed suggestions"""
        self.stdout.write('🔗 Building intent clusters...')
        
        pipeline = AutocompletePipeline()
        
        try:
            pipeline.build_intent_clusters()
            self.stdout.write('✅ Intent clusters built successfully')
        except Exception as e:
            self.stdout.write(f'❌ Error building clusters: {e}')
            # Create basic clusters manually
            self.create_basic_clusters()

    def create_basic_clusters(self):
        """Create basic intent clusters manually"""
        self.stdout.write('🔧 Creating basic clusters...')
        
        # Clear existing clusters
        IntentCluster.objects.all().delete()
        
        # Define basic clusters
        clusters = [
            {
                'cluster_name': 'Heritage Cost Research',
                'canonical_phrase': 'Ghana travel cost',
                'market_segment': 'diaspora_heritage',
                'primary_interpretation': 'Price research for heritage travel',
                'typical_journey_stage': 'decision'
            },
            {
                'cluster_name': 'Safari Luxury Planning',
                'canonical_phrase': 'Kenya luxury safari',
                'market_segment': 'luxury_safari',
                'primary_interpretation': 'Premium safari planning',
                'typical_journey_stage': 'consideration'
            },
            {
                'cluster_name': 'General Africa Travel',
                'canonical_phrase': 'Africa travel guide',
                'market_segment': 'general_travel',
                'primary_interpretation': 'General travel planning',
                'typical_journey_stage': 'awareness'
            }
        ]
        
        created_count = 0
        for cluster_data in clusters:
            cluster = IntentCluster.objects.create(**cluster_data)
            
            # Assign suggestions to clusters based on market segment
            suggestions = AutocompleteSuggestion.objects.filter(
                market_segment=cluster_data['market_segment'],
                intent_cluster__isnull=True
            )[:50]  # Limit to 50 per cluster
            
            for suggestion in suggestions:
                suggestion.intent_cluster = cluster
                suggestion.save()
            
            cluster.variant_count = suggestions.count()
            cluster.save()
            created_count += 1
        
        self.stdout.write(f'✅ Created {created_count} basic clusters')

    def show_final_stats(self):
        """Show final processing statistics"""
        from django.db import connection
        cursor = connection.cursor()
        
        self.stdout.write('\n=== FINAL PROCESSING STATISTICS ===')
        
        # Total processed
        total = AutocompleteSuggestion.objects.count()
        processed = AutocompleteSuggestion.objects.filter(processed=True).count()
        self.stdout.write(f'Total suggestions: {total}')
        self.stdout.write(f'Processed: {processed} ({processed/total*100:.1f}%)')
        
        # Market segments
        cursor.execute("""
            SELECT market_segment, COUNT(*) 
            FROM autocomplete_autocompletesuggestion 
            WHERE market_segment IS NOT NULL 
            GROUP BY market_segment 
            ORDER BY COUNT(*) DESC
        """)
        
        self.stdout.write('\nMarket Segments:')
        for row in cursor.fetchall():
            self.stdout.write(f'  {row[0]}: {row[1]} suggestions')
        
        # Destination regions
        cursor.execute("""
            SELECT destination_region, COUNT(*) 
            FROM autocomplete_autocompletesuggestion 
            WHERE destination_region != '' 
            GROUP BY destination_region 
            ORDER BY COUNT(*) DESC
        """)
        
        self.stdout.write('\nDestination Regions:')
        for row in cursor.fetchall():
            self.stdout.write(f'  {row[0]}: {row[1]} suggestions')
        
        # Intent clusters
        cluster_count = IntentCluster.objects.count()
        clustered_suggestions = AutocompleteSuggestion.objects.filter(
            intent_cluster__isnull=False
        ).count()
        
        self.stdout.write(f'\nIntent Clusters: {cluster_count}')
        self.stdout.write(f'Clustered suggestions: {clustered_suggestions}')
