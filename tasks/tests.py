from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import ProgressUpdateForm, UserRegistrationForm
from .models import Project, SchedulingConfig, Task, TaskDependency, UserProfile
from .services import SmartflowScheduler, recalculate_schedules


class SmartflowSchedulerTests(TestCase):
    def setUp(self):
        self.manager = User.objects.create_user('manager', password='pass')
        UserProfile.objects.create(user=self.manager, role='manager')
        self.worker = User.objects.create_user('worker', password='pass')
        UserProfile.objects.create(user=self.worker, role='worker', capacity=2, resource_capacity=2)
        self.config = SchedulingConfig.get_active()
        self.scheduler = SmartflowScheduler(config=self.config, now=timezone.now())

    def make_task(self, **kwargs):
        defaults = {
            'title': 'Task', 'description': 'Desc', 'created_by': self.manager,
            'assigned_to': self.worker, 'priority': 'medium', 'due_date': timezone.now() + timedelta(days=7),
        }
        defaults.update(kwargs)
        return Task.objects.create(**defaults)

    def test_priority_normalization_and_dependency_boost_are_bounded(self):
        task = self.make_task(priority='critical')
        self.assertEqual(self.scheduler.normalize_priority(task, downstream_count=10), 1.0)

    def test_deadline_urgency_overdue_and_missing_deadline(self):
        overdue = self.make_task(due_date=timezone.now() - timedelta(days=1))
        no_deadline = self.make_task(title='No deadline', due_date=None)
        self.assertEqual(self.scheduler.deadline_urgency(overdue), 1.0)
        self.assertEqual(self.scheduler.deadline_urgency(no_deadline), 0.0)

    def test_workload_and_zero_capacity(self):
        task = self.make_task()
        self.make_task(title='Second')
        active_counts = {self.worker.id: 2}
        self.assertEqual(self.scheduler.workload_balance(task, active_counts), 0.0)
        self.worker.userprofile.capacity = 0
        self.worker.userprofile.save()
        task.assigned_to.refresh_from_db()
        self.assertEqual(self.scheduler.workload_balance(task, active_counts), 0.0)

    def test_resource_availability(self):
        task = self.make_task(required_resource_units=4)
        self.assertEqual(self.scheduler.resource_availability(task), 0.5)
        task.required_resource_units = 0
        self.assertEqual(self.scheduler.resource_availability(task), 1.0)

    def test_weight_validation_rejects_zero_total(self):
        config = SchedulingConfig(
            name='Bad', priority_weight=0, deadline_weight=0,
            workload_weight=0, resource_weight=0,
        )
        with self.assertRaises(ValidationError):
            config.full_clean()

    def test_tps_action_and_tie_break(self):
        earlier = self.make_task(title='Earlier', priority='high', due_date=timezone.now() + timedelta(days=1))
        later = self.make_task(title='Later', priority='high', due_date=timezone.now() + timedelta(days=3))
        results = recalculate_schedules()
        ranks = {result.task.id: result.rank for result in results}
        self.assertLess(ranks[earlier.id], ranks[later.id])
        self.assertIn(results[0].action, ['high', 'normal', 'low'])

    def test_completed_tasks_are_excluded(self):
        self.make_task(status='completed')
        self.assertEqual(len(self.scheduler.evaluate()), 0)

    def test_dependency_blocks_and_unblocks(self):
        prereq = self.make_task(title='Prereq')
        dependent = self.make_task(title='Dependent')
        TaskDependency.objects.create(prerequisite_task=prereq, dependent_task=dependent)
        results = {result.task.id: result for result in recalculate_schedules()}
        self.assertTrue(results[dependent.id].is_blocked)
        prereq.status = 'completed'
        prereq.save()
        results = {result.task.id: result for result in recalculate_schedules()}
        self.assertFalse(results[dependent.id].is_blocked)

    def test_self_and_circular_dependency_prevention(self):
        first = self.make_task(title='First')
        second = self.make_task(title='Second')
        with self.assertRaises(ValidationError):
            TaskDependency.objects.create(prerequisite_task=first, dependent_task=first)
        TaskDependency.objects.create(prerequisite_task=first, dependent_task=second)
        with self.assertRaises(ValidationError):
            TaskDependency.objects.create(prerequisite_task=second, dependent_task=first)


class SmartflowViewAndSecurityTests(TestCase):
    def setUp(self):
        self.manager = User.objects.create_user('manager', password='pass')
        UserProfile.objects.create(user=self.manager, role='manager')
        self.worker = User.objects.create_user('worker', password='pass')
        UserProfile.objects.create(user=self.worker, role='worker')
        self.task = Task.objects.create(title='Task', description='Desc', created_by=self.manager, assigned_to=self.worker)

    def test_registration_does_not_offer_manager_role(self):
        form = UserRegistrationForm()
        choices = [choice[0] for choice in form.fields['role'].choices]
        self.assertNotIn('manager', choices)

    def test_worker_cannot_access_manager_config(self):
        self.client.login(username='worker', password='pass')
        response = self.client.get(reverse('scheduling_config'))
        self.assertEqual(response.status_code, 302)

    def test_dashboard_and_task_detail_render(self):
        self.client.login(username='manager', password='pass')
        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('task_detail', args=[self.task.id])).status_code, 200)

    def test_file_upload_restrictions(self):
        bad = SimpleUploadedFile('malware.exe', b'x')
        form = ProgressUpdateForm(data={'description': 'x', 'file_type': 'other', 'progress_percentage': 10}, files={'file': bad})
        self.assertFalse(form.is_valid())

    def test_project_model_and_dashboard_metrics(self):
        project = Project.objects.create(name='SMARTFLOW', manager=self.manager)
        self.task.project = project
        self.task.save()
        self.client.login(username='manager', password='pass')
        response = self.client.get(reverse('dashboard'))
        self.assertContains(response, 'SMARTFLOW Dashboard')
