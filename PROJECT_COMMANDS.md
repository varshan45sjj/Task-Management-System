# Django Task Management System v2 - Complete Command Reference

This file contains all commands used to create and set up the Django task management system from scratch.

## LOGIN CREDENTIALS

### Default Users Created:
1. **Admin Account**
   - Username: `admin`
   - Password: `admin123`
   - Role: Manager
   - Email: admin@example.com

2. **Demo Coder Account**
   - Username: `coder1`
   - Password: `coder123`
   - Role: Coder
   - Email: coder1@example.com
   - Name: John Developer

3. **Demo Worker Account**
   - Username: `varshan45`
   - Password: [Set during registration]
   - Role: Worker
   - Email: sjjayavarshan4878@gmail.com
   - Name: JayaVarshan SJ

### Access URLs:
- **Main Application**: http://127.0.0.1:8000
- **Admin Panel**: http://127.0.0.1:8000/admin/
- **Login Page**: http://127.0.0.1:8000/login/
- **Registration**: http://127.0.0.1:8000/register/

### Role Permissions:
- **Manager**: Can create tasks, manage categories, view all tasks
- **Worker**: Can view assigned tasks, upload progress updates
- **Coder**: Same as worker but with VS Code integration for code files

## Project Setup Commands

### 1. Django Project Creation
```bash
# Create Django project in current directory
django-admin startproject task_management .

# Create main app for task management
python manage.py startapp tasks
```

### 2. Directory Structure Setup
```bash
# Create templates directory structure
mkdir -p tasks/templates/tasks

# Create management commands directory
mkdir -p tasks/management/commands
```

### 3. Database Operations
```bash
# Create initial migrations for models
python manage.py makemigrations

# Apply migrations to create database tables
python manage.py migrate

# Create superuser account (non-interactive)
python manage.py createsuperuser --username admin --email admin@example.com --noinput

# Set up superuser with custom management command
python manage.py setup_superuser
```

### 4. Development Server
```bash
# Start development server (foreground)
python manage.py runserver

# Start development server (background)
python manage.py runserver --background

# Stop running Python processes (Windows)
taskkill /F /IM python.exe
```

## File Creation Commands

### 1. Requirements File
```bash
# Create requirements.txt with dependencies
echo "Django==4.2.7" > requirements.txt
echo "django-crispy-forms==2.1" >> requirements.txt
echo "crispy-bootstrap5==0.7" >> requirements.txt
```

### 2. Empty Files for Django Structure
```bash
# Create __init__.py files for Python packages
touch tasks/management/__init__.py
touch tasks/management/commands/__init__.py
```

## Development Commands

### 1. Testing
```bash
# Run all tests
python manage.py test

# Run specific app tests
python manage.py test tasks

# Run with verbose output
python manage.py test --verbosity=2
```

### 2. Database Management
```bash
# Create new migrations after model changes
python manage.py makemigrations

# Apply specific migration
python manage.py migrate tasks 0001

# Show migration status
python manage.py showmigrations

# Reset database (delete and recreate)
rm db.sqlite3
python manage.py migrate
```

### 3. Django Management
```bash
# Create new app
python manage.py startapp <app_name>

# Collect static files for production
python manage.py collectstatic

# Create superuser interactively
python manage.py createsuperuser

# Check for issues
python manage.py check

# Open Django shell
python manage.py shell
```

## Custom Management Commands

### 1. Setup Superuser Command
```bash
# Custom command to set up admin user with profile
python manage.py setup_superuser
```

## Git Commands (if using version control)

### 1. Repository Setup
```bash
# Initialize git repository
git init

# Add all files
git add .

# Initial commit
git commit -m "Initial Django task management system setup"

# Add remote repository
git remote add origin <repository_url>

# Push to remote
git push -u origin main
```

### 2. Development Workflow
```bash
# Check status
git status

# Add specific files
git add <filename>

# Commit changes
git commit -m "Descriptive commit message"

# Push changes
git push
```

## Virtual Environment Commands

### 1. Virtual Environment Setup
```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment (Windows)
venv\Scripts\activate

# Activate virtual environment (Linux/Mac)
source venv/bin/activate

# Deactivate virtual environment
deactivate
```

### 2. Package Management
```bash
# Install requirements
pip install -r requirements.txt

# Install specific package
pip install <package_name>

# Freeze requirements
pip freeze > requirements.txt

# Uninstall package
pip uninstall <package_name>
```

## Database Shell Commands

### 1. SQLite Operations
```bash
# Open SQLite database directly
sqlite3 db.sqlite3

# List tables
.tables

# View table structure
.schema <table_name>

# Query data
SELECT * FROM tasks_task;

# Exit SQLite
.quit
```

## Django Admin Commands

### 1. User Management (in Django shell)
```python
# Access Django shell
python manage.py shell

# Create user programmatically
from django.contrib.auth.models import User
from tasks.models import UserProfile

user = User.objects.create_user(
    username='worker1',
    email='worker1@example.com',
    password='password123',
    first_name='John',
    last_name='Doe'
)

# Create user profile
UserProfile.objects.create(user=user, role='worker')
```

## Production Deployment Commands

### 1. Static Files
```bash
# Collect static files for production
python manage.py collectstatic --noinput

# Clear static files
python manage.py collectstatic --clear --noinput
```

### 2. Database Optimization
```bash
# Optimize database
python manage.py optimize

# Create database backup
sqlite3 db.sqlite3 ".backup backup.db"
```

## Troubleshooting Commands

### 1. Common Issues
```bash
# Check Django version
python -m django --version

# Check Python version
python --version

# List installed packages
pip list

# Reinstall Django
pip uninstall django
pip install django==4.2.7

# Clear migrations
find . -path "*/migrations/*.py" -not -name "__init__.py" -delete
find . -path "*/migrations/*.pyc" -delete
```

### 2. Port Issues
```bash
# Check if port is in use
netstat -an | findstr :8000

# Kill process on specific port (Windows)
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Use different port
python manage.py runserver 8080
```

## Security Commands

### 1. Secret Key Management
```bash
# Generate new secret key
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

# Set environment variable (Windows)
set DJANGO_SECRET_KEY='your-secret-key-here'

# Set environment variable (Linux/Mac)
export DJANGO_SECRET_KEY='your-secret-key-here'
```

## File Structure Reference

```
TMS/
├── task_management/          # Django project settings
│   ├── __init__.py
│   ├── settings.py          # Main configuration
│   ├── urls.py              # Main URL routing
│   └── wsgi.py
├── tasks/                   # Main application
│   ├── migrations/          # Database migrations
│   ├── templates/           # HTML templates
│   │   └── tasks/
│   ├── management/          # Custom management commands
│   │   └── commands/
│   ├── admin.py            # Admin interface
│   ├── forms.py            # Django forms
│   ├── models.py           # Database models
│   ├── urls.py             # App URL routing
│   └── views.py            # View functions
├── requirements.txt         # Python dependencies
├── db.sqlite3            # SQLite database
├── PROJECT_COMMANDS.md    # This file
└── README.md             # Project documentation
```

## Quick Start Summary

```bash
# Complete setup from scratch
django-admin startproject task_management .
python manage.py startapp tasks
mkdir -p tasks/templates/tasks
mkdir -p tasks/management/commands
echo "Django==4.2.7" > requirements.txt
echo "django-crispy-forms==2.1" >> requirements.txt
echo "crispy-bootstrap5==0.7" >> requirements.txt
pip install -r requirements.txt
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser --username admin --email admin@example.com --noinput
python manage.py setup_superuser
python manage.py runserver
```

## Notes

- All commands assume you're in the project root directory (TMS/)
- Replace `<app_name>`, `<package_name>`, `<filename>`, `<repository_url>` with actual values
- For production deployment, additional security and configuration steps are required
- Database commands are specific to SQLite; adjust for PostgreSQL/MySQL if needed
