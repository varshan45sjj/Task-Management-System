from decimal import Decimal
from datetime import timedelta
from django.db import models
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator, MaxValueValidator
from django.utils import timezone
import os

class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('manager', 'Manager'),
        ('worker', 'Worker'),
        ('coder', 'Coder'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    role = models.CharField(max_length=10, choices=ROLE_CHOICES, default='worker')
    capacity = models.PositiveIntegerField(default=5, help_text="Maximum active tasks this user can reasonably handle")
    resource_capacity = models.PositiveIntegerField(default=5, help_text="Generic resource units available to this user")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.user.username} - {self.role}"

class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)
    color = models.CharField(max_length=7, default='#007bff')  # Hex color code
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name

class Project(models.Model):
    name = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True)
    manager = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='managed_projects')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

class Task(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]
    
    title = models.CharField(max_length=200)
    description = models.TextField()
    project = models.ForeignKey(Project, on_delete=models.SET_NULL, null=True, blank=True, related_name='tasks')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='tasks')
    assigned_to = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_tasks')
    created_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name='created_tasks')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    priority = models.CharField(max_length=10, choices=PRIORITY_CHOICES, default='medium')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    due_date = models.DateTimeField(null=True, blank=True)
    progress_percentage = models.IntegerField(default=0, help_text="Progress percentage (0-100)")
    estimated_effort = models.DecimalField(max_digits=6, decimal_places=2, default=1, validators=[MinValueValidator(0)], help_text="Estimated remaining effort units")
    required_resource_units = models.PositiveIntegerField(default=1, help_text="Generic resource units required")
    
    def __str__(self):
        return self.title
    
    def is_overdue(self):
        if self.due_date and self.status != 'completed':
            return timezone.now() > self.due_date
        return False
    
    def get_latest_progress(self):
        return self.progress_updates.order_by('-created_at').first()

    def is_complete(self):
        return self.status in ['completed', 'cancelled']

    @property
    def progress_tone(self):
        if self.status == 'completed':
            return 'success'
        if self.status == 'cancelled':
            return 'muted'
        if self.progress_percentage >= 67:
            return 'success'
        if self.progress_percentage >= 34:
            return 'warning'
        return 'danger'

    @property
    def due_state(self):
        if self.status in ['completed', 'cancelled']:
            return 'done'
        if not self.due_date:
            return 'none'
        now = timezone.now()
        if self.due_date < now:
            return 'overdue'
        if self.due_date <= now + timedelta(days=3):
            return 'soon'
        return 'ok'

    @property
    def due_label(self):
        return {
            'overdue': 'Overdue',
            'soon': 'Due soon',
            'ok': 'On track',
            'done': 'Closed',
            'none': 'No deadline',
        }.get(self.due_state, '')

    def unfinished_prerequisites(self):
        return Task.objects.filter(dependent_links__dependent_task=self).exclude(status='completed')

def upload_to(instance, filename):
    return f'uploads/{instance.task.id}/{filename}'

class ProgressUpdate(models.Model):
    FILE_TYPES = [
        ('document', 'Document'),
        ('screenshot', 'Screenshot'),
        ('code', 'Code'),
        ('other', 'Other'),
    ]
    
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='progress_updates')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    description = models.TextField(help_text="Describe your progress update")
    file = models.FileField(upload_to=upload_to, null=True, blank=True)
    file_type = models.CharField(max_length=20, choices=FILE_TYPES, default='other')
    progress_percentage = models.IntegerField(default=0, help_text="Progress percentage (0-100)")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.task.title} - {self.user.username} - {self.progress_percentage}%"
    
    def get_file_extension(self):
        if self.file:
            return os.path.splitext(self.file.name)[1].lower()
        return ''
    
    def get_file_name(self):
        if self.file:
            return os.path.basename(self.file.name)
        return ''
    
    def is_code_file(self):
        code_extensions = ['.py', '.js', '.html', '.css', '.java', '.cpp', '.c', '.php', '.rb', '.go', '.rs']
        return self.get_file_extension() in code_extensions

    @property
    def prism_language(self):
        return {
            '.py': 'python', '.js': 'javascript', '.ts': 'typescript',
            '.html': 'markup', '.htm': 'markup', '.xml': 'markup',
            '.css': 'css', '.json': 'json', '.java': 'java',
            '.c': 'c', '.cpp': 'cpp', '.cs': 'csharp', '.php': 'php',
            '.rb': 'ruby', '.go': 'go', '.rs': 'rust', '.sh': 'bash',
            '.sql': 'sql', '.yml': 'yaml', '.yaml': 'yaml', '.md': 'markdown',
        }.get(self.get_file_extension(), 'none')

    @property
    def progress_tone(self):
        if self.progress_percentage >= 67:
            return 'success'
        if self.progress_percentage >= 34:
            return 'warning'
        return 'danger'

    def get_file_content(self):
        if not self.file:
            return ''
        try:
            with self.file.open('rb') as handle:
                return handle.read().decode('utf-8', errors='replace')
        except OSError:
            return '[File could not be read]'

class TaskDependency(models.Model):
    prerequisite_task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='dependent_links')
    dependent_task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='prerequisite_links')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('prerequisite_task', 'dependent_task')
        indexes = [
            models.Index(fields=['prerequisite_task']),
            models.Index(fields=['dependent_task']),
        ]

    def __str__(self):
        return f"{self.prerequisite_task} -> {self.dependent_task}"

    def clean(self):
        if self.prerequisite_task_id == self.dependent_task_id:
            raise ValidationError('A task cannot depend on itself.')
        if self.prerequisite_task_id and self.dependent_task_id:
            if self.prerequisite_task.project_id != self.dependent_task.project_id:
                raise ValidationError('Dependencies must stay within the same project.')
            if self._creates_cycle():
                raise ValidationError('This dependency would create a circular dependency.')

    def _creates_cycle(self):
        target = self.prerequisite_task_id
        stack = [self.dependent_task_id]
        visited = set()
        while stack:
            task_id = stack.pop()
            if task_id == target:
                return True
            if task_id in visited:
                continue
            visited.add(task_id)
            stack.extend(TaskDependency.objects.filter(prerequisite_task_id=task_id).values_list('dependent_task_id', flat=True))
        return False

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

class SchedulingConfig(models.Model):
    name = models.CharField(max_length=80, default='Default SMARTFLOW Configuration', unique=True)
    priority_weight = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.3500'), validators=[MinValueValidator(0)])
    deadline_weight = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.3000'), validators=[MinValueValidator(0)])
    workload_weight = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.2000'), validators=[MinValueValidator(0)])
    resource_weight = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.1500'), validators=[MinValueValidator(0)])
    scheduling_horizon_days = models.PositiveIntegerField(default=14)
    dependency_boost = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.1000'), validators=[MinValueValidator(0), MaxValueValidator(1)])
    high_threshold = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.6000'), validators=[MinValueValidator(0), MaxValueValidator(1)])
    normal_threshold = models.DecimalField(max_digits=5, decimal_places=4, default=Decimal('0.3500'), validators=[MinValueValidator(0), MaxValueValidator(1)])
    periodic_refresh_minutes = models.PositiveIntegerField(default=60)
    updated_at = models.DateTimeField(auto_now=True)

    def clean(self):
        weights = [self.priority_weight, self.deadline_weight, self.workload_weight, self.resource_weight]
        if any(weight < 0 for weight in weights):
            raise ValidationError('Scheduling weights cannot be negative.')
        if sum(weights) <= 0:
            raise ValidationError('At least one scheduling weight must be greater than zero.')
        if self.normal_threshold > self.high_threshold:
            raise ValidationError('Normal threshold cannot be greater than high threshold.')

    def save(self, *args, **kwargs):
        self.full_clean()
        return super().save(*args, **kwargs)

    @classmethod
    def get_active(cls):
        config, _ = cls.objects.get_or_create(
            name='Default SMARTFLOW Configuration',
            defaults={
                'priority_weight': Decimal('0.3500'),
                'deadline_weight': Decimal('0.3000'),
                'workload_weight': Decimal('0.2000'),
                'resource_weight': Decimal('0.1500'),
                'dependency_boost': Decimal('0.1000'),
                'high_threshold': Decimal('0.6000'),
                'normal_threshold': Decimal('0.3500'),
            }
        )
        return config

    def normalized_weights(self):
        values = {
            'priority': float(self.priority_weight),
            'deadline': float(self.deadline_weight),
            'workload': float(self.workload_weight),
            'resource': float(self.resource_weight),
        }
        total = sum(values.values())
        if total <= 0:
            raise ValidationError('At least one scheduling weight must be greater than zero.')
        return {key: value / total for key, value in values.items()}

class TaskScheduleState(models.Model):
    ACTION_CHOICES = [
        ('high', 'High-priority scheduling'),
        ('normal', 'Normal scheduling'),
        ('low', 'Low-priority scheduling'),
        ('blocked', 'Blocked'),
    ]
    task = models.OneToOneField(Task, on_delete=models.CASCADE, related_name='schedule_state')
    tps = models.DecimalField(max_digits=6, decimal_places=4, default=0)
    normalized_priority = models.DecimalField(max_digits=6, decimal_places=4, default=0)
    deadline_urgency = models.DecimalField(max_digits=6, decimal_places=4, default=0)
    workload_balance = models.DecimalField(max_digits=6, decimal_places=4, default=0)
    resource_availability = models.DecimalField(max_digits=6, decimal_places=4, default=0)
    action = models.CharField(max_length=20, choices=ACTION_CHOICES, default='low')
    rank = models.PositiveIntegerField(null=True, blank=True)
    previous_rank = models.PositiveIntegerField(null=True, blank=True)
    previous_action = models.CharField(max_length=20, blank=True)
    is_blocked = models.BooleanField(default=False)
    explanation = models.TextField(blank=True)
    unfinished_prerequisite_details = models.TextField(blank=True)
    calculated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['rank', '-tps']

class Notification(models.Model):
    recipient = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    task = models.ForeignKey(Task, on_delete=models.CASCADE, null=True, blank=True, related_name='notifications')
    message = models.CharField(max_length=255)
    notification_type = models.CharField(max_length=50, default='info')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=['recipient', 'is_read', '-created_at'])]

class ActivityLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    task = models.ForeignKey(Task, on_delete=models.CASCADE, null=True, blank=True, related_name='activity_logs')
    action = models.CharField(max_length=100)
    details = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
