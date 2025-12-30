from django.core.management.base import BaseCommand
from paa_processing.models import RelatedSearch
from paa_processing.services import PAAPipeline
from django.utils import timezone

class Command(BaseCommand):
    help = 'Process RelatedSearch records to fill analysis fields'

    def add_arguments(self, parser):
        parser.add_argument(
            '--batch-size',
            type=int,
            default=50,
            help='Number of records to process in batch'
        )
        parser.add_argument(
            '--status',
            type=str,
            default='pending',
            help='Process records with this status'
        )

    def handle(self, *args, **options):
        pipeline = PAAPipeline()
        
        # Get pending RelatedSearch records
        pending_searches = RelatedSearch.objects.filter(
            processing_status=options['status']
        )[:options['batch_size']]
        
        if not pending_searches:
            self.stdout.write("No pending RelatedSearch records found")
            return
        
        self.stdout.write(f"Processing {len(pending_searches)} RelatedSearch records...")
        
        processed_count = 0
        failed_count = 0
        
        for search in pending_searches:
            try:
                # Analyze the search text
                analysis = pipeline.analyze_search_text(search.search_text)
                
                # Update fields with analysis results
                search.primary_interpretation = analysis.get('primary_interpretation', '')
                search.interpretation_confidence = analysis.get('confidence', 0.0)
                search.interpretations = analysis.get('interpretations', {})
                search.journey_stage = analysis.get('journey_stage', 'awareness')
                search.anticipates_questions = analysis.get('anticipates_questions', [])
                
                # Mark as completed
                search.processing_status = 'completed'
                search.processed_at = timezone.now()
                search.save()
                
                processed_count += 1
                
                if processed_count % 10 == 0:
                    self.stdout.write(f"Processed {processed_count} records...")
                    
            except Exception as e:
                search.processing_status = 'failed'
                search.save()
                failed_count += 1
                self.stdout.write(
                    self.style.ERROR(f'Failed to process search {search.id}: {e}')
                )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'Processing complete! Processed: {processed_count}, Failed: {failed_count}'
            )
        )
