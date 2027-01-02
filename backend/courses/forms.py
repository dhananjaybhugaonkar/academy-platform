from django import forms

from .models import Course


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = (
            'name', 'slug', 'subject', 'summary', 'details', 'fee', 'currency', 'fee_period',
            'position', 'is_published',
        )
        widgets = {'details': forms.Textarea(attrs={'rows': 6})}

    def clean_slug(self):
        slug = self.cleaned_data['slug'].lower()
        others = Course.objects.filter(academy=self.instance.academy, slug=slug)
        if others.exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError('Another course already uses this web name.')
        return slug
