from django.core.management.base import BaseCommand
from django.db import connection

class Command(BaseCommand):
    help = 'Setup heritage_africa schema and move tables'

    def handle(self, *args, **options):
        cursor = connection.cursor()
        
        self.stdout.write("🏗️  Setting up heritage_africa schema...")
        
        # Create heritage_africa schema
        cursor.execute("CREATE SCHEMA IF NOT EXISTS heritage_africa")
        
        # Move existing tables to heritage_africa schema
        tables_to_move = [
            'paa_processing_paa',
            'paa_processing_relatedsearch', 
            'paa_processing_seed',
            'paa_processing_keyword',
            'paa_processing_facebookcomment',
            'autocomplete_autocompletesuggestion',
            'autocomplete_intentcluster'
        ]
        
        for table in tables_to_move:
            try:
                # Check if table exists in public schema
                cursor.execute(f"""
                    SELECT EXISTS (
                        SELECT FROM information_schema.tables 
                        WHERE table_schema = 'public' 
                        AND table_name = '{table}'
                    )
                """)
                
                if cursor.fetchone()[0]:
                    # Move table to heritage_africa schema
                    cursor.execute(f"ALTER TABLE public.{table} SET SCHEMA heritage_africa")
                    self.stdout.write(f"✅ Moved {table} to heritage_africa schema")
                else:
                    self.stdout.write(f"⚠️  Table {table} not found in public schema")
                    
            except Exception as e:
                self.stdout.write(f"❌ Error moving {table}: {e}")
        
        # Create additional tables from Data-for-SEO project
        self.create_missing_tables(cursor)
        
        self.stdout.write(
            self.style.SUCCESS('🎉 Heritage Africa schema setup complete!')
        )

    def create_missing_tables(self, cursor):
        """Create missing tables from the original Data-for-SEO project"""
        
        self.stdout.write("📋 Creating missing tables...")
        
        # Create related_searches table (if not exists)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS heritage_africa.related_searches (
                id SERIAL PRIMARY KEY,
                paa_id INTEGER REFERENCES heritage_africa.paa_processing_paa(id),
                search_text TEXT NOT NULL,
                relevance_score FLOAT DEFAULT 0.0,
                search_volume INTEGER,
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        
        # Create content_clusters table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS heritage_africa.content_clusters (
                id SERIAL PRIMARY KEY,
                cluster_name VARCHAR(255) NOT NULL,
                description TEXT,
                keywords TEXT[],
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        
        # Create countries table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS heritage_africa.countries (
                id SERIAL PRIMARY KEY,
                country_code VARCHAR(3) NOT NULL UNIQUE,
                country_name VARCHAR(100) NOT NULL,
                region VARCHAR(100),
                is_active BOOLEAN DEFAULT TRUE,
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        
        # Create search_journey_paths table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS heritage_africa.search_journey_paths (
                id SERIAL PRIMARY KEY,
                user_session VARCHAR(255),
                search_sequence INTEGER,
                search_query TEXT,
                paa_question_id INTEGER REFERENCES heritage_africa.paa_processing_paa(id),
                timestamp TIMESTAMP DEFAULT NOW()
            )
        """)
        
        # Create token_list table
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS heritage_africa.token_list (
                id SERIAL PRIMARY KEY,
                token TEXT NOT NULL UNIQUE,
                frequency INTEGER DEFAULT 1,
                category VARCHAR(100),
                created_at TIMESTAMP DEFAULT NOW()
            )
        """)
        
        # Insert sample countries data
        cursor.execute("""
            INSERT INTO heritage_africa.countries (country_code, country_name, region) VALUES
            ('GH', 'Ghana', 'West Africa'),
            ('KE', 'Kenya', 'East Africa'),
            ('TZ', 'Tanzania', 'East Africa'),
            ('ZA', 'South Africa', 'Southern Africa'),
            ('BW', 'Botswana', 'Southern Africa'),
            ('RW', 'Rwanda', 'East Africa'),
            ('UG', 'Uganda', 'East Africa'),
            ('SN', 'Senegal', 'West Africa'),
            ('NG', 'Nigeria', 'West Africa'),
            ('MA', 'Morocco', 'North Africa'),
            ('EG', 'Egypt', 'North Africa')
            ON CONFLICT (country_code) DO NOTHING
        """)
        
        self.stdout.write("✅ Created missing tables and sample data")
