from django.contrib import admin
from .models import Lecturer, Faculty
from .forms import LecturerCreationForm

class LecturerAdmin(admin.ModelAdmin):
    form = LecturerCreationForm
    list_display = ('employee_id', 'get_name', 'get_email', 'department', 'faculty', 'course')
    readonly_fields = ['employee_id']

    def get_name(self, obj):
        return f"{obj.user.first_name} {obj.user.last_name}"
    get_name.short_description = 'Name'
    get_name.admin_order_field = 'user__first_name'

    def get_email(self, obj):
        return obj.user.email
    get_email.short_description = 'Email'

admin.site.register(Lecturer, LecturerAdmin)
admin.site.register(Faculty)
