from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("app", "0003_lesson_note")]
    operations = [
        migrations.AddField(model_name="lessonstate", name="tutor_help_seen", field=models.BooleanField(default=False)),
    ]
