from django.db import migrations


def forwards(apps, schema_editor):
    User = apps.get_model('users', 'User')
    User.objects.filter(role='USER').update(role='STUDENT')


def backwards(apps, schema_editor):
    User = apps.get_model('users', 'User')
    User.objects.filter(role='STUDENT').update(role='USER')


class Migration(migrations.Migration):

    dependencies = [
        ('users', '0002_alter_user_role_personledger_organizergrant_and_more'),
    ]

    operations = [
        migrations.RunPython(forwards, backwards),
    ]
