from django.db import migrations, models


def set_initial_statuses(apps, schema_editor):
    Task = apps.get_model('core', 'Task')
    Task.objects.filter(end_time__isnull=True, start_time__isnull=False).update(status='active')
    Task.objects.filter(end_time__isnull=False, start_time__isnull=False).update(status='stopped')
    Task.objects.filter(start_time__isnull=True).update(status='pending')


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='task',
            name='status',
            field=models.CharField(
                choices=[
                    ('pending', 'Pending'),
                    ('active', 'Active'),
                    ('stopped', 'Stopped'),
                    ('completed', 'Completed')
                ],
                default='pending',
                max_length=20
            ),
        ),
        migrations.AlterField(
            model_name='task',
            name='duration',
            field=models.PositiveIntegerField(default=0, help_text='Duration in seconds'),
        ),
        migrations.AlterField(
            model_name='task',
            name='end_time',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name='task',
            name='start_time',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.RunPython(set_initial_statuses, reverse_code=migrations.RunPython.noop),
    ]
