from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db.models import Case, Count, F, IntegerField, Q, Value, When
from django.http import HttpResponseRedirect
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import (
    CategoryForm, DependencyForm, ProgressUpdateForm, ProjectForm,
    SchedulingConfigForm, StyledAuthenticationForm, TaskForm, UserCapacityForm, UserRegistrationForm,
)
from .models import (
    ActivityLog, Category, Notification, ProgressUpdate, Project,
    SchedulingConfig, Task, TaskDependency, UserProfile,
)
from .services import assignment_recommendations, recalculate_schedules, workload_summary


def manager_required(request):
    return request.user.is_authenticated and request.user.userprofile.role == 'manager'


def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'tasks/index.html')


def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')


def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save(commit=False)
            user.set_password(form.cleaned_data['password'])
            user.save()
            UserProfile.objects.create(user=user, role=form.cleaned_data['role'])
            user = authenticate(username=form.cleaned_data['username'], password=form.cleaned_data['password'])
            login(request, user)
            messages.success(request, f'Account created for {user.username}!')
            return redirect('dashboard')
    else:
        form = UserRegistrationForm()
    return render(request, 'tasks/register.html', {'form': form})


def login_view(request):
    if request.method == 'POST':
        form = StyledAuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = authenticate(username=form.cleaned_data.get('username'), password=form.cleaned_data.get('password'))
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {user.username}!')
                return redirect('dashboard')
        messages.error(request, 'Invalid username or password.')
    else:
        form = StyledAuthenticationForm()
    return render(request, 'tasks/login.html', {'form': form})


@login_required
def dashboard(request):
    recalculate_schedules()
    user_profile = request.user.userprofile
    categories = Category.objects.all()
    projects = Project.objects.all()
    if user_profile.role == 'manager':
        tasks = Task.objects.select_related('assigned_to', 'category', 'project', 'schedule_state').all()
    else:
        tasks = Task.objects.select_related('assigned_to', 'category', 'project', 'schedule_state').filter(assigned_to=request.user)

    category_filter = request.GET.get('category')
    project_filter = request.GET.get('project')
    search = request.GET.get('q', '').strip()
    if category_filter:
        tasks = tasks.filter(category__name=category_filter)
    if project_filter:
        tasks = tasks.filter(project_id=project_filter)
    if search:
        tasks = tasks.filter(Q(title__icontains=search) | Q(description__icontains=search))

    tasks = tasks.annotate(
        closed_order=Case(
            When(status__in=['completed', 'cancelled'], then=Value(1)),
            default=Value(0),
            output_field=IntegerField(),
        )
    ).order_by('closed_order', F('schedule_state__rank').asc(nulls_last=True), '-schedule_state__tps', '-created_at')
    active_tasks = tasks.exclude(status__in=['completed', 'cancelled'])
    blocked_tasks = active_tasks.filter(schedule_state__is_blocked=True).count()
    overdue_tasks = active_tasks.filter(due_date__lt=timezone.now()).count()
    unread_notifications = request.user.notifications.filter(is_read=False).count()
    now = timezone.now()

    project_rows = []
    for project in projects:
        project_tasks = Task.objects.filter(project=project)
        total = project_tasks.count()
        completed = project_tasks.filter(status='completed').count()
        project_rows.append({
            'project': project,
            'total': total,
            'completed': completed,
            'active': project_tasks.filter(status__in=['pending', 'in_progress']).count(),
            'overdue': project_tasks.filter(due_date__lt=now).exclude(status__in=['completed', 'cancelled']).count(),
            'blocked': project_tasks.filter(schedule_state__is_blocked=True).exclude(status__in=['completed', 'cancelled']).count(),
            'progress': round(completed / total * 100) if total else 0,
            'progress_tone': (
                'muted' if not total else
                'success' if (completed / total * 100) >= 67 else
                'warning' if (completed / total * 100) >= 34 else
                'danger'
            ),
        })

    context = {
        'tasks': tasks,
        'user_profile': user_profile,
        'workers': User.objects.filter(userprofile__role__in=['worker', 'coder']) if user_profile.role == 'manager' else [],
        'categories': categories,
        'projects': projects,
        'category_filter': category_filter,
        'project_filter': project_filter,
        'search': search,
        'pending_tasks': tasks.filter(status='pending').count(),
        'in_progress_tasks': tasks.filter(status='in_progress').count(),
        'completed_tasks': tasks.filter(status='completed').count(),
        'active_tasks': active_tasks.count(),
        'blocked_tasks': blocked_tasks,
        'overdue_tasks': overdue_tasks,
        'high_priority_tasks': active_tasks.filter(priority__in=['high', 'critical']).count(),
        'total_projects': projects.count(),
        'unread_notifications': unread_notifications,
        'upcoming_deadlines': active_tasks.filter(due_date__isnull=False).order_by('due_date')[:5],
        'recent_activity': ActivityLog.objects.select_related('user', 'task')[:6],
        'recent_notifications': request.user.notifications.select_related('task').order_by('-created_at')[:5],
        'scheduling_config': SchedulingConfig.get_active(),
        'project_rows': project_rows,
        'unassigned_tasks': active_tasks.filter(assigned_to__isnull=True)[:8],
        'recommendations': assignment_recommendations() if user_profile.role == 'manager' else [],
        'workload_rows': workload_summary(),
    }
    return render(request, 'tasks/dashboard.html', context)


@login_required
def create_task(request):
    if not manager_required(request):
        messages.error(request, 'Only managers can create tasks.')
        return redirect('dashboard')
    if request.method == 'POST':
        form = TaskForm(request.POST, user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = request.user
            task.save()
            ActivityLog.objects.create(user=request.user, task=task, action='task_created', details='Task created')
            if task.assigned_to:
                Notification.objects.create(recipient=task.assigned_to, task=task, message=f'New task assigned: {task.title}', notification_type='assignment')
            recalculate_schedules(actor=request.user)
            messages.success(request, 'Task created successfully!')
            return redirect('task_detail', task_id=task.id)
    else:
        form = TaskForm(user=request.user)
    return render(request, 'tasks/create_task.html', {'form': form})


@login_required
def update_task_status(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    if request.user.userprofile.role == 'manager' or task.assigned_to == request.user:
        if request.method == 'POST':
            new_status = request.POST.get('status')
            if new_status in ['pending', 'in_progress', 'completed', 'cancelled']:
                old_status = task.status
                task.status = new_status
                if new_status == 'completed':
                    task.progress_percentage = 100
                task.save()
                ActivityLog.objects.create(user=request.user, task=task, action='status_changed', details=f'{dict(Task.STATUS_CHOICES).get(old_status, old_status)} → {dict(Task.STATUS_CHOICES).get(new_status, new_status)}')
                if new_status == 'completed':
                    for link in task.dependent_links.select_related('dependent_task'):
                        if not link.dependent_task.unfinished_prerequisites().exists() and link.dependent_task.assigned_to:
                            Notification.objects.create(recipient=link.dependent_task.assigned_to, task=link.dependent_task, message=f'Task is now unblocked: {link.dependent_task.title}', notification_type='unblocked')
                recalculate_schedules(actor=request.user)
                messages.success(request, f'Task status updated to {new_status}')
            else:
                messages.error(request, 'Invalid status')
    else:
        messages.error(request, 'You do not have permission to update this task.')
    return redirect('dashboard')


@login_required
def delete_task(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    if manager_required(request):
        title = task.title
        task.delete()
        recalculate_schedules(actor=request.user)
        messages.success(request, f'Task deleted: {title}')
    else:
        messages.error(request, 'Only managers can delete tasks.')
    return redirect('dashboard')


@login_required
def task_detail(request, task_id):
    task = get_object_or_404(Task.objects.select_related('assigned_to', 'created_by', 'category', 'project', 'schedule_state'), id=task_id)
    if request.user.userprofile.role == 'manager' or task.assigned_to == request.user or task.created_by == request.user:
        progress_updates = task.progress_updates.select_related('user').order_by('-created_at')
        dependency_form = DependencyForm(task=task) if request.user.userprofile.role == 'manager' else None
        return render(request, 'tasks/task_detail.html', {
            'task': task,
            'progress_updates': progress_updates,
            'user_profile': request.user.userprofile,
            'prerequisites': task.prerequisite_links.select_related('prerequisite_task'),
            'dependents': task.dependent_links.select_related('dependent_task'),
            'dependency_form': dependency_form,
            'activity_logs': task.activity_logs.select_related('user')[:8],
        })
    messages.error(request, 'You do not have permission to view this task.')
    return redirect('dashboard')


@login_required
def add_progress_update(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    if request.user.userprofile.role == 'manager' or task.assigned_to == request.user:
        if request.method == 'POST':
            form = ProgressUpdateForm(request.POST, request.FILES)
            if form.is_valid():
                progress_update = form.save(commit=False)
                progress_update.task = task
                progress_update.user = request.user
                progress_update.save()
                task.progress_percentage = progress_update.progress_percentage
                if progress_update.progress_percentage == 100:
                    task.status = 'completed'
                elif progress_update.progress_percentage > 0:
                    task.status = 'in_progress'
                task.save()
                ActivityLog.objects.create(user=request.user, task=task, action='progress_added', details=f'{progress_update.progress_percentage}%')
                recalculate_schedules(actor=request.user)
                messages.success(request, 'Progress update added successfully!')
                return redirect('task_detail', task_id=task.id)
        else:
            form = ProgressUpdateForm()
        return render(request, 'tasks/add_progress.html', {'task': task, 'form': form, 'user_profile': request.user.userprofile})
    messages.error(request, 'You do not have permission to add progress to this task.')
    return redirect('dashboard')


@login_required
def manage_categories(request):
    if not manager_required(request):
        messages.error(request, 'Only managers can manage categories.')
        return redirect('dashboard')
    if request.method == 'POST':
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Category created successfully!')
            return redirect('manage_categories')
    else:
        form = CategoryForm()
    return render(request, 'tasks/manage_categories.html', {'form': form, 'categories': Category.objects.all(), 'user_profile': request.user.userprofile})


@login_required
def delete_category(request, category_id):
    if manager_required(request):
        get_object_or_404(Category, id=category_id).delete()
        messages.success(request, 'Category deleted successfully!')
    else:
        messages.error(request, 'Only managers can delete categories.')
    return redirect('manage_categories')


@login_required
def projects(request):
    if not manager_required(request):
        messages.error(request, 'Only managers can manage projects.')
        return redirect('dashboard')
    if request.method == 'POST':
        form = ProjectForm(request.POST)
        if form.is_valid():
            project = form.save(commit=False)
            project.manager = request.user
            project.save()
            messages.success(request, 'Project saved successfully.')
            return redirect('projects')
    else:
        form = ProjectForm()
    return render(request, 'tasks/projects.html', {'form': form, 'projects': Project.objects.annotate(task_count=Count('tasks'))})


@login_required
def add_dependency(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    if not manager_required(request):
        messages.error(request, 'Only managers can modify dependencies.')
        return redirect('task_detail', task_id=task.id)
    if request.method == 'POST':
        form = DependencyForm(request.POST, task=task)
        if form.is_valid():
            form.save()
            ActivityLog.objects.create(user=request.user, task=task, action='dependency_added', details='Dependency added')
            recalculate_schedules(actor=request.user)
            messages.success(request, 'Dependency added.')
        else:
            messages.error(request, form.errors.as_text())
    return redirect('task_detail', task_id=task.id)


@login_required
def delete_dependency(request, dependency_id):
    dependency = get_object_or_404(TaskDependency, id=dependency_id)
    task_id = dependency.dependent_task_id
    if manager_required(request):
        dependency.delete()
        recalculate_schedules(actor=request.user)
        messages.success(request, 'Dependency removed.')
    else:
        messages.error(request, 'Only managers can modify dependencies.')
    return redirect('task_detail', task_id=task_id)


@login_required
def workload(request):
    if not manager_required(request):
        messages.error(request, 'Only managers can view workload analysis.')
        return redirect('dashboard')
    recalculate_schedules(actor=request.user)
    return render(request, 'tasks/workload.html', {
        'rows': workload_summary(),
        'unassigned_tasks': Task.objects.filter(assigned_to__isnull=True).exclude(status__in=['completed', 'cancelled']),
        'recommendations': assignment_recommendations(),
    })


@login_required
def scheduling_config(request):
    if not manager_required(request):
        messages.error(request, 'Only managers can edit scheduling configuration.')
        return redirect('dashboard')
    config = SchedulingConfig.get_active()
    if request.method == 'POST':
        form = SchedulingConfigForm(request.POST, instance=config)
        if form.is_valid():
            form.save()
            recalculate_schedules(actor=request.user)
            messages.success(request, 'Scheduling configuration updated.')
            return redirect('scheduling_config')
    else:
        form = SchedulingConfigForm(instance=config)
    return render(request, 'tasks/scheduling_config.html', {'form': form, 'config': config})


@login_required
def notifications(request):
    notes = request.user.notifications.select_related('task').order_by('-created_at')[:50]
    if request.method == 'POST':
        request.user.notifications.filter(is_read=False).update(is_read=True)
        return redirect('notifications')
    return render(request, 'tasks/notifications.html', {'notifications': notes})


@login_required
def view_file(request, file_id):
    progress_update = get_object_or_404(ProgressUpdate, id=file_id)
    task = progress_update.task
    if request.user.userprofile.role == 'manager' or task.assigned_to == request.user or task.created_by == request.user:
        if progress_update.is_code_file():
            return render(request, 'tasks/code_viewer.html', {'progress_update': progress_update, 'task': task, 'user_profile': request.user.userprofile})
        return HttpResponseRedirect(progress_update.file.url)
    messages.error(request, 'You do not have permission to view this file.')
    return redirect('dashboard')
