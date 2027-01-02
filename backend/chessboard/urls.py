from django.urls import path

from . import views

app_name = 'chessboard'

urlpatterns = [
    path('', views.hub, name='hub'),
    path('tactics/', views.tactics, name='tactics'),
    path('analysis/', views.analysis, name='analysis'),
]
