from django.db import models

from academies.models import Academy


class WebsiteContent(models.Model):
    """The words and photos an academy shows on its public website."""

    academy = models.OneToOneField(Academy, on_delete=models.CASCADE, related_name='website')
    tagline = models.CharField('line under the academy name', max_length=120, blank=True)
    about = models.TextField('about the academy', max_length=2000, blank=True)
    owner_name = models.CharField('your name', max_length=100, blank=True)
    owner_bio = models.TextField('about you', max_length=400, blank=True)
    home_photo = models.ImageField('big photo on the home page', upload_to='website/', blank=True)
    owner_photo = models.ImageField('your photo', upload_to='website/', blank=True)
    email = models.EmailField('public email address', blank=True)
    phone = models.CharField('public phone number', max_length=30, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name_plural = 'website content'

    def __str__(self):
        return f'Website of {self.academy}'
