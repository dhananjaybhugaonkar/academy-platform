"""Gives a person access to an academy and emails them how to get in."""

import logging

from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import send_mail
from django.db import transaction
from django.template.loader import render_to_string
from django.urls import reverse
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .models import Membership

User = get_user_model()
logger = logging.getLogger(__name__)


@transaction.atomic
def give_access(academy, email, role, name=''):
    """Makes this person an active member. Creates their account if they have none."""
    email = User.clean_email(email)
    user = User.objects.filter(email=email).first()
    if user is None:
        # No password yet: nobody can sign in until the person chooses one from the email.
        user = User.objects.create_user(email, first_name=name[:150])
    membership, _ = Membership.objects.get_or_create(user=user, academy=academy, role=role)
    if membership.status != Membership.Status.ACTIVE:
        membership.status = Membership.Status.ACTIVE
        membership.save(update_fields=['status'])
    return membership


def send_welcome(request, membership):
    """Emails a private link to choose a password. Returns False if it was not sent."""
    user = membership.user
    needs_password = not user.has_usable_password()
    if needs_password:
        path = reverse(
            'accounts:password_reset_confirm',
            args=[urlsafe_base64_encode(force_bytes(user.pk)), default_token_generator.make_token(user)],
        )
    else:
        path = reverse('accounts:sign_in')
    context = {
        'membership': membership,
        'needs_password': needs_password,
        'link': request.build_absolute_uri(path),
    }
    try:
        send_mail(
            subject=f'Your account at {membership.academy.name}',
            message=render_to_string('academies/welcome_email.txt', context),
            from_email=None,
            recipient_list=[user.email],
        )
    except Exception:
        logger.exception('The welcome email for membership %s was not sent.', membership.pk)
        return False
    return True
