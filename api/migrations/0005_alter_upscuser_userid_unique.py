import api.models
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0004_dedupe_userids_hash_passwords'),
    ]

    operations = [
        migrations.AlterField(
            model_name='upscuser',
            name='userId',
            field=models.CharField(default=api.models.generateUserId, editable=False, max_length=200, unique=True),
        ),
    ]
