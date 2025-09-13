from datetime import timezone, timedelta

from django.contrib import admin, messages
from django.http import HttpResponse
from django.urls import path
from django.shortcuts import redirect
from django.utils.html import format_html
import csv

from django.utils.timezone import localtime

from lecturer.models import Course
from .models import Session, StudentAttendance, AttendancePenalty


@admin.action(description="📤 Export selected attendances to CSV")
def export_attendance_to_csv(modeladmin, request, queryset):
    response = HttpResponse(content_type="text/csv")
    response["Content-Disposition"] = 'attachment; filename="attendance.csv"'
    writer = csv.writer(response)
    writer.writerow(["Name", "Index Number", "Session", "Joined At"])

    for entry in queryset:
        writer.writerow([
            entry.student.user.get_full_name(),
            entry.student.index_number,
            entry.session,
            entry.joined_at.strftime("%Y-%m-%d %H:%M")
        ])

    return response


@admin.register(StudentAttendance)
class StudentAttendanceAdmin(admin.ModelAdmin):
    list_display = ("student_name", "student_index", "session", "joined_at")
    list_filter = ("session__course", "session__venue", "joined_at")
    search_fields = ("student__index_number", "student__user__first_name", "student__user__last_name")
    ordering = ("-joined_at",)
    date_hierarchy = "joined_at"
    actions = [export_attendance_to_csv]

    def student_name(self, obj):
        return obj.student.user.get_full_name()
    student_name.short_description = "Student Name"

    def student_index(self, obj):
        return obj.student.index_number
    student_index.short_description = "Index Number"


@admin.action(description="⏳ Expire overdue sessions now")
def expire_sessions_action(modeladmin, request, queryset):
    now = timezone.now()
    expired = 0

    for session in queryset.filter(is_active=True):
        end_time = session.created_at + timedelta(minutes=session.duration)
        if now > end_time:
            session.is_active = False
            session.save()
            expired += 1

    if expired:
        modeladmin.message_user(request, f"✅ {expired} sessions expired.", messages.SUCCESS)
    else:
        modeladmin.message_user(request, "ℹ️ No sessions were expired.", messages.INFO)

@admin.register(Session)
class SessionAdmin(admin.ModelAdmin):
    list_display = ("course", "venue", "meeting_id", "created_at", "is_active", "attendee_count", "end_session_action")
    list_filter = ("is_active", "created_at")
    readonly_fields = ("created_at",)
    actions = [expire_sessions_action]

    def attendee_count(self, obj):
        return StudentAttendance.objects.filter(session=obj).count()

    def end_session_action(self, obj):
        if obj.is_active:
            return format_html('<a class="button" href="end/{}/">End</a>', obj.id)
        return "✅ Ended"

    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path('end/<int:session_id>/', self.admin_site.admin_view(self.end_session_view), name="end-session"),
        ]
        return custom_urls + urls

    def end_session_view(self, request, session_id):
        try:
            session = Session.objects.get(id=session_id)
            session.is_active = False
            session.save()
            self.message_user(request, f"✅ Session {session_id} ended successfully.", messages.SUCCESS)
        except Session.DoesNotExist:
            self.message_user(request, f"❌ Session {session_id} not found.", messages.ERROR)
        return redirect("..")


@admin.register(AttendancePenalty)
class AttendancePenaltyAdmin(admin.ModelAdmin):
    list_display = (
        "student_name",
        "index_number",
        "course",
        "missed_count",
        "blocked_status",
        "last_updated_display",
    )
    list_filter = ("is_blocked", "course", "student__level", "student__group")
    search_fields = (
        "student__user__first_name",
        "student__user__last_name",
        "student__user__username",
        "student__index_number",
        "course__name",
    )
    ordering = ("-last_updated",)
    list_per_page = 25
    actions = ["unblock_students", "reset_penalty_strikes"]

    def student_name(self, obj):
        return obj.student.user.get_full_name()

    student_name.short_description = "Student"

    def index_number(self, obj):
        return obj.student.index_number

    index_number.short_description = "Index Number"

    def blocked_status(self, obj):
        if obj.is_blocked:
            return format_html('<span style="color:red;">🔒 Blocked</span>')
        return format_html('<span style="color:green;">✅ Allowed</span>')

    blocked_status.short_description = "Status"
    blocked_status.admin_order_field = "is_blocked"

    def last_updated_display(self, obj):
        return localtime(obj.last_updated).strftime("%Y-%m-%d %H:%M")

    last_updated_display.short_description = "Last Updated"

    readonly_fields = ("student", "course", "missed_count", "is_blocked", "last_updated")

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    # ✅ ACTION: Unblock selected students
    @admin.action(description="🔓 Unblock selected students")
    def unblock_students(self, request, queryset):
        updated = queryset.update(is_blocked=False)
        self.message_user(request, f"{updated} student(s) unblocked.", messages.SUCCESS)

    # ✅ ACTION: Reset missed count
    @admin.action(description="🔁 Reset missed strikes (missed_count)")
    def reset_penalty_strikes(self, request, queryset):
        updated = queryset.update(missed_count=0, is_blocked=False)
        self.message_user(request, f"✅ Reset penalties for {updated} student(s).", messages.INFO)

@admin.register(Course)
class CourseAdmin(admin.ModelAdmin):
    list_display = ('code', 'name')
    search_fields = ('code', 'name')