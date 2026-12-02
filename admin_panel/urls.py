from django.urls import path

from . import views

app_name = 'admin_panel'

urlpatterns = [
    path('', views.admin_dashboard_view, name='dashboard'),
    path('courses/', views.manage_courses_view, name='courses'),
    path('notes/', views.manage_notes_view, name='notes'),
    path('questions/', views.manage_questions_view, name='questions'),
    path('viva/', views.manage_viva_view, name='viva'),
    path('students/', views.manage_students_view, name='students'),
]
