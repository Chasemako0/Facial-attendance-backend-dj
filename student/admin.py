from django.contrib import admin, messages
from django.contrib.auth.models import User
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from .models import Student, FaceImage

# admin for training images

class FaceImageInline(admin.TabularInline):
    model = FaceImage
    extra = 0

class StudentAdmin(admin.ModelAdmin):
    list_display = ('index_number', 'full_name', 'faculty', 'programme', 'level', 'gender', 'email')
    inlines = [FaceImageInline]
    actions = ['train_faces']

    def full_name(self, obj):
        return f"{obj.user.first_name} {obj.user.last_name}"

    def email(self, obj):
        return obj.user.email

    @admin.action(description="Train face embeddings for all students")
    def train_faces(self, request, queryset):
        from authentication.utils.face_training import train_face_embeddings
        train_face_embeddings(use_parallel=False)
        self.message_user(request, "✅ Face embeddings trained sequentially for safety.", level=messages.SUCCESS)


admin.site.register(Student, StudentAdmin)

class StudentInline(admin.StackedInline):
    model = Student
    can_delete = False

class CustomUserAdmin(BaseUserAdmin):
    inlines = (StudentInline,)

admin.site.unregister(User)
admin.site.register(User, CustomUserAdmin)
