import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0002_alter_upscuser_username'),
    ]

    operations = [
        migrations.AddField(
            model_name='upscuser',
            name='createdAt',
            field=models.DateTimeField(auto_now_add=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='upscuser',
            name='updatedAt',
            field=models.DateTimeField(auto_now=True),
        ),
    ]
