from io import BytesIO
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from PIL import Image, ImageOps

MAX_BYTES = 10 * 1024 * 1024
MAX_PIXELS = 50_000_000


def safe_photo(upload):
    """Makes a fresh, smaller JPG copy of an uploaded photo.

    The copy leaves behind hidden details, such as the place where a phone took
    the photo, and anything in the file that is not a picture.
    """
    if upload.size > MAX_BYTES:
        raise ValidationError('This photo is too big. Choose one smaller than 10 MB.')
    try:
        upload.seek(0)
        with Image.open(upload, formats=('JPEG', 'PNG', 'WEBP')) as original:
            if original.width * original.height > MAX_PIXELS:
                raise ValidationError('This photo has too many pixels. Choose a smaller one.')
            photo = ImageOps.exif_transpose(original)  # Keeps phone photos the right way up.
            photo.thumbnail((1600, 1600))
            photo = photo.convert('RGBA')
            copy = Image.new('RGB', photo.size, 'white')
            copy.paste(photo, mask=photo)
    except (OSError, Image.DecompressionBombError) as error:
        raise ValidationError('Choose a JPG, PNG or WebP photo.') from error
    data = BytesIO()
    copy.save(data, 'JPEG', quality=85)
    return ContentFile(data.getvalue(), name=f'{uuid4().hex}.jpg')
