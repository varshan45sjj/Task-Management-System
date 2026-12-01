"""Generate HTML snapshots of all SMARTFLOW pages for screenshot capture.

Usage:  python screenshots/capture_pages.py
Then:   screenshots/capture.ps1  (headless Chrome screenshots)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'task_management.settings')

import django  # noqa: E402

django.setup()

from django.contrib.auth.models import User  # noqa: E402
from django.core.files.base import ContentFile  # noqa: E402
from django.test import Client  # noqa: E402

from tasks.models import ProgressUpdate, Task, TaskScheduleState  # noqa: E402

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, 'html')
os.makedirs(OUT, exist_ok=True)

PAGES = []


def save(name, title, content):
    text = content.decode('utf-8') if isinstance(content, bytes) else content
    text = text.replace('"/static/', '"http://127.0.0.1:8000/static/')
    text = text.replace("'/static/", "'http://127.0.0.1:8000/static/")
    text = text.replace('"/media/', '"http://127.0.0.1:8000/media/')
    with open(os.path.join(OUT, name + '.html'), 'w', encoding='utf-8') as handle:
        handle.write(text)
    PAGES.append((name, title))


anon = Client(SERVER_NAME='127.0.0.1')
for name, title, path in [
    ('landing', 'Landing page', '/'),
    ('login', 'Login', '/login/'),
    ('register', 'Register', '/register/'),
]:
    response = anon.get(path)
    save(name, title, response.content)
    print(f'{name:20s} {response.status_code}')

manager = Client(SERVER_NAME='127.0.0.1')
assert manager.login(username='admin', password='admin123')

task = (
    TaskScheduleState.objects.filter(rank__isnull=False).select_related('task').order_by('rank').first().task
    if TaskScheduleState.objects.filter(rank__isnull=False).exists()
    else Task.objects.filter(status__in=['pending', 'in_progress']).first()
)

for name, title, path in [
    ('dashboard', 'SMARTFLOW dashboard (manager)', '/dashboard/'),
    ('create_task', 'Create task', '/create-task/'),
    ('projects', 'Projects', '/projects/'),
    ('workload', 'Workload analysis', '/workload/'),
    ('scheduling', 'Scheduling configuration', '/scheduling-config/'),
    ('notifications', 'Notifications', '/notifications/'),
    ('categories', 'Manage categories', '/manage-categories/'),
    ('task_detail', 'Task detail', f'/task/{task.id}/'),
    ('add_progress', 'Add progress update', f'/task/{task.id}/add-progress/'),
    ('admin', 'Django admin', '/admin/'),
]:
    response = manager.get(path)
    save(name, title, response.content)
    print(f'{name:20s} {response.status_code}')

# Code viewer needs a code upload; create a temporary one and remove it afterwards.
code = b'''def calculate_tps(priority, deadline, workload, resource):\n    weights = {"P": 0.35, "D": 0.30, "W": 0.20, "R": 0.15}\n    score = (\n        weights["P"] * priority\n        + weights["D"] * deadline\n        + weights["W"] * workload\n        + weights["R"] * resource\n    )\n    return round(score, 4)\n\n\nif __name__ == "__main__":\n    print(calculate_tps(0.75, 0.90, 0.60, 1.00))\n'''
progress = ProgressUpdate.objects.create(
    task=task,
    user=User.objects.get(username='admin'),
    description='Demo code upload used to capture the code viewer screenshot.',
    file_type='code',
    progress_percentage=task.progress_percentage,
)
progress.file.save('smartflow_demo.py', ContentFile(code), save=True)
try:
    response = manager.get(f'/view-file/{progress.id}/')
    save('code_viewer', 'Code viewer', response.content)
    print(f'{"code_viewer":20s} {response.status_code}')
finally:
    progress.file.delete(save=False)
    progress.delete()

worker = Client(SERVER_NAME='127.0.0.1')
assert worker.login(username='coder1', password='coder123')
response = worker.get('/dashboard/')
save('dashboard_worker', 'SMARTFLOW dashboard (worker)', response.content)
print(f'{"dashboard_worker":20s} {response.status_code}')

# Build a gallery page for easy review.
cards = '\n'.join(
    f'<a class="card" href="{name}.png" target="_blank">'
    f'<img src="{name}.png" alt="{title}" loading="lazy">'
    f'<span>{title}</span></a>'
    for name, title in PAGES
)
gallery = f'''<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>SMARTFLOW screenshots</title>
<style>
  body {{ margin:0; padding:32px; background:#010736; color:#FCF1D0; font-family:Segoe UI, sans-serif; }}
  h1 {{ font-size:22px; margin:0 0 6px; }}
  p {{ color:rgba(252,241,208,.7); margin:0 0 24px; }}
  .grid {{ display:grid; grid-template-columns:repeat(auto-fill,minmax(320px,1fr)); gap:20px; }}
  .card {{ display:block; background:#0D1C42; border:1px solid #22396F; border-radius:10px; overflow:hidden; text-decoration:none; color:#FCF1D0; }}
  .card:hover {{ border-color:#FCF1D0; }}
  .card img {{ display:block; width:100%; height:190px; object-fit:cover; object-position:top; border-bottom:1px solid #22396F; }}
  .card span {{ display:block; padding:10px 12px; font-size:14px; }}
</style></head>
<body>
  <h1>SMARTFLOW — page screenshots</h1>
  <p>{len(PAGES)} pages captured from the running application.</p>
  <div class="grid">{cards}</div>
</body></html>'''
with open(os.path.join(BASE, 'index.html'), 'w', encoding='utf-8') as handle:
    handle.write(gallery)
print(f'\n{len(PAGES)} pages written to {OUT}')
