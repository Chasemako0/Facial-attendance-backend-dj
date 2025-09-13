from django.conf import settings
from django.contrib.auth import user_logged_in
from django.db.models.signals import post_save
from django.dispatch import receiver
from rest_framework.authtoken.models import Token
from django.utils.timezone import localtime, now
from .models import Student
from .utils.email import EmailService
from .utils.network import get_client_ip
import logging

logger = logging.getLogger(__name__)

@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_auth_token(sender, instance=None, created=False, **kwargs):
    if created:
        Token.objects.get_or_create(user=instance)

@receiver(post_save, sender=Student)
def send_welcome_email(sender, instance, created, **kwargs):
    if created and instance.user.email:
        EmailService.send(
            subject="🎉 Welcome to AttendX!",
            to=[instance.user.email],
            template_name="welcome_email",
            context={
                "name": instance.user.get_full_name() or instance.user.username,
            }
        )

@receiver(user_logged_in)
def send_login_notification(sender, request, user, **kwargs):
    """
    Send login email to student with retry (max 2 tries).
    Skip if email doesn't exist.
    """
    if not user.email:
        logger.info("User %s has no email; skipping login email.", user.username)
        return

    try:
        user.student  # ensure this is a student
    except Student.DoesNotExist:
        return

    for attempt in range(1, 3):  # max 2 attempts
        success = EmailService.send(
            subject="📥 AttendX Login Notification",
            to=[user.email],
            template_name="login_notification",
            context={
                "name": user.get_full_name() or user.username,
                "datetime": localtime(now()).strftime("%A, %d %B %Y %I:%M %p"),
                "ip": get_client_ip(request),
            },
            request=request,
        )
        if success:
            logger.info("✅ Login notification sent to %s", user.email)
            break
        else:
            logger.warning("❌ Attempt %d: Failed to send login email to %s", attempt, user.email)

    if not success:
        logger.error("Giving up after 2 attempts to send login email to %s", user.email)
