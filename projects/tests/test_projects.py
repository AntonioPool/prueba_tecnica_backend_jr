from datetime import timedelta

from django.urls import reverse
from django.utils import timezone
from rest_framework import status
from rest_framework.test import APITestCase

from projects.models import Project, Task


class ProjectAPITests(APITestCase):
    def setUp(self):
        self.today = timezone.localdate()
        self.project = Project.objects.create(
            name= "Proyecto base prueba",
            start_date= self.today,
            end_date= self.today + timedelta(days=30)
        )
        self.list_url = reverse("project-list")
        self.detail_url = reverse("project-detail", args=[self.project.id])

    def test_create_project(self):
        payload = {
            "name": "Proyecto nuevo",
            "start_date": self.today.isoformat()
        }

        response = self.client.post(self.list_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["status"], Project.Status.PENDING)
        self.assertTrue(Project.objects.filter(name="Proyecto nuevo").exists())

    def test_create_project_without_name_returns_400(self):
        payload = {"start_date": self.today.isoformat()}

        response = self.client.post(self.list_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("name", response.data)

    def test_create_project_with_end_date_before_start_date_returns_400(self):
        payload = {
            "name": "Fechas inválidas",
            "start_date": (self.today + timedelta(days=10)).isoformat(),
            "end_date": (self.today + timedelta(days=5)).isoformat(),
        }

        response = self.client.post(self.list_url, payload, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("end_date", response.data)

    def test_list_projects(self):
        response = self.client.get(self.list_url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 1)

    def test_retrieve_nonexistent_project_returns_404(self):
        url = reverse("project-detail", args=[999999])

        response = self.client.get(url)

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_update_nonexistent_project_returns_404(self):
        url = reverse("project-detail", args=[999999])

        response = self.client.patch(url, {"name": "X"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_delete_project_also_deletes_its_tasks(self):
        Task.objects.create(
            project=self.project,
            title="Tarea",
            assignee="Ana",
            due_date=self.today + timedelta(days=5),
            priority=Task.Priority.HIGH,
        )

        response = self.client.delete(self.detail_url)

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Project.objects.filter(id=self.project.id).exists())
        self.assertEqual(Task.objects.count(), 0)