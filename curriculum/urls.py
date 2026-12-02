from django.urls import path

from . import views

app_name = 'curriculum'

urlpatterns = [
    path('units/', views.unit_list_view, name='unit_list'),
    path('units/<int:unit_number>/', views.unit_detail_view, name='unit_detail'),
    path('topic/<slug:slug>/', views.topic_reader_view, name='topic_reader'),
    path('bookmarks/', views.bookmarks_view, name='bookmarks'),
    path('api/topic/<int:topic_id>/complete/', views.mark_topic_complete_api, name='mark_topic_complete'),
    path('api/topic/<int:topic_id>/progress/', views.update_reading_progress_api, name='update_reading_progress'),
    path('api/note/<int:note_id>/bookmark/', views.toggle_bookmark_api, name='toggle_bookmark'),
    path('note/<int:note_id>/download/', views.download_note_view, name='download_note'),
]
