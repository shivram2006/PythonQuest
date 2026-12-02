from django.urls import path

from . import views

app_name = 'gamification'

urlpatterns = [
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('leaderboard/', views.leaderboard_view, name='leaderboard'),
    path('analytics/', views.analytics_view, name='analytics'),
    path('mock-exams/', views.mock_exam_list_view, name='mock_exams'),
    path('mock-exams/<int:exam_id>/start/', views.start_mock_exam_view, name='start_mock_exam'),
    path('mock-exams/attempt/<int:attempt_id>/', views.mock_exam_take_view, name='mock_exam_take'),
    path('mock-exams/attempt/<int:attempt_id>/submit/', views.submit_mock_exam_view, name='submit_mock_exam'),
    path('mock-exams/attempt/<int:attempt_id>/result/', views.mock_exam_result_view, name='mock_exam_result'),
]
