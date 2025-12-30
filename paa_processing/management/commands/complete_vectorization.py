from django.core.management.base import BaseCommand
from django.db import connection
from paa_processing.models import PAA
import openai
import os
import weaviate
import json
from dotenv import load_dotenv

class Command(BaseCommand):
    help = 'Complete vectorization of ALL PAA questions and push to Weaviate'

    def add_arguments(self, parser):
        parser.add_argument('--batch-size', type=int, default=10)
        parser.add_argument('--skip-weaviate', action='store_true')

    def handle(self, *args, **options):
        # Load environment variables
        load_dotenv()
        
        self.stdout.write('🚀 Complete vectorization and Weaviate sync...')
        
        # Step 1: Vectorize all remaining PAA questions
        self.vectorize_all_paa(options['batch_size'])
        
        # Step 2: Push to Weaviate
        if not options['skip_weaviate']:
            self.push_to_weaviate(options['batch_size'])
        
        # Step 3: Show final statistics
        self.show_final_stats()
        
        self.stdout.write(self.style.SUCCESS('✅ Complete vectorization finished!'))

    def vectorize_all_paa(self, batch_size):
        """Vectorize ALL PAA questions that don't have embeddings"""
        self.stdout.write('🧠 Vectorizing remaining PAA questions...')
        
        # Get PAA questions without embeddings
        unvectorized_paa = PAA.objects.filter(vector_embedding__isnull=True)
        total = unvectorized_paa.count()
        
        if total == 0:
            self.stdout.write('✅ All PAA questions already vectorized')
            return
        
        # Setup OpenAI
        openai.api_key = os.getenv('OPENAI_APIKEY')
        if not openai.api_key:
            self.stdout.write('❌ OPENAI_APIKEY not found')
            return
        
        self.stdout.write(f'Vectorizing {total} remaining PAA questions...')
        
        processed_count = 0
        failed_count = 0
        
        for i in range(0, total, batch_size):
            batch = list(unvectorized_paa[i:i + batch_size])
            
            for paa in batch:
                try:
                    # Create rich text for embedding
                    embedding_text = self.create_embedding_text(paa)
                    
                    # Get embedding from OpenAI
                    response = openai.embeddings.create(
                        model="text-embedding-3-small",
                        input=embedding_text
                    )
                    
                    # Extract and save embedding
                    embedding_vector = response.data[0].embedding
                    paa.vector_embedding = embedding_vector
                    paa.save()
                    
                    processed_count += 1
                    self.stdout.write(f'✅ Vectorized: {paa.question_text[:50]}...')
                    
                except Exception as e:
                    self.stdout.write(f'❌ Vectorization failed for PAA {paa.id}: {e}')
                    failed_count += 1
            
            self.stdout.write(f'Progress: {processed_count} vectorized, {failed_count} failed...')
        
        self.stdout.write(f'✅ Vectorization complete: {processed_count} success, {failed_count} failed')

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

    def push_to_weaviate(self, batch_size):
        """Push all vectorized PAA questions to Weaviate"""
        self.stdout.write('🔗 Pushing PAA questions to Weaviate...')
        
        # Setup Weaviate client
        try:
            weaviate_url = os.getenv('WEAVIATE_URL', 'http://localhost:8080')
            weaviate_api_key = os.getenv('WEAVIATE_API_KEY')
            
            if weaviate_api_key:
                client = weaviate.Client(
                    url=weaviate_url,
                    auth_client_secret=weaviate.AuthApiKey(api_key=weaviate_api_key)
                )
            else:
                client = weaviate.Client(url=weaviate_url)
            
            self.stdout.write(f'✅ Connected to Weaviate at {weaviate_url}')
            
        except Exception as e:
            self.stdout.write(f'❌ Failed to connect to Weaviate: {e}')
            return
        
        # Create schema if it doesn't exist
        self.create_weaviate_schema(client)
        
        # Get all vectorized PAA questions
        vectorized_paa = PAA.objects.filter(vector_embedding__isnull=False)
        total = vectorized_paa.count()
        
        self.stdout.write(f'Pushing {total} vectorized PAA questions to Weaviate...')
        
        pushed_count = 0
        failed_count = 0
        
        for i in range(0, total, batch_size):
            batch = list(vectorized_paa[i:i + batch_size])
            
            for paa in batch:
                try:
                    # Create Weaviate object
                    weaviate_object = {
                        "question_text": paa.question_text,
                        "destination_country": paa.destination_country or "",
                        "destination_region": paa.destination_region or "",
                        "primary_intent": paa.primary_intent or "",
                        "traveler_type": paa.traveler_type or "",
                        "primary_concern": paa.primary_concern or "",
                        "booking_stage": paa.booking_stage or "",
                        "source_country": paa.source_country or "",
                        "source_country_code": paa.source_country_code or "",
                        "conversion_probability": float(paa.conversion_probability or 0),
                        "confidence_score": float(paa.confidence_score or 0),
                        "paa_id": paa.id
                    }
                    
                    # Push to Weaviate with vector
                    client.data_object.create(
                        data_object=weaviate_object,
                        class_name="PAAQuestion",
                        vector=paa.vector_embedding
                    )
                    
                    pushed_count += 1
                    self.stdout.write(f'✅ Pushed to Weaviate: {paa.question_text[:50]}...')
                    
                except Exception as e:
                    self.stdout.write(f'❌ Weaviate push failed for PAA {paa.id}: {e}')
                    failed_count += 1
            
            self.stdout.write(f'Weaviate progress: {pushed_count} pushed, {failed_count} failed...')
        
        self.stdout.write(f'✅ Weaviate sync complete: {pushed_count} success, {failed_count} failed')

    def create_weaviate_schema(self, client):
        """Create Weaviate schema for PAA questions"""
        
        schema = {
            "class": "PAAQuestion",
            "description": "Heritage Africa PAA Questions",
            "vectorizer": "none",  # We provide our own vectors
            "properties": [
                {
                    "name": "question_text",
                    "dataType": ["text"],
                    "description": "The PAA question text"
                },
                {
                    "name": "destination_country",
                    "dataType": ["string"],
                    "description": "Destination country"
                },
                {
                    "name": "destination_region",
                    "dataType": ["string"],
                    "description": "Heritage Africa region"
                },
                {
                    "name": "primary_intent",
                    "dataType": ["string"],
                    "description": "Primary travel intent"
                },
                {
                    "name": "traveler_type",
                    "dataType": ["string"],
                    "description": "Type of traveler"
                },
                {
                    "name": "primary_concern",
                    "dataType": ["string"],
                    "description": "Main concern or focus"
                },
                {
                    "name": "booking_stage",
                    "dataType": ["string"],
                    "description": "Journey stage"
                },
                {
                    "name": "source_country",
                    "dataType": ["string"],
                    "description": "Country where question originated"
                },
                {
                    "name": "source_country_code",
                    "dataType": ["string"],
                    "description": "Source country code"
                },
                {
                    "name": "conversion_probability",
                    "dataType": ["number"],
                    "description": "Conversion probability score"
                },
                {
                    "name": "confidence_score",
                    "dataType": ["number"],
                    "description": "Analysis confidence score"
                },
                {
                    "name": "paa_id",
                    "dataType": ["int"],
                    "description": "Original PAA ID"
                }
            ]
        }
        
        try:
            # Check if class exists
            existing_schema = client.schema.get()
            class_exists = any(cls["class"] == "PAAQuestion" for cls in existing_schema.get("classes", []))
            
            if not class_exists:
                client.schema.create_class(schema)
                self.stdout.write('✅ Created Weaviate schema for PAAQuestion')
            else:
                self.stdout.write('✅ Weaviate schema already exists')
                
        except Exception as e:
            self.stdout.write(f'❌ Schema creation failed: {e}')

    def show_final_stats(self):
        """Show final vectorization statistics"""
        cursor = connection.cursor()
        
        self.stdout.write('\n=== FINAL VECTORIZATION STATISTICS ===')
        
        # Vectorization status
        total_paa = PAA.objects.count()
        vectorized_paa = PAA.objects.filter(vector_embedding__isnull=False).count()
        
        self.stdout.write(f'Total PAA questions: {total_paa}')
        self.stdout.write(f'Vectorized: {vectorized_paa} ({vectorized_paa/total_paa*100:.1f}%)')
        self.stdout.write(f'Remaining: {total_paa - vectorized_paa}')
        
        # Sample vectorized question
        sample = PAA.objects.filter(vector_embedding__isnull=False).first()
        if sample:
            vector_length = len(sample.vector_embedding) if sample.vector_embedding else 0
            self.stdout.write(f'Sample vector length: {vector_length} dimensions')
        
        self.stdout.write('\n🎉 All PAA questions ready for semantic search!')
