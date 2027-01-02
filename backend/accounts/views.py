from django.contrib.auth.views import LoginView


class SignInView(LoginView):
    """One sign-in page with two choices. The coach choice opens the coach's own page.

    The choice only decides which page opens. What a person may see always depends on
    their role in the academy, never on the choice they made here.
    """

    template_name = 'accounts/sign_in.html'
    redirect_authenticated_user = True

    @property
    def as_coach(self):
        return self.request.GET.get('as') == 'coach'

    def get_default_redirect_url(self):
        url = super().get_default_redirect_url()
        return f'{url}?as=coach' if self.as_coach else url

    def get_context_data(self, **kwargs):
        return super().get_context_data(as_coach=self.as_coach, **kwargs)
