from django.urls import path

from . import views

app_name = 'academies'

urlpatterns = [
    path('', views.academy_list, name='list'),
    path('start/', views.start, name='start'),
    path('new/', views.academy_new, name='new'),
    path('<int:pk>/', views.academy_detail, name='detail'),
    path('<int:academy_pk>/coaches/', views.coaches, name='coaches'),
    path('<int:academy_pk>/coaches/<int:pk>/access/', views.coach_access, name='coach_access'),
]
