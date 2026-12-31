from django.urls import path

from . import views

app_name = 'pages'

urlpatterns = [
    path('', views.home, name='home'),
    path('sample-dashboard/', views.sample_dashboard, name='sample_dashboard'),
    path('sample-parent/', views.sample_parent, name='sample_parent'),
    path('sample-students/<slug:slug>/', views.sample_student, name='sample_student'),
]
