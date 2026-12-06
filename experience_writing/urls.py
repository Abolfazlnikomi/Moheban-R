from django.urls import path

from . import views


app_name = 'experience_writing'
urlpatterns = [
    path('', views.index, name='index'),
    path('new/', views.create, name='create'),
    path('access/', views.access_list, name='access_list'),
    path('access/<int:user_pk>/', views.access_edit, name='access_edit'),
    path('<int:pk>/', views.detail, name='detail'),
    path('<int:pk>/edit/', views.edit, name='edit'),
    path('<int:pk>/photo/', views.media, {'kind': 'photo'}, name='photo'),
    path('<int:pk>/video/', views.media, {'kind': 'video'}, name='video'),
]
