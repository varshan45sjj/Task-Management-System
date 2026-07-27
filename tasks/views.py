from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from django.contrib import messages
from django.db.models import Q, Count, Avg
from django.http import JsonResponse, HttpResponseRedirect
from django.urls import reverse
from .models import Task, UserProfile, Category, ProgressUpdate
from .forms import TaskForm, UserRegistrationForm, ProgressUpdateForm, CategoryForm

def home(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'tasks/index.html')

from django.contrib.auth import logout

def logout_view(request):
    logout(request)
    messages.success(request, 'You have been logged out successfully.')
    return redirect('login')

def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            user.set_password(form.cleaned_data['password'])
            user.save()
            
            # Create user profile
            UserProfile.objects.create(user=user, role=form.cleaned_data['role'])
            
            username = form.cleaned_data['username']
            password = form.cleaned_data['password']
            user = authenticate(username=username, password=password)
            login(request, user)
            messages.success(request, f'Account created for {username}!')
            return redirect('dashboard')
    else:
        form = UserRegistrationForm()
    return render(request, 'tasks/register.html', {'form': form})

def login_view(request):
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f'Welcome back, {username}!')
                return redirect('dashboard')
            else:
                messages.error(request, 'Invalid username or password.')
        else:
            messages.error(request, 'Invalid username or password.')
    else:
        form = AuthenticationForm()
    return render(request, 'tasks/login.html', {'form': form})

@login_required
def dashboard(request):
    user_profile = request.user.userprofile
    categories = Category.objects.all()
    
    if user_profile.role == 'manager':
        # Manager sees all tasks
        tasks = Task.objects.all().order_by('-created_at')
        workers = User.objects.filter(userprofile__role__in=['worker', 'coder'])
    else:
        # Worker/Coder sees only their assigned tasks
        tasks = Task.objects.filter(assigned_to=request.user).order_by('-created_at')
        workers = []
    
    # Get category filter from request
    category_filter = request.GET.get('category')
    if category_filter:
        tasks = tasks.filter(category__name=category_filter)
    
    # Task statistics
    pending_tasks = tasks.filter(status='pending').count()
    in_progress_tasks = tasks.filter(status='in_progress').count()
    completed_tasks = tasks.filter(status='completed').count()
    
    # Category statistics for managers
    category_stats = []
    if user_profile.role == 'manager':
        for category in categories:
            cat_tasks = Task.objects.filter(category=category)
            category_stats.append({
                'category': category,
                'total': cat_tasks.count(),
                'completed': cat_tasks.filter(status='completed').count(),
                'in_progress': cat_tasks.filter(status='in_progress').count(),
                'pending': cat_tasks.filter(status='pending').count(),
            })
    
    context = {
        'tasks': tasks,
        'user_profile': user_profile,
        'workers': workers,
        'categories': categories,
        'category_filter': category_filter,
        'category_stats': category_stats,
        'pending_tasks': pending_tasks,
        'in_progress_tasks': in_progress_tasks,
        'completed_tasks': completed_tasks,
    }
    return render(request, 'tasks/dashboard.html', context)

@login_required
def create_task(request):
    user_profile = request.user.userprofile
    
    if user_profile.role != 'manager':
        messages.error(request, 'Only managers can create tasks.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = TaskForm(request.POST, user=request.user)
        if form.is_valid():
            task = form.save(commit=False)
            task.created_by = request.user
            task.save()
            messages.success(request, 'Task created successfully!')
            return redirect('dashboard')
    else:
        form = TaskForm(user=request.user)
    
    return render(request, 'tasks/create_task.html', {'form': form})

@login_required
def update_task_status(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    user_profile = request.user.userprofile
    
    # Check if user can update this task
    if user_profile.role == 'manager' or task.assigned_to == request.user:
        if request.method == 'POST':
            new_status = request.POST.get('status')
            if new_status in ['pending', 'in_progress', 'completed']:
                task.status = new_status
                task.save()
                messages.success(request, f'Task status updated to {new_status}')
            else:
                messages.error(request, 'Invalid status')
    else:
        messages.error(request, 'You do not have permission to update this task.')
    
    return redirect('dashboard')

@login_required
def delete_task(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    user_profile = request.user.userprofile
    
    # Only managers can delete tasks
    if user_profile.role == 'manager':
        task.delete()
        messages.success(request, 'Task deleted successfully!')
    else:
        messages.error(request, 'Only managers can delete tasks.')
    
    return redirect('dashboard')

@login_required
def task_detail(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    user_profile = request.user.userprofile
    
    # Check if user can view this task
    if user_profile.role == 'manager' or task.assigned_to == request.user:
        progress_updates = task.progress_updates.order_by('-created_at')
        return render(request, 'tasks/task_detail.html', {
            'task': task,
            'progress_updates': progress_updates,
            'user_profile': user_profile,
        })
    else:
        messages.error(request, 'You do not have permission to view this task.')
        return redirect('dashboard')

@login_required
def add_progress_update(request, task_id):
    task = get_object_or_404(Task, id=task_id)
    user_profile = request.user.userprofile
    
    # Check if user can add progress to this task
    if user_profile.role == 'manager' or task.assigned_to == request.user:
        if request.method == 'POST':
            form = ProgressUpdateForm(request.POST, request.FILES)
            if form.is_valid():
                progress_update = form.save(commit=False)
                progress_update.task = task
                progress_update.user = request.user
                progress_update.save()
                
                # Update task progress
                task.progress_percentage = progress_update.progress_percentage
                if progress_update.progress_percentage == 100:
                    task.status = 'completed'
                elif progress_update.progress_percentage > 0:
                    task.status = 'in_progress'
                task.save()
                
                messages.success(request, 'Progress update added successfully!')
                return redirect('task_detail', task_id=task.id)
        else:
            form = ProgressUpdateForm()
        
        return render(request, 'tasks/add_progress.html', {
            'task': task,
            'form': form,
            'user_profile': user_profile,
        })
    else:
        messages.error(request, 'You do not have permission to add progress to this task.')
        return redirect('dashboard')

@login_required
def manage_categories(request):
    user_profile = request.user.userprofile
    
    # Only managers can manage categories
    if user_profile.role != 'manager':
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
    
    categories = Category.objects.all()
    return render(request, 'tasks/manage_categories.html', {
        'form': form,
        'categories': categories,
        'user_profile': user_profile,
    })

@login_required
def delete_category(request, category_id):
    user_profile = request.user.userprofile
    
    # Only managers can delete categories
    if user_profile.role == 'manager':
        category = get_object_or_404(Category, id=category_id)
        category.delete()
        messages.success(request, 'Category deleted successfully!')
    else:
        messages.error(request, 'Only managers can delete categories.')
    
    return redirect('manage_categories')

@login_required
def view_file(request, file_id):
    progress_update = get_object_or_404(ProgressUpdate, id=file_id)
    user_profile = request.user.userprofile
    task = progress_update.task
    
    # Check if user can view this file
    if user_profile.role == 'manager' or task.assigned_to == request.user or task.created_by == request.user:
        if progress_update.is_code_file():
            # For code files, show in VS Code-like viewer
            return render(request, 'tasks/code_viewer.html', {
                'progress_update': progress_update,
                'task': task,
                'user_profile': user_profile,
            })
        else:
            # For other files, show download link
            return HttpResponseRedirect(progress_update.file.url)
    else:
        messages.error(request, 'You do not have permission to view this file.')
        return redirect('dashboard')
