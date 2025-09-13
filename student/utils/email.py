# student/utils/email.py

import logging
from typing import List, Dict, Optional
from django.core.mail import send_mail
from django.conf import settings
from django.template.loader import render_to_string
from django.utils.timezone import localtime, now
from django.http import HttpRequest

logger = logging.getLogger(__name__)

class EmailService:
    """Reusable service for sending templated emails."""

    @staticmethod
    def send(
        *,
        subject: str,
        to: List[str],
        template_name: str,
        context: Dict[str, str],
        request: Optional[HttpRequest] = None
    ) -> bool:
        try:
            context = context.copy()
            context["timestamp"] = localtime(now()).strftime("%Y-%m-%d %H:%M")
            context["ip"] = EmailService.get_client_ip(request)

            plain = render_to_string(f"emails/{template_name}.txt", context)
            html = render_to_string(f"emails/{template_name}.html", context)

            send_mail(
                subject=subject,
                message=plain,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=to,
                html_message=html,
                fail_silently=False,
            )
            return True

        except Exception as e:
            logger.exception("Email sending failed to %s: %s", to, str(e))
            return False

    @staticmethod
    def get_client_ip(request: Optional[HttpRequest]) -> str:
        if not request:
            return "unknown"
        x_forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded:
            return x_forwarded.split(",")[0]
        return request.META.get("REMOTE_ADDR", "")
