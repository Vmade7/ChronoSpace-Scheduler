import secrets

from django.db import migrations


def populate_share_codes(apps, schema_editor):
    Activity = apps.get_model('activities', 'Activity')
    for activity in Activity.objects.filter(share_code__isnull=True):
        while True:
            code = secrets.token_urlsafe(9).replace('-', '').replace('_', '')[:12]
            if not Activity.objects.filter(share_code=code).exists():
                Activity.objects.filter(pk=activity.pk).update(share_code=code)
                break


class Migration(migrations.Migration):
    dependencies = [
        ('activities', '0008_activity_registration_deadline_and_more'),
    ]

    operations = [
        migrations.RunPython(populate_share_codes, migrations.RunPython.noop),
    ]
