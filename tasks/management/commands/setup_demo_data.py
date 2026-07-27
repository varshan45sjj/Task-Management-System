from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from tasks.models import Category, Task, UserProfile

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

        self.stdout.write(
            self.style.SUCCESS('Demo data setup completed!')
        )
