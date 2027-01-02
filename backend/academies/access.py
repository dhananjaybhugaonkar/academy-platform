"""One place that finds the academy of a page, and decides who may open a private page."""

from functools import wraps
from zoneinfo import ZoneInfo

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404
from django.utils import timezone

from .models import Academy, Membership

Role = Membership.Role

MANAGERS = Membership.MANAGER_ROLES
STAFF = (*Membership.MANAGER_ROLES, Role.COACH)
OWNERS = (Role.OWNER,)
COACHES = (Role.COACH,)
PARENTS = (Role.GUARDIAN,)


def academy_page(roles):
    """Opens the page only for active members with one of these roles.

    Everybody else gets "not found". The page receives the academy itself, and
    every date typed or shown on it uses the academy's own time zone.
    """

    def decorator(view):
        @login_required
        @wraps(view)
        def wrapper(request, academy_pk, *args, **kwargs):
            academy = get_object_or_404(
                Academy.objects.with_role(request.user, roles), pk=academy_pk
            )
            request.academy = academy  # The top bar shows this academy's name and colors.
            with timezone.override(ZoneInfo(academy.time_zone)):
                return view(request, academy, *args, **kwargs)

        return wrapper

    return decorator


def visit_academy(request, slug):
    """Finds the academy of a public page. Anyone may open those.

    Pages that all academies share, such as the chess board, then keep showing the academy
    whose website the visitor came from.
    """
    academy = get_object_or_404(Academy, slug=slug)
    request.academy = academy
    if slug == settings.MAIN_ACADEMY:
        request.session.pop('site', None)
    elif request.session.get('site') != slug:
        request.session['site'] = slug
    return academy
