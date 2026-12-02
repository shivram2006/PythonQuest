from django.urls import path

from . import views

app_name = 'viva'

urlpatterns = [
    path('', views.viva_setup_view, name='setup'),
    path('start/', views.start_viva_view, name='start'),
    path('room/<int:session_id>/', views.viva_room_view, name='room'),
    path('finish/<int:session_id>/', views.finish_viva_view, name='finish'),
    path('report/<int:session_id>/', views.viva_report_view, name='report'),
    path('api/tts/', views.viva_tts_api, name='tts'),
    path('api/session/<int:session_id>/respond/', views.submit_viva_response_api, name='respond'),
]
