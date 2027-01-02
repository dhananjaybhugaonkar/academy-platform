from django.urls import path

from . import views

app_name = 'website'

urlpatterns = [path('academies/<int:academy_pk>/website/', views.edit, name='edit')]
