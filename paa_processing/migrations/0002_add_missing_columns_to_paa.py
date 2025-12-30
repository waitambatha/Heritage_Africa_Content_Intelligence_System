from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('paa_processing', '0001_initial'),
    ]

    operations = [
        migrations.RunSQL(
            "ALTER TABLE paa ADD COLUMN IF NOT EXISTS source_country VARCHAR(10);",
            reverse_sql="ALTER TABLE paa DROP COLUMN IF EXISTS source_country;"
        ),
        migrations.RunSQL(
            "ALTER TABLE paa ADD COLUMN IF NOT EXISTS underlying_intent TEXT;",
            reverse_sql="ALTER TABLE paa DROP COLUMN IF EXISTS underlying_intent;"
        ),
        migrations.RunSQL(
            "ALTER TABLE paa ADD COLUMN IF NOT EXISTS related_searches_processed BOOLEAN DEFAULT FALSE;",
            reverse_sql="ALTER TABLE paa DROP COLUMN IF EXISTS related_searches_processed;"
        ),
        migrations.RunSQL(
            "ALTER TABLE paa ADD COLUMN IF NOT EXISTS source_country_code VARCHAR(10);",
            reverse_sql="ALTER TABLE paa DROP COLUMN IF EXISTS source_country_code;"
        ),
    ]
