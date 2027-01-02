from django.contrib import admin

from .models import CoachProfile


@admin.register(CoachProfile)
class CoachProfileAdmin(admin.ModelAdmin):
    list_display = ('membership',)
    raw_id_fields = ('membership',)
    readonly_fields = ('photo',)  # Photos are changed on the coach page, which also cleans them.
