from django.contrib.auth.base_user import AbstractBaseUser, BaseUserManager
from django.db import models
from django.utils import timezone


class LearnerManager(BaseUserManager):
    def create_user(self, email, password):
        learner = self.model(email=email.strip().lower())
        learner.set_password(password)
        learner.save(using=self._db)
        return learner


class Learner(AbstractBaseUser):
    email = models.EmailField(unique=True)
    USERNAME_FIELD = "email"
    objects = LearnerManager()


class LessonState(models.Model):
    learner = models.ForeignKey(Learner, on_delete=models.CASCADE)
    course = models.SlugField(max_length=100, default="langchain-python")
    lesson = models.SlugField(max_length=100)
    draft = models.TextField()
    revision = models.PositiveIntegerField(default=0)
    help_level = models.PositiveSmallIntegerField(default=0)
    solution_seen = models.BooleanField(default=False)
    tutor_help_seen = models.BooleanField(default=False)
    completed = models.BooleanField(default=False)
    opened_at = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["learner", "course", "lesson"], name="unique_course_lesson_state")]


class ExerciseRun(models.Model):
    learner = models.ForeignKey(Learner, on_delete=models.CASCADE)
    course = models.SlugField(max_length=100, default="langchain-python")
    lesson = models.SlugField(max_length=100)
    runner_id = models.CharField(max_length=100, unique=True)
    mode = models.CharField(max_length=10)
    status = models.CharField(max_length=10, default="running")
    output = models.TextField(default="")
    case_results = models.JSONField(default=list)
    submitted_code = models.TextField()
    assisted = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)


class QuizAttempt(models.Model):
    learner = models.ForeignKey(Learner, on_delete=models.CASCADE)
    course = models.SlugField(max_length=100, default="langchain-python")
    kind = models.CharField(max_length=10, default="quiz")
    chapter = models.SlugField(max_length=100)
    score = models.PositiveSmallIntegerField()
    passed = models.BooleanField()
    answers = models.JSONField()
    created_at = models.DateTimeField(default=timezone.now)


class LessonNote(models.Model):
    learner = models.ForeignKey(Learner, on_delete=models.CASCADE)
    course = models.SlugField(max_length=100)
    lesson = models.SlugField(max_length=100)
    text = models.TextField()
    revision = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["learner", "course", "lesson"], name="unique_lesson_note")]
