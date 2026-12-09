from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from projects.models import Project, Task


class TaskAPITests(APITestCase):
    def setUp(self):
        self.today = timezone.localdate()

        self.project = Project.objects.create(
            name="Proyecto principal",
            start_date=self.today,
            end_date=self.today + timedelta(days=30),
        )
        self.other_project = Project.objects.create(
            name="Otro proyecto",
            start_date=self.today,
            end_date=self.today + timedelta(days=30),
        )

        self.high_pending = self._create_task(
            self.project, "Alta pendiente", Task.Priority.HIGH, Task.Status.PENDING
        )
        self.low_in_progress = self._create_task(
            self.project, "Baja en progreso", Task.Priority.LOW, Task.Status.IN_PROGRESS
        )
        self.other_project_task = self._create_task(
            self.other_project, "De otro proyecto", Task.Priority.HIGH, Task.Status.PENDING
        )

        self.list_url = reverse("task-list")

    def _create_task(self, project, title, priority, task_status):
        return Task.objects.create(
            project=project,
            title=title,
            assignee="Ana",
            due_date=self.today + timedelta(days=5),
            priority=priority,
            status=task_status,
        )

    def _task_payload(self, **overrides):
        payload = {
            "project": self.project.id,
            "title": "Tarea de prueba",
            "assignee": "Ana",
            "due_date": (self.today + timedelta(days=5)).isoformat(),
            "priority": "high",
        }
        payload.update(overrides)
        return payload

    def _ids(self, response):
        return {task["id"] for task in response.data}

    def test_create_task(self):
        response = self.client.post(self.list_url, self._task_payload(), format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], Task.Status.PENDING)
        self.assertTrue(Task.objects.filter(title="Tarea de prueba").exists())

    def test_create_task_without_title_returns_400(self):
        payload = self._task_payload()
        del payload["title"]

        response = self.client.post(self.list_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("title", response.data)

    def test_create_task_with_nonexistent_project_returns_400(self):
        payload = self._task_payload(project=999999)

        response = self.client.post(self.list_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("project", response.data)

    def test_create_task_with_invalid_priority_returns_400(self):
        payload = self._task_payload(priority="urgent")

        response = self.client.post(self.list_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("priority", response.data)

    def test_create_task_with_initial_status_not_pending_returns_400(self):
        payload = self._task_payload(status="completed")

        response = self.client.post(self.list_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("status", response.data)

    def test_create_task_with_due_date_after_project_end_returns_400(self):
        due_date = self.project.end_date + timedelta(days=1)
        payload = self._task_payload(due_date=due_date.isoformat())

        response = self.client.post(self.list_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("due_date", response.data)

    def test_create_task_with_due_date_in_the_past_returns_400(self):
        payload = self._task_payload(due_date=(self.today - timedelta(days=1)).isoformat())

        response = self.client.post(self.list_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("due_date", response.data)

    def test_retrieve_task(self):
        url = reverse("task-detail", args=[self.high_pending.id])

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["title"], "Alta pendiente")

    def test_retrieve_nonexistent_task_returns_404(self):
        url = reverse("task-detail", args=[999999])

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_partial_update_task_status(self):
        url = reverse("task-detail", args=[self.high_pending.id])

        response = self.client.patch(url, {"status": "completed"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.high_pending.refresh_from_db()
        self.assertEqual(self.high_pending.status, Task.Status.COMPLETED)

    def test_update_nonexistent_task_returns_404(self):
        url = reverse("task-detail", args=[999999])

        response = self.client.patch(url, {"status": "completed"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_filter_tasks_by_status(self):
        response = self.client.get(self.list_url, {"status": "pending"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self._ids(response), {self.high_pending.id, self.other_project_task.id})

    def test_filter_tasks_by_priority(self):
        response = self.client.get(self.list_url, {"priority": "low"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self._ids(response), {self.low_in_progress.id})

    def test_filter_tasks_by_project(self):
        response = self.client.get(self.list_url, {"project": self.project.id})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self._ids(response), {self.high_pending.id, self.low_in_progress.id})

    def test_combined_filters(self):
        params = {"project": self.project.id, "priority": "high", "status": "pending"}

        response = self.client.get(self.list_url, params)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self._ids(response), {self.high_pending.id})

    def test_invalid_filter_value_returns_400(self):
        response = self.client.get(self.list_url, {"status": "xyz"})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_list_tasks_of_a_project_returns_only_its_tasks(self):
        url = reverse("project-tasks", args=[self.project.id])

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self._ids(response), {self.high_pending.id, self.low_in_progress.id})

    def test_list_tasks_of_a_project_with_filter(self):
        url = reverse("project-tasks", args=[self.project.id])

        response = self.client.get(url, {"priority": "low"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(self._ids(response), {self.low_in_progress.id})

    def test_list_tasks_of_nonexistent_project_returns_404(self):
        url = reverse("project-tasks", args=[999999])

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
