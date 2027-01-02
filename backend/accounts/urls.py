from django.contrib.auth import views as auth
from django.urls import path, reverse_lazy
from django.views.generic import TemplateView

app_name = 'accounts'

urlpatterns = [
    path(
        'sign-in/',
        auth.LoginView.as_view(
            template_name='accounts/sign_in.html', redirect_authenticated_user=True
        ),
        name='sign_in',
    ),
    path('sign-out/', auth.LogoutView.as_view(), name='sign_out'),
    path(
        'forgot-password/',
        auth.PasswordResetView.as_view(
            template_name='accounts/password_form.html',
            email_template_name='accounts/password_reset_email.txt',
            subject_template_name='accounts/password_reset_subject.txt',
            success_url=reverse_lazy('accounts:password_reset_done'),
            extra_context={'heading': 'Forgot your password?', 'button': 'Email me a link'},
        ),
        name='password_reset',
    ),
    path(
        'forgot-password/sent/',
        # The same words for every email, so nobody can find out who has an account.
        TemplateView.as_view(
            template_name='accounts/message.html',
            extra_context={
                'heading': 'Check your email',
                'text': 'If that email has an account with a password, we sent it a link.',
            },
        ),
        name='password_reset_done',
    ),
    path(
        'choose-password/<uidb64>/<token>/',
        auth.PasswordResetConfirmView.as_view(
            template_name='accounts/password_form.html',
            success_url=reverse_lazy('accounts:password_reset_complete'),
            extra_context={'heading': 'Choose your password', 'button': 'Save password'},
        ),
        name='password_reset_confirm',
    ),
    path(
        'choose-password/done/',
        TemplateView.as_view(
            template_name='accounts/message.html',
            extra_context={'heading': 'Password saved', 'text': 'You can sign in now.'},
        ),
        name='password_reset_complete',
    ),
]
