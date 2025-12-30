from django.core.management.base import BaseCommand
from django.db import connection

class Command(BaseCommand):
    help = 'Move ALL tables from public schema to heritage_africa schema'

    def handle(self, *args, **options):
        cursor = connection.cursor()
        
        self.stdout.write("🔄 Moving ALL tables to heritage_africa schema...")
        
        # 1. List all tables in public schema
        self.list_public_tables(cursor)
        
        # 2. Move all Django tables to heritage_africa
        self.move_all_tables(cursor)
        
        # 3. Verify migration
        self.verify_migration(cursor)
        
        self.stdout.write(
            self.style.SUCCESS('✅ All tables moved to heritage_africa schema!')
        )

    def list_public_tables(self, cursor):
        """List all tables currently in public schema"""
        
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_type = 'BASE TABLE'
            ORDER BY table_name
        """)
        
        public_tables = [row[0] for row in cursor.fetchall()]
        
        self.stdout.write(f"\n📋 Found {len(public_tables)} tables in public schema:")
        for table in public_tables:
            self.stdout.write(f"  - {table}")
        
        return public_tables

    def move_all_tables(self, cursor):
        """Move all tables from public to heritage_africa schema"""
        
        # Get all public tables
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_type = 'BASE TABLE'
            AND table_name NOT LIKE 'pg_%'
            AND table_name NOT LIKE 'sql_%'
        """)
        
        tables_to_move = [row[0] for row in cursor.fetchall()]
        
        self.stdout.write(f"\n🚚 Moving {len(tables_to_move)} tables...")
        
        moved_count = 0
        for table in tables_to_move:
            try:
                # Move table to heritage_africa schema
                cursor.execute(f'ALTER TABLE public."{table}" SET SCHEMA heritage_africa')
                self.stdout.write(f"✅ Moved {table}")
                moved_count += 1
                
            except Exception as e:
                self.stdout.write(f"❌ Failed to move {table}: {e}")
        
        self.stdout.write(f"\n📊 Successfully moved {moved_count} tables")

    def verify_migration(self, cursor):
        """Verify all tables are now in heritage_africa schema"""
        
        # Check public schema (should be empty)
        cursor.execute("""
            SELECT COUNT(*) 
            FROM information_schema.tables 
            WHERE table_schema = 'public' 
            AND table_type = 'BASE TABLE'
            AND table_name NOT LIKE 'pg_%'
            AND table_name NOT LIKE 'sql_%'
        """)
        
        public_count = cursor.fetchone()[0]
        
        # Check heritage_africa schema
        cursor.execute("""
            SELECT COUNT(*) 
            FROM information_schema.tables 
            WHERE table_schema = 'heritage_africa' 
            AND table_type = 'BASE TABLE'
        """)
        
        heritage_count = cursor.fetchone()[0]
        
        self.stdout.write(f"\n📊 FINAL STATUS:")
        self.stdout.write(f"  Public schema tables: {public_count}")
        self.stdout.write(f"  Heritage_africa schema tables: {heritage_count}")
        
        if public_count == 0:
            self.stdout.write("🎉 Public schema is now clean!")
        else:
            self.stdout.write("⚠️  Some tables still remain in public schema")
        
        # List heritage_africa tables
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'heritage_africa' 
            ORDER BY table_name
        """)
        
        heritage_tables = [row[0] for row in cursor.fetchall()]
        
        self.stdout.write(f"\n📋 Heritage_africa schema now contains:")
        for table in heritage_tables:
            self.stdout.write(f"  - {table}")
