from django.core.management.base import BaseCommand
from autocomplete.services import AutocompletePipeline
import os
import json
import signal
import sys

class Command(BaseCommand):
    help = 'Harvest Google autocomplete suggestions for African travel queries with pause/resume'
    
    def __init__(self):
        super().__init__()
        self.paused = False
        self.progress_file = 'harvest_progress.json'
        
    def add_arguments(self, parser):
        parser.add_argument(
            '--analyze',
            action='store_true',
            help='Analyze harvested suggestions after harvesting'
        )
        parser.add_argument(
            '--cluster',
            action='store_true', 
            help='Build intent clusters after analysis'
        )
        parser.add_argument(
            '--batch-size',
            type=int,
            default=50,
            help='Batch size for analysis (default: 50)'
        )
        parser.add_argument(
            '--resume',
            action='store_true',
            help='Resume from previous progress'
        )
        parser.add_argument(
            '--reset',
            action='store_true',
            help='Reset progress and start fresh'
        )
    
    def signal_handler(self, signum, frame):
        """Handle Ctrl+C gracefully"""
        self.stdout.write('\n⏸️  Pausing... Press Ctrl+C again to save and exit')
        self.paused = True
        
    def save_progress(self, current_seed_idx, current_country_idx, total_seeds, total_countries):
        """Save current progress to file"""
        progress = {
            'current_seed_idx': current_seed_idx,
            'current_country_idx': current_country_idx,
            'total_seeds': total_seeds,
            'total_countries': total_countries,
            'completed_calls': current_seed_idx * total_countries + current_country_idx
        }
        
        with open(self.progress_file, 'w') as f:
            json.dump(progress, f)
        
        self.stdout.write(f'💾 Progress saved: {progress["completed_calls"]}/{total_seeds * total_countries} calls completed')
    
    def load_progress(self):
        """Load progress from file"""
        if os.path.exists(self.progress_file):
            with open(self.progress_file, 'r') as f:
                return json.load(f)
        return None
    
    def handle(self, *args, **options):
        # Set up signal handler for graceful pause
        signal.signal(signal.SIGINT, self.signal_handler)
        
        if options['reset'] and os.path.exists(self.progress_file):
            os.remove(self.progress_file)
            self.stdout.write('🔄 Progress reset')
        
        pipeline = AutocompletePipeline()
        
        self.stdout.write(
            self.style.SUCCESS('🚀 Starting Heritage Africa Autocomplete Harvesting')
        )
        self.stdout.write('💡 Press Ctrl+C to pause and save progress')
        
        # Step 1: Harvest suggestions with pause/resume
        self.stdout.write('📡 Harvesting Google autocomplete suggestions...')
        
        if options['resume']:
            progress = self.load_progress()
            if progress:
                self.stdout.write(f'📂 Resuming from {progress["completed_calls"]}/{progress["total_seeds"] * progress["total_countries"]} calls')
            else:
                self.stdout.write('⚠️  No previous progress found, starting fresh')
        else:
            progress = None
        
        completed = self.harvest_with_progress(pipeline, progress)
        
        if not completed:
            self.stdout.write('⏸️  Harvesting paused. Run with --resume to continue.')
            return
        
        self.stdout.write(
            self.style.SUCCESS('✅ Harvesting complete!')
        )
        
        # Clean up progress file on completion
        if os.path.exists(self.progress_file):
            os.remove(self.progress_file)
        
        # Step 2: Analyze if requested
        if options['analyze']:
            self.stdout.write('🧠 Analyzing suggestions with Claude AI...')
            pipeline.analyze_unprocessed(batch_size=options['batch_size'])
            self.stdout.write(
                self.style.SUCCESS('✅ Analysis complete!')
            )
        
        # Step 3: Build clusters if requested
        if options['cluster']:
            self.stdout.write('🔗 Building intent clusters...')
            pipeline.build_intent_clusters()
            self.stdout.write(
                self.style.SUCCESS('✅ Clustering complete!')
            )
    
    def harvest_with_progress(self, pipeline, resume_progress=None):
        """Harvest with progress tracking and pause capability"""
        seed_terms = pipeline.harvester.get_seed_terms()
        source_countries = pipeline.harvester.get_source_countries()
        
        total_seeds = len(seed_terms)
        total_countries = len(source_countries)
        total_calls = total_seeds * total_countries
        
        # Resume from progress or start fresh
        start_seed_idx = resume_progress['current_seed_idx'] if resume_progress else 0
        start_country_idx = resume_progress['current_country_idx'] if resume_progress else 0
        
        self.stdout.write(f'📊 Total: {total_seeds} seeds × {total_countries} countries = {total_calls} calls')
        self.stdout.write(f'⏱️  Estimated time: {total_calls * 2 / 3600:.1f} hours')
        
        created_count = 0
        
        for seed_idx in range(start_seed_idx, total_seeds):
            if self.paused:
                self.save_progress(seed_idx, 0, total_seeds, total_countries)
                return False
            
            seed_term = seed_terms[seed_idx]
            country_start = start_country_idx if seed_idx == start_seed_idx else 0
            
            for country_idx in range(country_start, total_countries):
                if self.paused:
                    self.save_progress(seed_idx, country_idx, total_seeds, total_countries)
                    return False
                
                source_country = source_countries[country_idx]
                current_call = seed_idx * total_countries + country_idx + 1
                
                # Show progress with percentage
                percentage = (current_call / total_calls) * 100
                self.stdout.write(f'🔄 [{percentage:5.1f}%] {current_call}/{total_calls}: {seed_term} ({source_country})')
                
                try:
                    # Generate suggestions
                    suggestions_data = pipeline._generate_suggestions_sync(seed_term, source_country)
                    
                    for suggestion_data in suggestions_data:
                        # Extract destination info
                        dest_country, dest_region = pipeline.harvester.extract_destination_info(
                            suggestion_data['suggestion_text']
                        )
                        
                        from autocomplete.models import AutocompleteSuggestion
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
                
                except Exception as e:
                    self.stdout.write(f'❌ Error: {e}')
                
                # Save progress every 50 calls
                if current_call % 50 == 0:
                    self.save_progress(seed_idx, country_idx + 1, total_seeds, total_countries)
        
        self.stdout.write(f'🎉 Created {created_count} new suggestions!')
        return True
