import logging

from django.core.mail import send_mail
from django.template.loader import render_to_string
from django.urls import reverse

from academies.models import Membership

logger = logging.getLogger(__name__)


def email_managers(request, demo):
    """Tell the academy's active owners and admins that a parent asked for a free demo.

    It includes the name and phone number so they can call the parent (the owner chose this).
    The parent's email address stays on the private page, which needs sign-in.
    A problem with email must never lose the parent's request, so it is only logged.
    """
    managers = demo.academy.memberships.filter(
        role__in=Membership.MANAGER_ROLES,
        status=Membership.Status.ACTIVE,
        user__is_active=True,
    )
    addresses = sorted(set(managers.values_list('user__email', flat=True)))  # One email per person.
    if not addresses:
        logger.warning('Demo request %s: the academy has no active owner or admin to email.', demo.pk)
        return

    link = request.build_absolute_uri(
        reverse('demos:detail', args=[demo.academy_id, demo.pk])
    )
    try:
        send_mail(
            subject=f'New free demo request for {demo.academy.name}',
            message=render_to_string('demos/new_request_email.txt', {'demo': demo, 'link': link}),
            from_email=None,  # Uses DEFAULT_FROM_EMAIL from the settings.
            recipient_list=addresses,
        )
    except Exception:
        logger.exception('Demo request %s was saved, but the email was not sent.', demo.pk)
