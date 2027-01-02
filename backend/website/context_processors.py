from .site import Site, academy_of


def site_info(request):
    """Gives every page the name, logo, colors and contact details of its academy.

    It is not called "site" because Django's sign-in page already uses that name.
    """
    return {'site_info': Site(academy_of(request))}
