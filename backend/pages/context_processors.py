from .sample_data import ACADEMY


def site_info(request):
    """Gives every page the name, logo and contact details for its top and bottom bars.

    It is not called "site" because Django's sign-in page already uses that name.
    """
    return {'site_info': ACADEMY}
