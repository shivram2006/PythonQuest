from django.urls import path

from . import views

app_name = 'practice'

urlpatterns = [
    path('', views.practice_hub_view, name='hub'),
    path('question/<int:question_id>/', views.question_solve_view, name='question_solve'),
    path('api/question/<int:question_id>/submit/', views.submit_answer_api, name='submit_answer'),
    path('history/', views.practice_history_view, name='history'),
]
