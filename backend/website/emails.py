import logging

from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse

from academies.models import Membership

logger = logging.getLogger(__name__)


def email_managers(request, message):
    """Tells the academy's active owners and admins that a visitor wrote to them.

    The words and contact details stay on the private page, which needs sign-in. A problem with
    email must never lose the message, so it is only logged.
    """
    managers = message.academy.memberships.filter(
        role__in=Membership.MANAGER_ROLES, status=Membership.Status.ACTIVE, user__is_active=True
    )
    addresses = sorted(set(managers.values_list('user__email', flat=True)))  # One email per person.
    if not addresses:
        logger.warning('Message %s: the academy has no active owner or admin to email.', message.pk)
        return
    link = request.build_absolute_uri(reverse('website:messages', args=[message.academy_id]))
    try:
        send_mail(
            subject=f'New message for {message.academy.name}',
            message=render_to_string('website/message_email.txt', {'message': message, 'link': link}),
            from_email=None,
            recipient_list=addresses,
        )
    except Exception:
        logger.exception('Message %s was saved, but the email was not sent.', message.pk)
