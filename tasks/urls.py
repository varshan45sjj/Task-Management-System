from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard, name='dashboard'),
    path('create-task/', views.create_task, name='create_task'),
    path('projects/', views.projects, name='projects'),
    path('workload/', views.workload, name='workload'),
    path('scheduling-config/', views.scheduling_config, name='scheduling_config'),
    path('notifications/', views.notifications, name='notifications'),
    path('task/<int:task_id>/', views.task_detail, name='task_detail'),
    path('task/<int:task_id>/add-progress/', views.add_progress_update, name='add_progress'),
    path('task/<int:task_id>/add-dependency/', views.add_dependency, name='add_dependency'),
    path('dependency/<int:dependency_id>/delete/', views.delete_dependency, name='delete_dependency'),
    path('update-task/<int:task_id>/', views.update_task_status, name='update_task'),
    path('delete-task/<int:task_id>/', views.delete_task, name='delete_task'),
    path('manage-categories/', views.manage_categories, name='manage_categories'),
    path('delete-category/<int:category_id>/', views.delete_category, name='delete_category'),
    path('view-file/<int:file_id>/', views.view_file, name='view_file'),
]
