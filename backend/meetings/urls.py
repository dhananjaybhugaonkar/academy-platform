from django.urls import path

from . import views

app_name = 'meetings'

urlpatterns = [
    path('academies/<int:academy_pk>/online-classes/', views.online_classes, name='online_classes'),
    path(
        'academies/<int:academy_pk>/online-classes/zoom/disconnect/',
        views.zoom_disconnect,
        name='zoom_disconnect',
    ),
    path(
        'academies/<int:academy_pk>/online-classes/zoom/coaches/<int:pk>/',
        views.zoom_host,
        name='zoom_host',
    ),
    path(
        'academies/<int:academy_pk>/coach/google/connect/',
        views.google_connect,
        name='google_connect',
    ),
    path(
        'academies/<int:academy_pk>/coach/google/disconnect/',
        views.google_disconnect,
        name='google_disconnect',
    ),
    # Google allows only exact addresses, so this one has no academy number in it.
    path('google/done/', views.google_done, name='google_done'),
]
