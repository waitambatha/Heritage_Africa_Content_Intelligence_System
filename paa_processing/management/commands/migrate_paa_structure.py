from django.core.management.base import BaseCommand
from django.db import connection

class Command(BaseCommand):
    help = 'Migrate PAA structure to match Data-for-SEO implementation'

    def handle(self, *args, **options):
        cursor = connection.cursor()
        
        self.stdout.write('🔄 Migrating PAA structure...')
        
        # Step 1: Drop old prefixed tables
        self.drop_old_tables(cursor)
        
        # Step 2: Create new table structure
        self.create_new_tables(cursor)
        
        # Step 3: Add critical source_country column to PAA
        self.add_source_country_column(cursor)
        
        # Step 4: Create indexes
        self.create_indexes(cursor)
        
        self.stdout.write(
            self.style.SUCCESS('✅ PAA structure migration complete!')
        )

    def drop_old_tables(self, cursor):
        """Drop old prefixed tables"""
        self.stdout.write('🗑️  Dropping old prefixed tables...')
        
        old_tables = [
            'paa_processing_keyword',
            'paa_processing_paa', 
            'paa_processing_relatedsearch',
            'paa_processing_seed',
            'paa_questions'
        ]
        
        for table in old_tables:
            try:
                cursor.execute(f'DROP TABLE IF EXISTS heritage_africa.{table} CASCADE')
                self.stdout.write(f'✅ Dropped {table}')
            except Exception as e:
                self.stdout.write(f'⚠️  Could not drop {table}: {e}')

    def create_new_tables(self, cursor):
        """Create new table structure matching Data-for-SEO"""
        self.stdout.write('📋 Creating new table structure...')
        
        # Create all tables matching the original structure
        tables_sql = [
            # Seeds table
            """
            CREATE TABLE IF NOT EXISTS heritage_africa.seeds (
                id SERIAL PRIMARY KEY,
                category TEXT,
                seed TEXT UNIQUE,
                processed BOOLEAN DEFAULT FALSE
            )
            """,
            
            # Keywords table
            """
            CREATE TABLE IF NOT EXISTS heritage_africa.keywords (
                id SERIAL PRIMARY KEY,
                category TEXT,
                keyword TEXT,
                competition FLOAT,
                competition_level VARCHAR(20),
                extraction_date TIMESTAMP DEFAULT NOW(),
                cpc FLOAT,
                high_top_of_page_bid FLOAT,
                low_top_of_page_bid FLOAT,
                search_volume FLOAT
            )
            """,
            
            # Related keywords table
            """
            CREATE TABLE IF NOT EXISTS heritage_africa.relatedkeywords (
                id SERIAL PRIMARY KEY,
                keyword TEXT,
                parent_keyword INTEGER REFERENCES heritage_africa.keywords(id),
                created_at TIMESTAMP DEFAULT NOW()
            )
            """,
            
            # Monthly searches table
            """
            CREATE TABLE IF NOT EXISTS heritage_africa.monthlysearches (
                id SERIAL PRIMARY KEY,
                keyword_id INTEGER REFERENCES heritage_africa.keywords(id),
                year INTEGER,
                month INTEGER,
                search_volume FLOAT,
                created_at TIMESTAMP DEFAULT NOW()
            )
            """,
            
            # Scored seeds table
            """
            CREATE TABLE IF NOT EXISTS heritage_africa.scoredseeds (
                id SERIAL PRIMARY KEY,
                category TEXT,
                total_keywords_found INTEGER,
                score FLOAT,
                processed BOOLEAN DEFAULT FALSE,
                parent_keyword INTEGER REFERENCES heritage_africa.keywords(id) UNIQUE,
                created_at TIMESTAMP DEFAULT NOW()
            )
            """,
            
            # Category table
            """
            CREATE TABLE IF NOT EXISTS heritage_africa.category (
                id SERIAL PRIMARY KEY,
                name VARCHAR(255),
                description TEXT,
                created_at TIMESTAMP DEFAULT NOW()
            )
            """,
            
            # Content clusters table
            """
            CREATE TABLE IF NOT EXISTS heritage_africa.content_clusters (
                id SERIAL PRIMARY KEY,
                cluster_name VARCHAR(255),
                description TEXT,
                keywords TEXT[],
                created_at TIMESTAMP DEFAULT NOW()
            )
            """,
            
            # Search journey paths table
            """
            CREATE TABLE IF NOT EXISTS heritage_africa.search_journey_paths (
                id SERIAL PRIMARY KEY,
                user_session VARCHAR(255),
                search_sequence INTEGER,
                search_query TEXT,
                paa_question_id INTEGER REFERENCES heritage_africa.paa(id),
                timestamp TIMESTAMP DEFAULT NOW()
            )
            """,
            
            # Token list table
            """
            CREATE TABLE IF NOT EXISTS heritage_africa.token_list (
                id SERIAL PRIMARY KEY,
                token TEXT UNIQUE,
                frequency INTEGER DEFAULT 1,
                category VARCHAR(100),
                created_at TIMESTAMP DEFAULT NOW()
            )
            """
        ]
        
        for sql in tables_sql:
            try:
                cursor.execute(sql)
                self.stdout.write('✅ Created table')
            except Exception as e:
                self.stdout.write(f'❌ Error creating table: {e}')

    def add_source_country_column(self, cursor):
        """Add critical source_country column to PAA table"""
        self.stdout.write('🌍 Adding source_country column to PAA...')
        
        try:
            # Check if column exists
            cursor.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_schema = 'heritage_africa' 
                AND table_name = 'paa' 
                AND column_name = 'source_country'
            """)
            
            if not cursor.fetchone():
                # Add the column
                cursor.execute("""
                    ALTER TABLE heritage_africa.paa 
                    ADD COLUMN source_country VARCHAR(10)
                """)
                self.stdout.write('✅ Added source_country column')
            else:
                self.stdout.write('✅ source_country column already exists')
                
            # Add other missing columns
            missing_columns = [
                ('underlying_intent', 'TEXT'),
                ('vector_embedding', 'FLOAT[]'),
                ('duplicated_id', 'INTEGER')
            ]
            
            for col_name, col_type in missing_columns:
                cursor.execute(f"""
                    SELECT column_name 
                    FROM information_schema.columns 
                    WHERE table_schema = 'heritage_africa' 
                    AND table_name = 'paa' 
                    AND column_name = '{col_name}'
                """)
                
                if not cursor.fetchone():
                    cursor.execute(f"""
                        ALTER TABLE heritage_africa.paa 
                        ADD COLUMN {col_name} {col_type}
                    """)
                    self.stdout.write(f'✅ Added {col_name} column')
                    
        except Exception as e:
            self.stdout.write(f'❌ Error adding columns: {e}')

    def create_indexes(self, cursor):
        """Create performance indexes"""
        self.stdout.write('📊 Creating performance indexes...')
        
        indexes = [
            'CREATE INDEX IF NOT EXISTS idx_paa_source_country ON heritage_africa.paa(source_country)',
            'CREATE INDEX IF NOT EXISTS idx_paa_destination_intent ON heritage_africa.paa(destination_country, primary_intent)',
            'CREATE INDEX IF NOT EXISTS idx_paa_traveler_concerns ON heritage_africa.paa(traveler_type, primary_concern)',
            'CREATE INDEX IF NOT EXISTS idx_paa_commercial_value ON heritage_africa.paa(conversion_probability DESC, price_sensitivity)',
            'CREATE INDEX IF NOT EXISTS idx_paa_processed ON heritage_africa.paa(processed)',
        ]
        
        for index_sql in indexes:
            try:
                cursor.execute(index_sql)
                self.stdout.write('✅ Created index')
            except Exception as e:
                self.stdout.write(f'❌ Error creating index: {e}')
