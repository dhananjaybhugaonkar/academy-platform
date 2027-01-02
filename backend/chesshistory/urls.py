from django.urls import path

from . import views

app_name = 'chesshistory'

urlpatterns = [
    path('', views.start, name='start'),
    path('journey/', views.journey, name='journey'),
    path('old-rules/', views.rules, name='rules'),
    path('champions/', views.champions, name='champions'),
    path('famous-games/', views.games, name='games'),
    path('grains/', views.grains, name='grains'),
    path('computers/', views.computers, name='computers'),
    path('quiz/', views.quiz, name='quiz'),
]
