from django.core.management.base import BaseCommand
from django.db import connection

class Command(BaseCommand):
    help = 'Fix PAA schema issues'

    def handle(self, *args, **options):
        cursor = connection.cursor()
        
        self.stdout.write('🔧 Fixing PAA schema issues...')
        
        # 1. Add related_searches_processed column
        try:
            cursor.execute("""
                ALTER TABLE heritage_africa.paa 
                ADD COLUMN IF NOT EXISTS related_searches_processed BOOLEAN DEFAULT FALSE
            """)
            self.stdout.write('✅ Added related_searches_processed column')
        except Exception as e:
            self.stdout.write(f'⚠️  related_searches_processed: {e}')
        
        # 2. Add source_country_code column and rename source_country
        try:
            cursor.execute("""
                ALTER TABLE heritage_africa.paa 
                ADD COLUMN IF NOT EXISTS source_country_code VARCHAR(10)
            """)
            
            # Copy existing source_country to source_country_code
            cursor.execute("""
                UPDATE heritage_africa.paa 
                SET source_country_code = source_country 
                WHERE source_country_code IS NULL
            """)
            
            self.stdout.write('✅ Added source_country_code column')
        except Exception as e:
            self.stdout.write(f'⚠️  source_country_code: {e}')
        
        # 3. Extend source_country column length first, then update with country names
        try:
            cursor.execute("""
                ALTER TABLE heritage_africa.paa 
                ALTER COLUMN source_country TYPE VARCHAR(100)
            """)
            self.stdout.write('✅ Extended source_country column length')
        except Exception as e:
            self.stdout.write(f'⚠️  source_country extension: {e}')
        
        # Now update source_country with actual country names
        country_mapping = {
            '2840': 'United States', '2826': 'United Kingdom', '2124': 'Canada',
            '2036': 'Australia', '2356': 'India', '2702': 'Singapore',
            '2784': 'UAE', '2608': 'Philippines', '2458': 'Malaysia',
            '2344': 'Hong Kong', '2360': 'Indonesia', '2682': 'Saudi Arabia',
            '2634': 'Qatar', '2414': 'Kuwait', '2528': 'Netherlands',
            '2752': 'Sweden', '2578': 'Norway', '2208': 'Denmark',
            '2276': 'Germany', '2056': 'Belgium', '2756': 'Switzerland',
            '2040': 'Austria', '2246': 'Finland', '2710': 'South Africa',
            '2566': 'Nigeria', '2404': 'Kenya', '2288': 'Ghana',
            '2834': 'Tanzania', '2388': 'Jamaica', '1780': 'Trinidad and Tobago',
            '2052': 'Barbados', '2376': 'Israel', '2196': 'Cyprus',
            '2372': 'Ireland', '2554': 'New Zealand', '2470': 'Malta'
        }
        
        for code, name in country_mapping.items():
            cursor.execute("""
                UPDATE heritage_africa.paa 
                SET source_country = %s 
                WHERE source_country_code = %s
            """, [name, code])
        
        self.stdout.write('✅ Updated source_country with country names')
        
        # 4. Remove duplicate embedding column (keep vector_embedding, remove embedding_vector)
        try:
            cursor.execute("""
                ALTER TABLE heritage_africa.paa 
                DROP COLUMN IF EXISTS embedding_vector
            """)
            self.stdout.write('✅ Removed duplicate embedding_vector column')
        except Exception as e:
            self.stdout.write(f'⚠️  embedding_vector: {e}')
        
        # 5. Fix varchar length issues for failed records
        try:
            cursor.execute("""
                ALTER TABLE heritage_africa.paa 
                ALTER COLUMN primary_intent TYPE VARCHAR(100)
            """)
            self.stdout.write('✅ Extended primary_intent column length')
        except Exception as e:
            self.stdout.write(f'⚠️  primary_intent: {e}')
        
        self.stdout.write(
            self.style.SUCCESS('✅ Schema fixes complete!')
        )
