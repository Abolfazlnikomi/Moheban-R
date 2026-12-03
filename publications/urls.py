from django.urls import path

from . import views

app_name = 'publications'
urlpatterns = [
    path('', views.publication_list, name='list'),
    path('about/', views.about, name='about'),
    path('articles/', views.articles, name='articles'),
    path('newsletter/', views.newsletter, name='newsletter'),
    path('newsletter/subscription/', views.subscription, name='subscription'),
    path('<int:pk>/', views.publication_detail, name='detail'),
    path('<int:pk>/pdf/', views.pdf, name='pdf'),
    path('<int:pk>/articles/<int:article_pk>/', views.article, name='article'),
    path('<int:pk>/articles/<int:article_pk>/comment/', views.comment, name='comment'),
    path('<int:pk>/articles/<int:article_pk>/rating/', views.rate, name='rate'),
]
