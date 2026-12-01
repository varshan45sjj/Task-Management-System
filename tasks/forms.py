from django import forms
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.models import User
from .models import Task, UserProfile, Category, ProgressUpdate, Project, TaskDependency, SchedulingConfig


class StyledAuthenticationForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.setdefault('class', 'form-control')

class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['title', 'description', 'project', 'category', 'assigned_to', 'priority', 'due_date', 'estimated_effort', 'required_resource_units']
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Enter task title'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 4, 'placeholder': 'Enter task description'}),
            'project': forms.Select(attrs={'class': 'form-control'}),
            'category': forms.Select(attrs={'class': 'form-control'}),
            'assigned_to': forms.Select(attrs={'class': 'form-control'}),
            'priority': forms.Select(attrs={'class': 'form-control'}),
            'due_date': forms.DateTimeInput(attrs={'class': 'form-control', 'type': 'datetime-local'}),
            'estimated_effort': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'step': '0.25'}),
            'required_resource_units': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
        }
    
    def __init__(self, *args, **kwargs):
        user = kwargs.pop('user', None)
        super().__init__(*args, **kwargs)
        if user:
            # Only show workers and coders in the assigned_to dropdown
            workers = User.objects.filter(userprofile__role__in=['worker', 'coder'])
            self.fields['assigned_to'].queryset = workers
            self.fields['assigned_to'].empty_label = "Select a worker/coder"
        self.fields['project'].empty_label = "No project"
        self.fields['category'].empty_label = "No category"

    def clean(self):
        cleaned_data = super().clean()
        progress = cleaned_data.get('progress_percentage')
        if progress is not None and not 0 <= progress <= 100:
            raise forms.ValidationError('Progress percentage must be between 0 and 100.')
        return cleaned_data

class UserRegistrationForm(forms.ModelForm):
    password = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    password_confirm = forms.CharField(widget=forms.PasswordInput(attrs={'class': 'form-control'}))
    role = forms.ChoiceField(choices=UserProfile.ROLE_CHOICES, widget=forms.Select(attrs={'class': 'form-control'}))
    
    class Meta:
        model = User
        fields = ['username', 'email', 'first_name', 'last_name']
        widgets = {
            'username': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
            'first_name': forms.TextInput(attrs={'class': 'form-control'}),
            'last_name': forms.TextInput(attrs={'class': 'form-control'}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['role'].choices = [('worker', 'Worker'), ('coder', 'Coder')]
    
    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get('password')
        password_confirm = cleaned_data.get('password_confirm')
        
        if password and password_confirm and password != password_confirm:
            raise forms.ValidationError("Passwords do not match")
        
        return cleaned_data

class ProgressUpdateForm(forms.ModelForm):
    class Meta:
        model = ProgressUpdate
        fields = ['description', 'file', 'file_type', 'progress_percentage']
        widgets = {
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Describe your progress'}),
            'file': forms.FileInput(attrs={'class': 'form-control'}),
            'file_type': forms.Select(attrs={'class': 'form-control'}),
            'progress_percentage': forms.NumberInput(attrs={'class': 'form-control', 'min': 0, 'max': 100}),
        }

    def clean_progress_percentage(self):
        value = self.cleaned_data['progress_percentage']
        if value < 0 or value > 100:
            raise forms.ValidationError('Progress percentage must be between 0 and 100.')
        return value

    def clean_file(self):
        file = self.cleaned_data.get('file')
        if not file:
            return file
        max_size = 5 * 1024 * 1024
        if file.size > max_size:
            raise forms.ValidationError('Uploaded files must be 5 MB or smaller.')
        allowed_extensions = {'.txt', '.md', '.py', '.js', '.html', '.css', '.java', '.cpp', '.c', '.php', '.rb', '.go', '.rs', '.pdf', '.png', '.jpg', '.jpeg', '.gif'}
        import os
        extension = os.path.splitext(file.name)[1].lower()
        if extension not in allowed_extensions:
            raise forms.ValidationError('This file type is not allowed.')
        return file

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'description', 'color']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Category name'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Category description'}),
            'color': forms.TextInput(attrs={'class': 'form-control', 'type': 'color'}),
        }

class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ['name', 'description', 'is_active']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'placeholder': 'Project name'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3, 'placeholder': 'Project description'}),
            'is_active': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }

class DependencyForm(forms.ModelForm):
    class Meta:
        model = TaskDependency
        fields = ['prerequisite_task']
        widgets = {
            'prerequisite_task': forms.Select(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, task=None, **kwargs):
        self.task = task
        super().__init__(*args, **kwargs)
        queryset = Task.objects.exclude(id=task.id) if task else Task.objects.all()
        if task and task.project_id:
            queryset = queryset.filter(project=task.project)
        self.fields['prerequisite_task'].queryset = queryset.exclude(status='cancelled')

    def save(self, commit=True):
        dependency = super().save(commit=False)
        dependency.dependent_task = self.task
        if commit:
            dependency.save()
        return dependency

class SchedulingConfigForm(forms.ModelForm):
    class Meta:
        model = SchedulingConfig
        fields = [
            'priority_weight', 'deadline_weight', 'workload_weight', 'resource_weight',
            'scheduling_horizon_days', 'dependency_boost', 'high_threshold',
            'normal_threshold', 'periodic_refresh_minutes'
        ]
        widgets = {field: forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'min': 0}) for field in fields}

    def clean(self):
        cleaned = super().clean()
        weights = [
            cleaned.get('priority_weight') or 0,
            cleaned.get('deadline_weight') or 0,
            cleaned.get('workload_weight') or 0,
            cleaned.get('resource_weight') or 0,
        ]
        if sum(weights) <= 0:
            raise forms.ValidationError('At least one scheduling weight must be greater than zero.')
        return cleaned

class UserCapacityForm(forms.ModelForm):
    class Meta:
        model = UserProfile
        fields = ['capacity', 'resource_capacity']
        widgets = {
            'capacity': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
            'resource_capacity': forms.NumberInput(attrs={'class': 'form-control', 'min': 0}),
        }
