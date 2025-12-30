from django.core.management.base import BaseCommand
from autocomplete.services import AutocompletePipeline

class Command(BaseCommand):
    help = 'Build intent clusters from analyzed autocomplete suggestions'

    def handle(self, *args, **options):
        pipeline = AutocompletePipeline()
        
        self.stdout.write("🔗 Building intent clusters from analyzed suggestions...")
        pipeline.build_intent_clusters()
        
        self.stdout.write(self.style.SUCCESS("✅ Clustering complete!"))
