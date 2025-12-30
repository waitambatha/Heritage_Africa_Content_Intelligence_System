from django.core.management.base import BaseCommand
from paa_processing.services import PAAPipeline
from paa_processing.models import Seed, PAA

class Command(BaseCommand):
    help = 'Process PAA questions through the complete pipeline'

    def add_arguments(self, parser):
        parser.add_argument(
            '--question',
            type=str,
            help='Process a specific question'
        )
        parser.add_argument(
            '--seed-id',
            type=int,
            help='Process questions from a specific seed'
        )
        parser.add_argument(
            '--batch-size',
            type=int,
            default=10,
            help='Number of questions to process in batch'
        )

    def handle(self, *args, **options):
        pipeline = PAAPipeline()
        
        if options['question']:
            # Process single question
            self.stdout.write(f"Processing question: {options['question']}")
            paa = pipeline.process_paa_question(options['question'])
            self.stdout.write(
                self.style.SUCCESS(f'Successfully processed PAA {paa.id}')
            )
            
        elif options['seed_id']:
            # Process questions from specific seed
            try:
                seed = Seed.objects.get(id=options['seed_id'])
                self.stdout.write(f"Processing questions for seed: {seed.seed}")
                
                # Get real PAA questions from DataForSEO API
                from paa_processing.services import DataForSEOService
                dataforseo = DataForSEOService()
                questions = dataforseo.get_paa_questions(seed.seed)
                
                self.stdout.write(f"Found {len(questions)} PAA questions from DataForSEO")
                
                for question in questions:
                    paa = pipeline.process_paa_question(question, seed)
                    self.stdout.write(f"Processed: {paa.question_text}")
                    
                seed.processed = True
                seed.save()
                
            except Seed.DoesNotExist:
                self.stdout.write(
                    self.style.ERROR(f'Seed with id {options["seed_id"]} not found')
                )
                
        else:
            # Process unprocessed PAA questions
            unprocessed = PAA.objects.filter(processed=False)[:options['batch_size']]
            
            if not unprocessed:
                self.stdout.write("No unprocessed PAA questions found")
                return
            
            self.stdout.write(f"Processing {len(unprocessed)} PAA questions...")
            
            for paa in unprocessed:
                try:
                    # Re-process through pipeline
                    updated_paa = pipeline.process_paa_question(paa.question_text)
                    self.stdout.write(f"Processed: {updated_paa.question_text[:50]}...")
                except Exception as e:
                    self.stdout.write(
                        self.style.ERROR(f'Failed to process PAA {paa.id}: {e}')
                    )
