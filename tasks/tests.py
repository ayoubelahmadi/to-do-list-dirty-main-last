import json
from django.test import TestCase
from django.urls import reverse
from tasks.models import Task
from pathlib import Path
from tasks.utils import import_tasks_from_dataset


class TestTaskViews(TestCase):
    def setUp(self):
        self.task = Task.objects.create(
            title="Test task",
            complete=False,
        )

    def test_home_page_post_creates_task(self):
        url = reverse("list")
        payload = {
            "title": "Created via POST"
        }

        response = self.client.post(url, data=payload)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/")

        self.assertTrue(Task.objects.filter(title="Created via POST").exists())

    def test_home_page_post_invalid_does_not_create_task(self):
        url = reverse("list")
        initial_count = Task.objects.count()

        payload = { "title": "" }

        response = self.client.post(url, data=payload)

        self.assertEqual(response.status_code, 302)

        self.assertEqual(Task.objects.count(), initial_count)

    def test_home_page_get(self):
        url = reverse("list")
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tasks/list.html")
        self.assertIn("tasks", response.context)
        self.assertIn("form", response.context)
        self.assertIn("app_version", response.context)

    def test_update_task_get(self):
        url = reverse("update_task", args=[self.task.id])
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tasks/update_task.html")
        self.assertIn("form", response.context)

    def test_update_task_post_valid(self):
        url = reverse("update_task", args=[self.task.id])
        payload = {
            "title": "Updated title",
            "complete": True,
        }

        response = self.client.post(url, data=payload)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/")

        self.task.refresh_from_db()
        self.assertEqual(self.task.title, "Updated title")
        self.assertTrue(self.task.complete)

    def test_update_task_post_invalid(self):
        url = reverse("update_task", args=[self.task.id])
        old_title = self.task.title

        payload = {
            "title": "",
            "complete": False,
        }

        response = self.client.post(url, data=payload)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tasks/update_task.html")

        self.task.refresh_from_db()
        self.assertEqual(self.task.title, old_title)


    def test_delete_task_get(self):
        url = reverse("delete", args=[self.task.id])
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tasks/delete.html")
        self.assertIn("item", response.context)

    def test_delete_task_post(self):
        url = reverse("delete", args=[self.task.id])
        response = self.client.post(url)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/")

        self.assertFalse(Task.objects.filter(id=self.task.id).exists())

    def test_create_priority_task_via_post(self):
        """
        TC018 - Création d'une tâche prioritaire via POST.
        Une tâche créée avec la case 'prioritaire' cochée doit avoir priority=True.
        """
        url = reverse("list")
        payload = {"title": "Important task", "priority": "on"}

        response = self.client.post(url, data=payload)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/")

        task = Task.objects.get(title="Important task")
        self.assertTrue(
            getattr(task, "priority", False),
            "La tâche créée devrait être marquée prioritaire (priority=True).",
        )

    def test_update_task_can_set_priority(self):
        """
        TC019 - Mise à jour d'une tâche pour la rendre prioritaire.
        """
        url = reverse("update_task", args=[self.task.id])
        payload = {
            "title": "Test task",
            "complete": False,
            "priority": "on",
        }

        response = self.client.post(url, data=payload)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response["Location"], "/")

        self.task.refresh_from_db()
        self.assertTrue(
            getattr(self.task, "priority", False),
            "Après mise à jour, la tâche devrait être prioritaire.",
        )

    def test_home_page_orders_priority_tasks_first(self):
        """
        TC020 - Les tâches prioritaires doivent apparaître en haut de la liste.
        On crée :
        - une tâche normale "Normal task"
        - une tâche prioritaire "Important task"
        et on vérifie que "Important task" apparaît avant dans le HTML.
        """
        # On réutilise la tâche créée en setUp comme "Normal task"
        self.task.title = "Normal task"
        self.task.complete = False
        if hasattr(self.task, "priority"):
            self.task.priority = False
        self.task.save()

        # Tâche prioritaire
        important = Task.objects.create(
            title="Important task",
            complete=False,
        )
        if hasattr(important, "priority"):
            important.priority = True
            important.save()

        url = reverse("list")
        response = self.client.get(url)

        self.assertEqual(response.status_code, 200)
        html = response.content.decode("utf-8")

        pos_important = html.find("Important task")
        pos_normal = html.find("Normal task")

        self.assertNotEqual(pos_important, -1, "La tâche importante doit être affichée.")
        self.assertNotEqual(pos_normal, -1, "La tâche normale doit être affichée.")
        self.assertLess(
            pos_important,
            pos_normal,
            "La tâche prioritaire devrait apparaître avant la tâche normale dans le HTML.",
        )

class TestDatasetImport(TestCase):
    def test_import_tasks_from_dataset_populates_db(self):
        self.assertEqual(Task.objects.count(), 0)

        import_tasks_from_dataset()

        dataset_path = Path(__file__).resolve().parent / "dataset.json"
        with dataset_path.open(encoding="utf-8") as f:
            data = json.load(f)

        expected_titles = {item["title"] for item in data}
        titles_in_db = set(Task.objects.values_list("title", flat=True))

        self.assertTrue(
            expected_titles.issubset(titles_in_db),
            msg=f"Les attendus {expected_titles} nesont pas tous base {titles_in_db}",
        )
