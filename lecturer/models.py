from django.db import models
from django.contrib.auth.models import User

class Faculty(models.Model):
    name = models.CharField(max_length=100, default='FoCIS')

    def __str__(self):
        return self.name

class Course(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=10, unique=True)
    students = models.ManyToManyField('student.Student', related_name='enrolled_courses')

    def __str__(self):
        return f"{self.code} - {self.name}"

class Lecturer(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE)
    department = models.CharField(max_length=100)
    faculty = models.ForeignKey(Faculty, on_delete=models.SET_NULL, null=True, related_name='lecturers')
    course = models.ForeignKey(Course, on_delete=models.CASCADE, null=True, related_name='lecturers')
    employee_id = models.CharField(max_length=10, unique=True, editable=False)

    def save(self, *args, **kwargs):
        if not self.employee_id:
            last = Lecturer.objects.order_by('-id').first()
            next_id = (int(last.employee_id[2:]) + 1) if last and last.employee_id.startswith('ST') else 1
            self.employee_id = f"ST{next_id:04d}"
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.user.get_full_name()} ({self.course})"
