from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [
        ('jobs', '0002_alter_jobposting_options_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='jobposting',
            name='location',
            field=models.CharField(blank=True, help_text='City, state or region, e.g. Atlanta, GA', max_length=255),
        ),
    ]
