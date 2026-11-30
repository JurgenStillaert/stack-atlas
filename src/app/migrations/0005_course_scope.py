from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [("app", "0004_lessonstate_tutor_help_seen")]
    operations = [
        migrations.RemoveConstraint(model_name="lessonstate", name="unique_lesson_state"),
        *[
            migrations.AddField(
                model_name=table, name="course", field=models.SlugField(default="langchain-python", max_length=100)
            )
            for table in ("lessonstate", "exerciserun", "quizattempt")
        ],
        migrations.AddField(model_name="quizattempt", name="kind", field=models.CharField(default="quiz", max_length=10)),
        migrations.AddConstraint(
            model_name="lessonstate",
            constraint=models.UniqueConstraint(fields=("learner", "course", "lesson"), name="unique_course_lesson_state"),
        ),
    ]
