from django.contrib import admin

from .models import Course


@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('name', 'academy', 'subject', 'fee', 'is_published')
    list_filter = ('academy', 'subject', 'is_published')
