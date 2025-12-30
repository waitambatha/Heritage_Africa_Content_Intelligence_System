from django.core.management.base import BaseCommand
from paa_processing.models import Seed

class Command(BaseCommand):
    help = 'Load initial seed data for PAA extraction'

    def handle(self, *args, **options):
        seeds_data = [
            # Safari destinations
            ('safari-destinations', 'Kenya safari'),
            ('safari-destinations', 'Tanzania safari'),
            ('safari-destinations', 'Uganda safari'),
            ('safari-destinations', 'Rwanda safari'),
            ('safari-destinations', 'Botswana safari'),
            ('safari-destinations', 'South Africa safari'),
            
            # Safari types
            ('safari-types', 'luxury safari'),
            ('safari-types', 'budget safari'),
            ('safari-types', 'family safari'),
            ('safari-types', 'honeymoon safari'),
            ('safari-types', 'group safari'),
            ('safari-types', 'solo safari'),
            
            # Wildlife experiences
            ('wildlife', 'big five safari'),
            ('wildlife', 'gorilla trekking'),
            ('wildlife', 'wildebeest migration'),
            ('wildlife', 'chimpanzee tracking'),
            ('wildlife', 'bird watching safari'),
            
            # Activities
            ('activities', 'hot air balloon safari'),
            ('activities', 'walking safari'),
            ('activities', 'night game drive'),
            ('activities', 'cultural tours'),
            ('activities', 'photography safari'),
            
            # Accommodations
            ('accommodation', 'safari lodge'),
            ('accommodation', 'tented camp'),
            ('accommodation', 'mobile camp'),
            ('accommodation', 'tree house lodge'),
        ]
        
        created_count = 0
        for category, seed_text in seeds_data:
            seed, created = Seed.objects.get_or_create(
                category=category,
                seed=seed_text
            )
            if created:
                created_count += 1
                self.stdout.write(f"Created seed: {category} - {seed_text}")
        
        self.stdout.write(
            self.style.SUCCESS(f'Successfully loaded {created_count} new seeds')
        )
