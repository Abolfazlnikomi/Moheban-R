
from django.urls import path
from . import views

app_name = 'audios'

urlpatterns = [
    path('', views.audio_list, name='audio_list'),
    path('files/<int:pk>/', views.audio_file, name='file'),
]
