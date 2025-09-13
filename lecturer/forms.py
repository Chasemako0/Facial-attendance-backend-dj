from django import forms
from django.contrib.auth.models import User
from django.db import IntegrityError
from .models import Lecturer, Course, Faculty

class LecturerCreationForm(forms.ModelForm):
    name = forms.CharField(max_length=100)
    email = forms.EmailField()
    password = forms.CharField(widget=forms.PasswordInput)
    confirm_password = forms.CharField(widget=forms.PasswordInput)
    course_name = forms.CharField(max_length=100)
    course_code = forms.CharField(max_length=10)
    faculty_name = forms.CharField(max_length=100)

    class Meta:
        model = Lecturer
        fields = ['name', 'email', 'password', 'confirm_password', 'department', 'course_name', 'course_code', 'faculty_name']

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get("password") != cleaned_data.get("confirm_password"):
            raise forms.ValidationError("Passwords do not match.")
        return cleaned_data

    def save(self, commit=True):
        name = self.cleaned_data.pop('name')
        email = self.cleaned_data.pop('email')
        password = self.cleaned_data.pop('password')
        self.cleaned_data.pop('confirm_password')
        course_name = self.cleaned_data.pop('course_name')
        course_code = self.cleaned_data.pop('course_code')
        faculty_name = self.cleaned_data.pop('faculty_name')

        # Create or get Course and Faculty
        course, _ = Course.objects.get_or_create(name=course_name, code=course_code)
        faculty, _ = Faculty.objects.get_or_create(name=faculty_name)

        names = name.strip().split()
        first_name = names[0]
        last_name = ' '.join(names[1:]) if len(names) > 1 else ''

        try:
            user = User.objects.create_user(
                username=email,
                email=email,
                first_name=first_name,
                last_name=last_name,
                password=password
            )
        except IntegrityError:
            raise forms.ValidationError("A user with this email already exists.")

        lecturer = super().save(commit=False)
        lecturer.user = user
        lecturer.course = course
        lecturer.faculty = faculty

        if commit:
            lecturer.save()

        return lecturer
