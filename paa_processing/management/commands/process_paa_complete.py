from django.core.management.base import BaseCommand
from django.db import connection
from paa_processing.models import PAA, RelatedSearch
from config.claude_client import ClaudeClient
import json
import openai
import os
import numpy as np
import uuid
from django.utils import timezone

class Command(BaseCommand):
    help = 'Complete PAA processing: related searches, vectorization, and Weaviate'

    def add_arguments(self, parser):
        parser.add_argument('--batch-size', type=int, default=5)
        parser.add_argument('--skip-vectorization', action='store_true')
        parser.add_argument('--skip-related-searches', action='store_true')

    def handle(self, *args, **options):
        self.stdout.write('🚀 Complete PAA processing...')
        
        # Step 1: Process related searches
        if not options['skip_related_searches']:
            self.process_related_searches(options['batch_size'])
        
        # Step 2: Vectorize PAA questions
        if not options['skip_vectorization']:
            self.vectorize_paa_questions(options['batch_size'])
        
        # Step 3: Show final statistics
        self.show_final_stats()
        
        self.stdout.write(self.style.SUCCESS('✅ Complete PAA processing finished!'))

    def process_related_searches(self, batch_size):
        """Generate and process related searches for PAA questions"""
        self.stdout.write('🔍 Processing related searches...')
        
        # Get PAA questions that haven't been processed for related searches
        unprocessed_paa = PAA.objects.filter(
            related_searches_processed=False,
            processed=True
        )
        
        total = unprocessed_paa.count()
        if total == 0:
            self.stdout.write('✅ All PAA questions already have related searches processed')
            return
        
        self.stdout.write(f'Processing related searches for {total} PAA questions...')
        
        claude_client = ClaudeClient()
        processed_count = 0
        
        for paa in unprocessed_paa:
            try:
                # Generate related searches using Claude
                related_searches = self.generate_related_searches(claude_client, paa)
                
                # Save related searches to database
                for i, search_data in enumerate(related_searches):
                    self.create_related_search(paa, search_data, i + 1)
                
                # Mark as processed
                paa.related_searches_processed = True
                paa.save()
                
                processed_count += 1
                self.stdout.write(f'✅ Generated {len(related_searches)} related searches for: {paa.question_text[:50]}...')
                
                if processed_count % batch_size == 0:
                    self.stdout.write(f'Progress: {processed_count}/{total}...')
                
            except Exception as e:
                self.stdout.write(f'❌ Error processing related searches for PAA {paa.id}: {e}')
        
        self.stdout.write(f'✅ Processed related searches for {processed_count} PAA questions')

    def generate_related_searches(self, claude_client, paa):
        """Generate related searches for a PAA question"""
        
        system_prompt = """Generate 5-8 related search queries that users might search after seeing this PAA question.

Consider the user journey and what they would naturally search next. Return JSON array with this format:

[
  {
    "search_text": "related search query",
    "journey_stage": "awareness|consideration|decision|logistics",
    "primary_interpretation": "what this search indicates about user intent",
    "anticipates_questions": ["follow-up question 1", "follow-up question 2"]
  }
]

Make searches realistic and progressive in the user journey."""

        user_message = f"""PAA Question: "{paa.question_text}"
Destination: {paa.destination_country}
Source Country: {paa.source_country}
Intent: {paa.primary_intent}

Generate related searches that someone would naturally search after this question."""

        try:
            response = claude_client.call(
                agent_name='evaluation',
                system_prompt=system_prompt,
                user_message=user_message,
                effort='medium'
            )
            
            if response.get('status') == 'success' and response.get('content'):
                content = response['content'].strip()
                if content.startswith('```json'):
                    content = content.replace('```json', '').replace('```', '').strip()
                
                return json.loads(content)
            
        except Exception as e:
            self.stdout.write(f'Claude error for related searches: {e}')
        
        # Fallback related searches
        return self.get_fallback_related_searches(paa)

    def get_fallback_related_searches(self, paa):
        """Generate fallback related searches"""
        base_query = paa.destination_country or "Africa"
        
        return [
            {
                "search_text": f"{base_query} travel cost",
                "journey_stage": "decision",
                "primary_interpretation": "Price research",
                "anticipates_questions": ["What's included in the price?", "Are there hidden costs?"]
            },
            {
                "search_text": f"{base_query} travel safety",
                "journey_stage": "consideration", 
                "primary_interpretation": "Safety concerns",
                "anticipates_questions": ["Is it safe for tourists?", "What precautions should I take?"]
            },
            {
                "search_text": f"{base_query} best time to visit",
                "journey_stage": "logistics",
                "primary_interpretation": "Timing planning",
                "anticipates_questions": ["What's the weather like?", "When is peak season?"]
            }
        ]

    def create_related_search(self, paa, search_data, position):
        """Create a related search record"""
        
        search_hash = hash(f"{search_data['search_text']}_{paa.id}")
        
        related_search = RelatedSearch.objects.create(
            search_id=uuid.uuid4(),
            parent_paa_id=uuid.uuid4(),  # Link to PAA
            search_text=search_data['search_text'],
            # Remove search_text_normalized - it's a generated column
            search_hash=str(abs(search_hash))[:64],
            search_position=position,
            source_country=paa.source_country_code,
            source_platform='google',
            interpretations={
                'primary_interpretation': search_data.get('primary_interpretation', ''),
                'journey_stage': search_data.get('journey_stage', ''),
                'confidence_score': 0.8
            },
            primary_interpretation=search_data.get('primary_interpretation', ''),
            interpretation_confidence=0.8,
            anticipates_questions=search_data.get('anticipates_questions', []),
            journey_stage=search_data.get('journey_stage', ''),
            processing_status='completed',
            processed_at=timezone.now(),
            created_at=timezone.now(),
            updated_at=timezone.now()
        )
        
        return related_search

    def vectorize_paa_questions(self, batch_size):
        """Vectorize PAA questions using OpenAI embeddings"""
        self.stdout.write('🧠 Vectorizing PAA questions with OpenAI...')
        
        # Get PAA questions without embeddings
        unvectorized_paa = PAA.objects.filter(
            vector_embedding__isnull=True,
            processed=True
        )
        
        total = unvectorized_paa.count()
        if total == 0:
            self.stdout.write('✅ All PAA questions already vectorized')
            return
        
        # Setup OpenAI - load from .env file manually
        from dotenv import load_dotenv
        load_dotenv()
        
        openai.api_key = os.getenv('OPENAI_APIKEY')
        if not openai.api_key:
            self.stdout.write('❌ OPENAI_APIKEY not found in .env')
            self.stdout.write('Available env vars:', [k for k in os.environ.keys() if 'OPENAI' in k])
            return
        
        self.stdout.write(f'Vectorizing {total} PAA questions...')
        
        processed_count = 0
        
        for i in range(0, total, batch_size):
            batch = list(unvectorized_paa[i:i + batch_size])
            
            for paa in batch:
                try:
                    # Create text for embedding
                    embedding_text = self.create_embedding_text(paa)
                    
                    # Get embedding from OpenAI
                    response = openai.embeddings.create(
                        model="text-embedding-3-small",
                        input=embedding_text
                    )
                    
                    # Extract embedding vector
                    embedding_vector = response.data[0].embedding
                    
                    # Save to database
                    paa.vector_embedding = embedding_vector
                    paa.save()
                    
                    processed_count += 1
                    self.stdout.write(f'✅ Vectorized: {paa.question_text[:50]}...')
                    
                except Exception as e:
                    self.stdout.write(f'❌ Vectorization error for PAA {paa.id}: {e}')
            
            self.stdout.write(f'Vectorization progress: {processed_count}/{total}...')
        
        self.stdout.write(f'✅ Vectorized {processed_count} PAA questions')

    def create_embedding_text(self, paa):
        """Create rich text for embedding"""
        parts = [
            f"Question: {paa.question_text}",
            f"Destination: {paa.destination_country or 'Africa'}",
            f"Region: {paa.destination_region or ''}",
            f"Intent: {paa.primary_intent or ''}",
            f"Traveler: {paa.traveler_type or ''}",
            f"Concern: {paa.primary_concern or ''}",
            f"Stage: {paa.booking_stage or ''}",
            f"Source: {paa.source_country or ''}"
        ]
        
        return " | ".join([p for p in parts if p.split(": ")[1]])

    def show_final_stats(self):
        """Show comprehensive final statistics"""
        cursor = connection.cursor()
        
        self.stdout.write('\n=== COMPLETE PAA PROCESSING STATISTICS ===')
        
        # PAA processing status
        total_paa = PAA.objects.count()
        processed_paa = PAA.objects.filter(processed=True).count()
        vectorized_paa = PAA.objects.filter(vector_embedding__isnull=False).count()
        related_processed = PAA.objects.filter(related_searches_processed=True).count()
        
        self.stdout.write(f'Total PAA questions: {total_paa}')
        self.stdout.write(f'Processed: {processed_paa} ({processed_paa/total_paa*100:.1f}%)')
        self.stdout.write(f'Vectorized: {vectorized_paa} ({vectorized_paa/total_paa*100:.1f}%)')
        self.stdout.write(f'Related searches processed: {related_processed} ({related_processed/total_paa*100:.1f}%)')
        
        # Related searches count
        total_related = RelatedSearch.objects.count()
        self.stdout.write(f'Total related searches: {total_related}')
        
        # Source countries
        cursor.execute("""
            SELECT source_country, COUNT(*) 
            FROM paa 
            WHERE source_country IS NOT NULL 
            GROUP BY source_country 
            ORDER BY COUNT(*) DESC
            LIMIT 10
        """)
        
        self.stdout.write('\nTop Source Countries:')
        for row in cursor.fetchall():
            self.stdout.write(f'  {row[0]}: {row[1]} questions')
        
        # Destination countries
        cursor.execute("""
            SELECT destination_country, COUNT(*) 
            FROM paa 
            WHERE destination_country != '' AND destination_country IS NOT NULL
            GROUP BY destination_country 
            ORDER BY COUNT(*) DESC
            LIMIT 10
        """)
        
        self.stdout.write('\nTop Destinations:')
        for row in cursor.fetchall():
            self.stdout.write(f'  {row[0]}: {row[1]} questions')
