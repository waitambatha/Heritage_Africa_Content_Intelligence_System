from django.db import migrations, models

class Migration(migrations.Migration):

    dependencies = [
        ('paa_processing', '0004_rename_paa_to_paa_1'),
    ]

    operations = [
        migrations.AlterField(
            model_name='paa',
            name='source_country',
            field=models.CharField(max_length=50, blank=True, null=True, help_text="Country code where this PAA question originated (US, IN, SG, etc.)"),
        ),
    ]
