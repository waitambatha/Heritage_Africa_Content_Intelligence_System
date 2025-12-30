from django.core.management.base import BaseCommand
from autocomplete.services import AutocompletePipeline

class Command(BaseCommand):
    help = 'Analyze existing autocomplete suggestions'

    def handle(self, *args, **options):
        pipeline = AutocompletePipeline()
        
        self.stdout.write("🧠 Starting Claude analysis of autocomplete suggestions...")
        pipeline.analyze_unprocessed()
        
        self.stdout.write(self.style.SUCCESS("✅ Analysis complete!"))
