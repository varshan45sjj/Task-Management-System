from django.contrib import admin
from .models import Task, UserProfile, Category, ProgressUpdate

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'role', 'created_at']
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
    list_display = ['title', 'category', 'assigned_to', 'created_by', 'status', 'priority', 'progress_percentage', 'created_at', 'due_date']
    list_filter = ['status', 'priority', 'category', 'created_at']
    search_fields = ['title', 'description', 'assigned_to__username', 'created_by__username']
    list_editable = ['status', 'priority', 'progress_percentage']
    date_hierarchy = 'created_at'
