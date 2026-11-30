from django.test import Client, TestCase

from .models import Learner


class NotebookTests(TestCase):
    def test_saved_note_is_private_and_conflicts_preserve_newer_work(self):
        path = "/api/notebook/support-preview"
        first = Learner.objects.create_user("first@example.test", None)
        second = Learner.objects.create_user("second@example.test", None)
        other = Client()
        for client, profile in ((self.client, first), (other, second)):
            response = client.post("/api/profile", {"profileId": profile.pk}, content_type="application/json")
            self.assertEqual(response.status_code, 200)
        def save(text, revision):
            return self.client.put(path, {"text": text, "baseRevision": revision}, content_type="application/json")
        self.assertEqual(save("Call the model after stripping the question.", 0).json()["revision"], 1)
        self.assertEqual(self.client.get("/api/notebook").json()["notes"][0]["lessonId"], "support-preview")
        self.assertEqual(other.get("/api/notebook").json()["notes"], [])
        self.assertEqual(other.get(path).json()["text"], "")
        self.assertEqual(save("A stale note", 0).status_code, 409)
        self.assertIn("stripping", self.client.get(path).json()["text"])
        self.assertEqual(save("", 1).json()["revision"], 2)
        self.assertEqual(self.client.get("/api/notebook").json()["notes"], [])
