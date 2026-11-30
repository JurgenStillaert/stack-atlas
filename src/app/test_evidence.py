from uuid import uuid4

from django.test import TestCase

from .course import course
from .evidence import skill_evidence
from .models import ExerciseRun, Learner, LessonState


class SkillEvidenceTests(TestCase):
    def setUp(self):
        self.account = Learner.objects.create_user("skill@example.test", "example password")
        self.chapters = course()["chapters"]
        self.lesson = self.chapters[0]["lessons"][0]["id"]

    def evidence(self):
        return next(row for row in skill_evidence(self.account, self.chapters) if row["lessonId"] == self.lesson)

    def record(self, mode, status, assisted=False, learner=None):
        return ExerciseRun.objects.create(
            learner=learner or self.account, lesson=self.lesson, mode=mode, status=status,
            runner_id=uuid4().hex, submitted_code="", assisted=assisted,
        )

    def test_counts_graded_attempts_and_preserves_earlier_unaided_pass(self):
        other = Learner.objects.create_user("another@example.test", "example password")
        self.record("check", "passed", learner=other)
        self.record("example", "finished")
        self.record("check", "error")
        self.assertEqual(self.evidence()["status"], "unseen")
        self.record("run", "finished")
        self.assertEqual(self.evidence()["status"], "practicing")
        self.record("check", "failed")
        self.assertEqual(self.evidence()["status"], "retry")
        self.record("check", "passed", assisted=True)
        self.assertEqual(self.evidence()["status"], "passed-helped")
        unaided = self.record("check", "passed")
        latest = self.record("check", "failed", assisted=True)
        row = self.evidence()
        self.assertEqual(row["status"], "passed-alone")
        self.assertEqual(row["checks"], 4)
        self.assertEqual(row["lastCheck"], latest.created_at)
        self.assertEqual(row["evidenceDate"], unaided.created_at)

    def test_legacy_completion_and_opened_guidance(self):
        state = LessonState.objects.create(learner=self.account, lesson=self.lesson, draft="", help_level=1)
        self.assertEqual(self.evidence()["status"], "reviewed")
        state.completed = True
        state.save()
        self.assertEqual(self.evidence()["status"], "completed")
        self.assertEqual(self.evidence()["checks"], 0)

    def test_dashboard_shows_evidence_for_its_current_learner(self):
        skills = self.client.get("/api/bootstrap").json()["progress"]["skills"]
        self.assertEqual(len(skills), sum(len(chapter["lessons"]) for chapter in self.chapters))
        self.assertEqual(skills[0]["skill"], "Inspect a chat-model response")

