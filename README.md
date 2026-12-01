# SMARTFLOW Task Management System

A Django-based intelligent task management system with role-based access control, task progress updates, file uploads, dependency-aware scheduling, workload analysis, and SMARTFLOW task ranking.

## Features

- Role-based access with **Manager**, **Worker**, and **Coder** roles
- Task creation, assignment, progress tracking, and status updates
- Category management for organizing tasks
- Progress updates with file uploads and code file viewing
- Task priority and due date tracking
- Dashboard statistics for pending, in-progress, and completed tasks
- Responsive UI for desktop and mobile devices
- SMARTFLOW scheduling score: `TPS = αP + βD + γW + δR`
- Configurable scheduling weights, thresholds, and horizon
- Task dependencies with circular dependency prevention
- Workload dashboard and assignment recommendations
- In-app notifications and activity logs

## User Roles

### Manager
- Create tasks and assign them to workers/coders
- View all tasks in the system
- Update task status
- Delete tasks
- Manage categories
- View progress updates and uploaded files

### Worker / Coder
- Register and select a role on signup
- View tasks assigned to them
- Update task status
- Add progress updates with optional file uploads
- View code uploads in the built-in code viewer

## Installation

### Prerequisites
- Python 3.8 or higher
- pip

### Setup Instructions

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd TMS
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv venv

   # Windows
   venv\Scripts\activate

   # Linux/macOS
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Apply migrations**
   ```bash
   python manage.py migrate
   ```

5. **Create the superuser and manager profile**
   ```bash
   python manage.py createsuperuser --username admin --email admin@example.com
   python manage.py setup_superuser
   ```

   After running `setup_superuser`, the default admin credentials are:
   - Username: `admin`
   - Password: `admin123`
   - Role: `manager`

6. **Optional: Create demo data**
   ```bash
   python manage.py setup_demo_data
   ```

   This command creates sample categories and a demo coder user:
   - Username: `coder1`
   - Password: `coder123`
   - Role: `coder`

7. **Run the development server**
   ```bash
   python manage.py runserver
   ```

8. **Open the application**
   - Main app: `http://127.0.0.1:8000`
   - Login: `http://127.0.0.1:8000/login/`
   - Register: `http://127.0.0.1:8000/register/`
   - Admin panel: `http://127.0.0.1:8000/admin/`

## Usage Guide

### Register and login

Users can register with a username, email, first name, last name, password, and role.

- Managers can create tasks and manage categories.
- Workers and coders can view and update tasks assigned to them.

### Dashboard behavior

- Managers see all tasks and category statistics.
- Workers and coders see only tasks assigned to them.
- Tasks can be filtered by category on the dashboard.

### Create a task (manager only)

1. Navigate to **Create Task**.
2. Enter task details:
   - Title
   - Description
   - Category
   - Assigned user (worker or coder)
   - Priority
   - Due date
3. Submit the form.

### Task detail and progress updates

- Managers and assigned users can open task detail pages.
- Progress updates include a description, file upload, file type, and completion percentage.
- If progress reaches `100%`, the task is automatically marked `completed`.
- Code files are displayed in a VS Code-like viewer when opened.

### Manage categories (manager only)

Managers can add and delete categories from the category management page.

## Project Structure

```
TMS/
├── task_management/          # Django project settings
│   ├── __init__.py
│   ├── asgi.py
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── tasks/                   # Main application
│   ├── migrations/          # Database migrations
│   ├── management/          # Custom management commands
│   │   └── commands/
│   ├── templates/           # HTML templates
│   │   └── tasks/
│   ├── admin.py
│   ├── forms.py
│   ├── models.py
│   ├── urls.py
│   └── views.py
├── requirements.txt         # Python dependencies
├── db.sqlite3               # SQLite database file (generated)
├── manage.py                # Django CLI entrypoint
└── README.md                # Project documentation
```

## Models

### UserProfile
- One-to-one link to Django User
- Role choices: `manager`, `worker`, `coder`
- Created timestamp

### Category
- Task category with name, description, and color

### Task
- Title, description, category, assigned user, created by
- Status: `pending`, `in_progress`, `completed`
- Priority: `low`, `medium`, `high`
- Due date, progress percentage, overdue detection

### ProgressUpdate
- Linked to a task and a user
- Description, optional file upload, file type, progress percentage
- Code files are detected by extension for special viewing

## Commands

- `python manage.py migrate`
- `python manage.py createsuperuser`
- `python manage.py setup_superuser`
- `python manage.py setup_demo_data`
- `python manage.py runserver`
- `python manage.py test`

See `SMARTFLOW_AUDIT.md` for the architecture audit, gap analysis, algorithm details, limitations, and verification notes.

## Troubleshooting

- If the server fails to start, ensure port 8000 is available and all dependencies are installed.
- If migrations fail, rerun `python manage.py migrate`.
- If login fails, verify the username/password or recreate the admin account.
- For production, set `DEBUG=False`, configure `ALLOWED_HOSTS`, and use secure secret management.

## Notes

- Static files are served by Django in development.
- Media files are stored under the `media/` directory.
- The project uses Django 4.2.7 with `crispy_forms` and `crispy_bootstrap5`.

## Development

### Running Tests
```bash
python manage.py test
```

### Creating New Management Commands
Add Python files to `tasks/management/commands/` directory.

### Admin Access
Access the Django admin panel at `http://127.0.0.1:8000/admin/` with superuser credentials.

## Security Notes

- Change default admin password in production
- Use environment variables for sensitive settings
- Enable HTTPS in production
- Regularly update Django and dependencies

## License

This project is for educational and demonstration purposes.

## Support

For issues or questions, refer to the Django documentation or contact the development team.
