from django.contrib import admin

from .models import ClassSession, Group, Homework


@admin.register(Group)
class GroupAdmin(admin.ModelAdmin):
    list_display = ('name', 'academy', 'course', 'is_active')
    list_filter = ('academy', 'is_active')
    raw_id_fields = ('coach', 'students', 'course')


@admin.register(ClassSession)
class ClassSessionAdmin(admin.ModelAdmin):
    list_display = ('id', 'group', 'starts_at', 'topic')
    raw_id_fields = ('group',)
    readonly_fields = ('meeting', 'occurrence_id')


@admin.register(Homework)
class HomeworkAdmin(admin.ModelAdmin):
    list_display = ('title', 'group', 'due_on')
    raw_id_fields = ('group',)
