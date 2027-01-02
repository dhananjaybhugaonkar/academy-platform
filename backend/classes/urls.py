from django.urls import path

from . import parent_views, views

app_name = 'classes'

urlpatterns = [
    # Owners, admins and coaches
    path('groups/', views.group_list, name='groups'),
    path('groups/new/', views.group_edit, name='group_new'),
    path('groups/<int:pk>/', views.group_detail, name='group'),
    path('groups/<int:pk>/edit/', views.group_edit, name='group_edit'),
    path('groups/<int:group_pk>/classes/new/', views.session_new, name='session_new'),
    path('groups/<int:group_pk>/homework/new/', views.homework_new, name='homework_new'),
    path('classes/<int:pk>/', views.session_detail, name='session'),
    path('classes/<int:pk>/open/', views.session_open, name='session_open'),
    path('classes/<int:pk>/online/', views.session_online, name='session_online'),
    path('classes/<int:pk>/attendance/', views.session_attendance, name='attendance'),
    path('classes/<int:pk>/cancel/', views.session_cancel, name='session_cancel'),
    path('homework/<int:pk>/', views.homework_detail, name='homework'),
    path('homework/<int:pk>/edit/', views.homework_edit, name='homework_edit'),
    path('homework/<int:pk>/students/<int:student_pk>/', views.homework_score, name='score'),
    # Families
    path('my-children/', parent_views.my_children, name='my_children'),
    path(
        'my-children/<int:student_pk>/homework/<int:pk>/',
        parent_views.my_homework,
        name='my_homework',
    ),
]
