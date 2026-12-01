from django.contrib import admin
from .models import (
    ActivityLog, Category, Notification, ProgressUpdate, Project, SchedulingConfig,
    Task, TaskDependency, TaskScheduleState, UserProfile,
)

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'capacity', 'resource_capacity', 'created_at']
    list_filter = ['role', 'created_at']
    search_fields = ['user__username', 'user__email']

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'color', 'created_at']
    search_fields = ['name', 'description']
    list_filter = ['created_at']

@admin.register(ProgressUpdate)
class ProgressUpdateAdmin(admin.ModelAdmin):
    list_display = ['task', 'user', 'progress_percentage', 'file_type', 'created_at']
    list_filter = ['file_type', 'progress_percentage', 'created_at']
    search_fields = ['task__title', 'user__username', 'description']
    date_hierarchy = 'created_at'

@admin.register(Task)
class TaskAdmin(admin.ModelAdmin):
    list_display = ['title', 'project', 'category', 'assigned_to', 'created_by', 'status', 'priority', 'progress_percentage', 'created_at', 'due_date']
    list_filter = ['status', 'priority', 'project', 'category', 'created_at']
    search_fields = ['title', 'description', 'assigned_to__username', 'created_by__username']
    list_editable = ['status', 'priority', 'progress_percentage']
    date_hierarchy = 'created_at'

@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ['name', 'manager', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['name', 'description']

@admin.register(TaskDependency)
class TaskDependencyAdmin(admin.ModelAdmin):
    list_display = ['prerequisite_task', 'dependent_task', 'created_at']
    search_fields = ['prerequisite_task__title', 'dependent_task__title']

@admin.register(SchedulingConfig)
class SchedulingConfigAdmin(admin.ModelAdmin):
    list_display = ['name', 'priority_weight', 'deadline_weight', 'workload_weight', 'resource_weight', 'high_threshold', 'normal_threshold']

@admin.register(TaskScheduleState)
class TaskScheduleStateAdmin(admin.ModelAdmin):
    list_display = ['task', 'tps', 'action', 'rank', 'is_blocked', 'calculated_at']
    list_filter = ['action', 'is_blocked']
    search_fields = ['task__title', 'explanation']

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ['recipient', 'task', 'notification_type', 'is_read', 'created_at']
    list_filter = ['notification_type', 'is_read', 'created_at']

@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'task', 'action', 'created_at']
    list_filter = ['action', 'created_at']
