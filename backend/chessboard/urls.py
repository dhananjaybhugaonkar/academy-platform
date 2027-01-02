from django.urls import path

from . import views

app_name = 'chessboard'

urlpatterns = [
    path('', views.hub, name='hub'),
    path('play/', views.play, name='play'),
    path('tactics/', views.tactics, name='tactics'),
    path('analysis/', views.analysis, name='analysis'),
    path('editor/', views.editor, name='editor'),
    path('learn/', views.learn, name='learn'),
    path('squares/', views.squares, name='squares'),
    path('clock/', views.clock, name='clock'),
    path('worksheet/', views.worksheet, name='worksheet'),
]
