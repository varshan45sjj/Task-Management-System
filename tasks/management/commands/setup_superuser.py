from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from tasks.models import UserProfile

class Command(BaseCommand):
    help = 'Sets up the superuser with a profile'

    def handle(self, *args, **options):
        # Set password for admin user
        try:
            admin_user = User.objects.get(username='admin')
            admin_user.set_password('admin123')
            admin_user.save()
            
            # Create or update user profile
            profile, created = UserProfile.objects.get_or_create(
                user=admin_user,
                defaults={'role': 'manager'}
            )
            
            if not created:
                profile.role = 'manager'
                profile.save()
            
            self.stdout.write(
                self.style.SUCCESS('Superuser setup completed successfully!')
            )
            self.stdout.write('Username: admin')
            self.stdout.write('Password: admin123')
            self.stdout.write('Role: manager')
            
        except User.DoesNotExist:
            self.stdout.write(
                self.style.ERROR('Admin user not found. Please create superuser first.')
            )
