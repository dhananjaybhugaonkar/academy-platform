from django.contrib import admin

from .models import Family, Student


class StudentInline(admin.TabularInline):
    model = Student
    extra = 0


@admin.register(Family)
class FamilyAdmin(admin.ModelAdmin):
    list_display = ('id', 'academy', 'created_at')
    list_filter = ('academy',)
    raw_id_fields = ('membership',)
    inlines = [StudentInline]
