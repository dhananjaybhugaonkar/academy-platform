from .sample_data import ACADEMY


def site(request):
    """Gives every page the name, logo and contact details for its top and bottom bars."""
    return {'site': ACADEMY}
