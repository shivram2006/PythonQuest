from django.urls import path

from . import views

app_name = 'coding'

urlpatterns = [
    path('', views.coding_list_view, name='list'),
    path('problem/<int:question_id>/', views.coding_workspace_view, name='workspace'),
    path('api/problem/<int:question_id>/run/', views.run_code_api, name='run_code'),
    path('api/problem/<int:question_id>/submit/', views.submit_code_api, name='submit_code'),
]
