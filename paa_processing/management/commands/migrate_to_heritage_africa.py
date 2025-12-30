from django.core.management.base import BaseCommand
from django.db import connection

class Command(BaseCommand):
    help = 'Migrate current PAA data to existing heritage_africa schema'

    def handle(self, *args, **options):
        cursor = connection.cursor()
        
        self.stdout.write("🔄 Migrating to heritage_africa schema...")
        
        # 1. Migrate PAA data from public to heritage_africa
        self.migrate_paa_data(cursor)
        
        # 2. Check what we have in heritage_africa now
        self.show_migration_results(cursor)
        
        self.stdout.write(
            self.style.SUCCESS('✅ Migration to heritage_africa schema complete!')
        )

    def migrate_paa_data(self, cursor):
        """Migrate PAA data from public schema to heritage_africa"""
        
        self.stdout.write("📋 Migrating PAA questions...")
        
        # Check if we have PAA data in public schema
        cursor.execute("SELECT COUNT(*) FROM public.paa_processing_paa WHERE processed = true")
        public_paa_count = cursor.fetchone()[0]
        
        if public_paa_count > 0:
            self.stdout.write(f"Found {public_paa_count} processed PAA questions in public schema")
            
            # Insert processed PAA questions into heritage_africa.paa
            cursor.execute("""
                INSERT INTO heritage_africa.paa (
                    question_text, question_hash, destination_country, destination_region,
                    traveler_type, primary_intent, booking_stage, primary_concern,
                    conversion_probability, processing_date, confidence_score, processed
                )
                SELECT 
                    question_text,
                    question_hash,
                    destination_country,
                    destination_region,
                    traveler_type,
                    primary_intent,
                    booking_stage,
                    primary_concern,
                    conversion_probability,
                    processing_date,
                    confidence_score,
                    processed
                FROM public.paa_processing_paa 
                WHERE processed = true
                ON CONFLICT (question_text) DO NOTHING
            """)
            
            migrated_count = cursor.rowcount
            self.stdout.write(f"✅ Migrated {migrated_count} PAA questions")
        else:
            self.stdout.write("No processed PAA data found in public schema")

    def show_migration_results(self, cursor):
        """Show final state of heritage_africa schema"""
        
        self.stdout.write("\n=== HERITAGE_AFRICA SCHEMA STATUS ===")
        
        # PAA count
        cursor.execute("SELECT COUNT(*) FROM heritage_africa.paa")
        paa_count = cursor.fetchone()[0]
        
        # Related searches count
        cursor.execute("SELECT COUNT(*) FROM heritage_africa.related_searches")
        rs_count = cursor.fetchone()[0]
        
        # Seeds count
        cursor.execute("SELECT COUNT(*) FROM heritage_africa.seeds")
        seeds_count = cursor.fetchone()[0]
        
        self.stdout.write(f"PAA Questions: {paa_count}")
        self.stdout.write(f"Related Searches: {rs_count}")
        self.stdout.write(f"Seeds: {seeds_count}")
        
        # Show sample PAA data
        if paa_count > 0:
            cursor.execute("""
                SELECT question_text, destination_country, primary_intent 
                FROM heritage_africa.paa 
                LIMIT 3
            """)
            
            self.stdout.write("\nSample PAA Questions:")
            for row in cursor.fetchall():
                self.stdout.write(f"  - {row[0][:60]}... ({row[1]}, {row[2]})")
        
        # Show sample related searches
        if rs_count > 0:
            cursor.execute("""
                SELECT search_text, primary_interpretation, journey_stage 
                FROM heritage_africa.related_searches 
                WHERE processing_status = 'completed'
                LIMIT 3
            """)
            
            self.stdout.write("\nSample Related Searches:")
            for row in cursor.fetchall():
                self.stdout.write(f"  - {row[0][:50]}... ({row[1]}, {row[2]})")
