from rest_framework import serializers
from .models import Lecturer


class LecturerSerializer(serializers.ModelSerializer):
    full_name = serializers.SerializerMethodField()
    email = serializers.EmailField(source='user.email', required=False)
    course_name = serializers.CharField(source="course.name", read_only=True)

    class Meta:
        model = Lecturer
        fields = ['department', 'faculty', 'course', 'employee_id', 'full_name', 'email', 'course_name']

    def get_full_name(self, obj):
        return obj.user.get_full_name()

    def update(self, instance, validated_data):
        user_data = validated_data.pop('user', {})
        if 'email' in user_data:
            instance.user.email = user_data['email']
            instance.user.save()

        return super().update(instance, validated_data)
