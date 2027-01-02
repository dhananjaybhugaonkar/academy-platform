from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models

from academies.models import Academy


class Course(models.Model):
    """One course an academy offers. An empty fee means "ask us"."""

    class Currency(models.TextChoices):
        INR = 'INR', 'Indian rupee (₹)'
        USD = 'USD', 'US dollar ($)'
        GBP = 'GBP', 'British pound (£)'
        EUR = 'EUR', 'Euro (€)'

    class Period(models.TextChoices):
        CLASS = 'class', 'per class'
        MONTH = 'month', 'per month'
        COURSE = 'course', 'for the full course'

    SYMBOLS = {'INR': '₹', 'USD': '$', 'GBP': '£', 'EUR': '€'}

    academy = models.ForeignKey(Academy, on_delete=models.PROTECT, related_name='courses')
    subject = models.CharField(max_length=50, default='Chess')
    name = models.CharField('course name', max_length=100)
    slug = models.SlugField(
        'web name',
        max_length=100,
        help_text='Used in the web address, for example beginner. Small letters and dashes only.',
    )
    summary = models.CharField('who it is for', max_length=200, blank=True)
    details = models.TextField(
        'what students learn', max_length=2000, blank=True, help_text='Write one thing per line.'
    )
    fee = models.DecimalField(
        max_digits=9,
        decimal_places=2,
        null=True,
        blank=True,
        validators=[MinValueValidator(0)],
        help_text='Leave empty and the website says "Ask us about the fee".',
    )
    currency = models.CharField(max_length=3, choices=Currency.choices, blank=True)
    fee_period = models.CharField(
        'the fee is', max_length=10, choices=Period.choices, blank=True
    )
    position = models.PositiveSmallIntegerField(
        'place in the list', default=0, help_text='1 comes first.'
    )
    is_published = models.BooleanField('show on the public website', default=True)

    class Meta:
        ordering = ['position', 'name']
        constraints = [
            models.UniqueConstraint(fields=['academy', 'slug'], name='unique_course_per_academy')
        ]

    def __str__(self):
        return self.name

    def clean(self):
        super().clean()
        if self.fee is not None:
            missing = {
                name: 'Choose this too, so parents understand the fee.'
                for name in ('currency', 'fee_period')
                if not getattr(self, name)
            }
            if missing:
                raise ValidationError(missing)

    @property
    def fee_text(self):
        if self.fee is None:
            return 'Ask us about the fee'
        if self.fee == 0:
            return 'Free'
        amount = f'{self.fee:,.2f}'.removesuffix('.00')
        return f'{self.SYMBOLS[self.currency]}{amount} {self.get_fee_period_display()}'

    @property
    def learn_list(self):
        return [line.strip() for line in self.details.splitlines() if line.strip()]
