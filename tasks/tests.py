import json

from django.test import TestCase
from django.urls import reverse

from .models import Task


class TaskApiTests(TestCase):
    def setUp(self):
        self.task = Task.objects.create(
            title="Original title",
            description="Original description",
            completed=False,
        )
        self.list_url = reverse("tasks_api:list")
        self.detail_url = reverse("tasks_api:detail", kwargs={"pk": self.task.pk})

    def test_list_and_detail_return_json(self):
        list_response = self.client.get(self.list_url)
        detail_response = self.client.get(self.detail_url)

        self.assertEqual(list_response.status_code, 200)
        self.assertEqual(list_response.json()[0]["title"], "Original title")
        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(detail_response.json()["description"], "Original description")

    def test_post_creates_task(self):
        response = self.client.post(
            self.list_url,
            data=json.dumps(
                {
                    "title": "New task",
                    "description": "Created through the API",
                    "completed": False,
                    "due_date": "2026-12-31",
                }
            ),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["title"], "New task")
        self.assertTrue(Task.objects.filter(title="New task").exists())

    def test_patch_updates_only_provided_fields(self):
        response = self.client.patch(
            self.detail_url,
            data=json.dumps({"completed": True}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        self.task.refresh_from_db()
        self.assertTrue(self.task.completed)
        self.assertEqual(self.task.title, "Original title")

    def test_delete_removes_task(self):
        response = self.client.delete(self.detail_url)

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Task.objects.filter(pk=self.task.pk).exists())

    def test_invalid_json_returns_bad_request(self):
        response = self.client.post(
            self.list_url,
            data="{invalid json",
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.json())


class TaskPageTests(TestCase):
    def setUp(self):
        self.task = Task.objects.create(
            title="Website task",
            description="A task visible on the website",
            completed=False,
            due_date="2026-12-31",
        )

    def test_task_list_displays_task_and_due_date(self):
        response = self.client.get(reverse("tasks:list"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Website task")
        self.assertContains(response, "Due:")
        self.assertContains(response, "Dec 31, 2026")

    def test_create_form_saves_task(self):
        response = self.client.post(
            reverse("tasks:create"),
            {
                "title": "New website task",
                "description": "Created from the page",
                "completed": "",
                "due_date": "2027-01-15",
            },
        )

        created_task = Task.objects.get(title="New website task")
        self.assertRedirects(
            response,
            reverse("tasks:detail", kwargs={"pk": created_task.pk}),
        )
        self.assertEqual(created_task.due_date.isoformat(), "2027-01-15")
