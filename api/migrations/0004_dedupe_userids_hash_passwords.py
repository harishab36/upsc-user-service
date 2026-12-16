import uuid

from django.contrib.auth.hashers import identify_hasher, make_password
from django.db import migrations


def _new_user_id(taken):
    while True:
        candidate = f"USER-{uuid.uuid4().hex[:12].upper()}"
        if candidate not in taken:
            return candidate


def forwards(apps, schema_editor):
    UpscUser = apps.get_model('api', 'UpscUser')
    seen = set(UpscUser.objects.values_list('userId', flat=True))
    kept = set()
    for user in UpscUser.objects.order_by('id'):
        changed = []

        # Keep the first holder of each userId; reassign later duplicates.
        if user.userId in kept:
            user.userId = _new_user_id(seen)
            seen.add(user.userId)
            changed.append('userId')
        kept.add(user.userId)

        # Hash any password that is not already a recognised Django hash.
        try:
            identify_hasher(user.password)
        except ValueError:
            user.password = make_password(user.password)
            changed.append('password')

        if changed:
            user.save(update_fields=changed)


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0003_upscuser_timestamps'),
    ]

    operations = [
        # Not reversible for passwords (hashes can't be undone); reverse is a no-op.
        migrations.RunPython(forwards, migrations.RunPython.noop),
    ]
