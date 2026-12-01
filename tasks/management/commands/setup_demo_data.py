from datetime import timedelta

from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.utils import timezone
from tasks.models import (
    ActivityLog, Category, Notification, Project, Task, TaskDependency, UserProfile,
)
from tasks.services import recalculate_schedules

class Command(BaseCommand):
    help = 'Sets up demo data for the task management system'

    def handle(self, *args, **options):
        # Create demo categories
        categories_data = [
            {
                'name': 'Development',
                'description': 'Software development tasks',
                'color': '#007bff'
            },
            {
                'name': 'Design',
                'description': 'UI/UX design tasks',
                'color': '#28a745'
            },
            {
                'name': 'Testing',
                'description': 'Quality assurance and testing tasks',
                'color': '#ffc107'
            },
            {
                'name': 'Documentation',
                'description': 'Documentation and writing tasks',
                'color': '#6f42c1'
            },
            {
                'name': 'Research',
                'description': 'Research and analysis tasks',
                'color': '#fd7e14'
            }
        ]

        for cat_data in categories_data:
            category, created = Category.objects.get_or_create(
                name=cat_data['name'],
                defaults={
                    'description': cat_data['description'],
                    'color': cat_data['color']
                }
            )
            if created:
                self.stdout.write(
                    self.style.SUCCESS(f'Created category: {category.name}')
                )
            else:
                self.stdout.write(
                    self.style.WARNING(f'Category already exists: {category.name}')
                )

        # Create demo coder user
        try:
            coder_user = User.objects.get(username='coder1')
        except User.DoesNotExist:
            coder_user = User.objects.create_user(
                username='coder1',
                email='coder1@example.com',
                password='coder123',
                first_name='John',
                last_name='Developer'
            )
            UserProfile.objects.create(user=coder_user, role='coder')
            self.stdout.write(
                self.style.SUCCESS('Created demo coder user: coder1 / coder123')
            )

        # Ensure the coder and any worker profiles have usable capacities
        for profile in UserProfile.objects.all():
            if profile.capacity == 5 and profile.resource_capacity == 5:
                profile.capacity = 4
                profile.resource_capacity = 6
                profile.save()

        # Create a demo project and attach existing tasks that have none
        manager = User.objects.filter(userprofile__role='manager').first()
        project, project_created = Project.objects.get_or_create(
            name='SMARTFLOW Rollout',
            defaults={
                'description': 'Demo project showcasing SMARTFLOW scheduling, dependencies, and workload balancing.',
                'manager': manager,
            },
        )
        if project_created:
            self.stdout.write(self.style.SUCCESS(f'Created project: {project.name}'))

        for task in Task.objects.filter(project__isnull=True):
            task.project = project
            task.save()

        # Create demo tasks with dependencies, deadlines, and resources
        development = Category.objects.filter(name='Development').first()
        testing = Category.objects.filter(name='Testing').first()
        demo_tasks = [
            {'title': 'Design SMARTFLOW data model', 'priority': 'high', 'days': 3, 'status': 'in_progress', 'progress': 60},
            {'title': 'Implement scheduling service', 'priority': 'critical', 'days': 2, 'status': 'in_progress', 'progress': 40},
            {'title': 'Wire dashboard to scheduler', 'priority': 'medium', 'days': 9, 'status': 'pending', 'progress': 0},
            {'title': 'Validate scheduling on sample data', 'priority': 'high', 'days': -1, 'status': 'pending', 'progress': 0},
        ]
        created_tasks = {}
        for index, data in enumerate(demo_tasks):
            task, created = Task.objects.get_or_create(
                title=data['title'],
                defaults={
                    'description': f"Demo SMARTFLOW task: {data['title']}",
                    'project': project,
                    'category': development if index < 2 else testing,
                    'assigned_to': coder_user,
                    'created_by': manager or coder_user,
                    'status': data['status'],
                    'priority': data['priority'],
                    'progress_percentage': data['progress'],
                    'due_date': timezone.now() + timedelta(days=data['days']),
                    'estimated_effort': 2 + index,
                    'required_resource_units': 1 + (index % 3),
                },
            )
            created_tasks[data['title']] = task
            if created:
                self.stdout.write(self.style.SUCCESS(f'Created demo task: {task.title}'))

        # Create demo dependencies: model -> service -> dashboard, and validation blocked last
        dependency_pairs = [
            ('Design SMARTFLOW data model', 'Implement scheduling service'),
            ('Implement scheduling service', 'Wire dashboard to scheduler'),
            ('Validate scheduling on sample data', 'Wire dashboard to scheduler'),
        ]
        for prereq_title, dependent_title in dependency_pairs:
            prereq = created_tasks.get(prereq_title)
            dependent = created_tasks.get(dependent_title)
            if prereq and dependent:
                TaskDependency.objects.get_or_create(prerequisite_task=prereq, dependent_task=dependent)

        # Seed an activity log and a notification so the dashboard panels render real data
        sample_task = created_tasks.get('Implement scheduling service')
        if sample_task:
            ActivityLog.objects.get_or_create(
                user=manager or coder_user,
                task=sample_task,
                action='scheduling_recalculated',
                defaults={'details': 'SMARTFLOW ranking recalculated for demo data'},
            )
            if coder_user:
                Notification.objects.get_or_create(
                    recipient=coder_user,
                    task=sample_task,
                    message=f'Tasks were ranked by SMARTFLOW: {sample_task.title}',
                    defaults={'notification_type': 'schedule'},
                )

        recalculate_schedules()

        self.stdout.write(
            self.style.SUCCESS('Demo data setup completed!')
        )
