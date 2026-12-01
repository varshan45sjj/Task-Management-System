# SMARTFLOW Upgrade Audit and Delivery Notes

## Existing Architecture Summary

- Framework: Django 4.2, server-rendered templates.
- Database: SQLite via `db.sqlite3`.
- App: `tasks` contains models, forms, views, URLs, templates, admin, tests, and management commands.
- Frontend: Bootstrap 5 CDN and Bootstrap Icons in `tasks/templates/tasks/base.html`; no separate JavaScript build system or static asset pipeline.
- Authentication: Django username/password auth with `UserProfile.role` values: manager, worker, coder.
- Existing features found: registration, login/logout, role-gated manager actions, task create/delete/status update, category management, progress updates, file uploads, code viewer, dashboard, demo data commands.

## Feature Gap Analysis

| Area | Existing | Gap | Implemented |
| --- | --- | --- | --- |
| Projects | None | Project portfolio and task grouping | `Project` model, manager UI, dashboard filters |
| Scheduling | None | TPS, ranking, explanations | `tasks/services.py`, `TaskScheduleState` |
| Dependencies | None | Prerequisites, blockers, cycle prevention | `TaskDependency`, task-detail controls |
| Workload | Basic assignee list only | Capacity/utilization/recommendations | `UserProfile.capacity`, workload view |
| Resources | None | Normalized resource availability | Generic resource units per task/user |
| Config | Fixed app behavior | Editable weights/thresholds/horizon | `SchedulingConfig`, config UI |
| Notifications | None | In-app scheduling/assignment notifications | `Notification` model and view |
| Activity | Progress history only | Audit log for key events | `ActivityLog` model and view integration |
| Security | Public role selector allowed manager | Privilege escalation risk | Public registration limited to worker/coder |
| Tests | Empty test file | Required scheduler/security tests | 14 automated tests |

## Implementation Plan Used

1. Audit source and verify stack.
2. Add persistent SMARTFLOW data models with migrations.
3. Implement deterministic scheduling service independent of views.
4. Add dependency handling and blocking logic.
5. Trigger recalculation after meaningful task/config/dependency/progress changes.
6. Add workload and assignment recommendation views.
7. Upgrade dashboard, task detail, config, project, notification UI.
8. Add security validation and file upload restrictions.
9. Add tests and run checks.

## Scheduling Algorithm

SMARTFLOW evaluates active, non-completed, non-cancelled tasks with:

`TPS = αP + βD + γW + δR`

- P: priority normalization using low=0.25, medium=0.50, high=0.75, critical=1.00 plus bounded downstream dependency boost.
- D: deadline urgency, 1.0 for overdue tasks, 0.0 for missing deadlines, otherwise normalized against the configured horizon.
- W: assignee spare capacity. Unassigned tasks receive a neutral favorable value of 1.0 for schedulability; zero-capacity assignees receive 0.0.
- R: assignee resource capacity divided by task required resource units, clamped to 0..1. Missing assignee receives 0.5.

Weights are validated as non-negative and normalized at runtime. Zero total weight is rejected.

Blocked tasks are scored for explanation, but are not ranked as immediately actionable. Eligible tasks are sorted by descending TPS, then earliest deadline, then task ID.

## Limitations

- Resource handling uses generic numeric units because the original project had no resource or skill taxonomy.
- Recommendations do not automatically reassign tasks; manager approval is required.
- Email notification infrastructure is not configured in the original project, so this upgrade implements in-app notifications only.
- Periodic refresh is represented by configuration and explicit recalculation triggers; no background worker was present in the original app.
- Evaluation metrics such as 93.5% accuracy are not claimed because no labeled benchmark dataset exists in the repository.

## Setup and Run

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py setup_superuser
python manage.py setup_demo_data
python manage.py runserver
```

Open `http://127.0.0.1:8000/`.

Default credentials:

- `admin / admin123` manager
- `coder1 / coder123` coder

## Email and Environment Variables

The existing project has no `.env` loader or SMTP configuration. For production, move `SECRET_KEY`, `DEBUG`, allowed hosts, and email settings into environment variables and add the corresponding Django settings, for example:

- `DJANGO_SECRET_KEY`
- `DJANGO_DEBUG`
- `DJANGO_ALLOWED_HOSTS`
- `EMAIL_HOST`
- `EMAIL_PORT`
- `EMAIL_HOST_USER`
- `EMAIL_HOST_PASSWORD`
- `EMAIL_USE_TLS`

## Verification

Executed successfully:

```bash
python manage.py check
python manage.py test --verbosity=2
```

Test result: 14 tests passed.
