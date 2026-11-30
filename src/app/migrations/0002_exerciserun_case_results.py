from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("app", "0001_initial")]
    operations = [
        migrations.AddField(model_name="exerciserun", name="case_results",
                            field=models.JSONField(default=list)),
    ]
