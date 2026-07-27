import os
import django

# Set up Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'task_management.settings')
django.setup()

from django.contrib.auth.models import User
from tasks.models import UserProfile

print('=== TASK MANAGEMENT SYSTEM v2 - LOGIN CREDENTIALS ===')
print()

# Get all users
users = User.objects.all()
for user in users:
    try:
        profile = user.userprofile
        print(f'Username: {user.username}')
        print(f'Email: {user.email}')
        print(f'Name: {user.get_full_name() or "Not set"}')
        print(f'Role: {profile.role}')
        print(f'Password: [Set during creation]')
        print('-' * 50)
    except UserProfile.DoesNotExist:
        print(f'Username: {user.username} (No profile)')
        print('-' * 50)

print()
print('=== DEFAULT CREDENTIALS ===')
print('Admin: admin / admin123 (Manager role)')
print('Demo Coder: coder1 / coder123 (Coder role)')
print()
print('=== DEMO USERS CREATED ===')
print('You can create more users through the registration page')
print('or through Django admin at /admin/')
