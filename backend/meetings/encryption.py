"""Locks secret keys before they are saved, so a copied database file does not reveal them."""

import base64

from cryptography.fernet import Fernet, InvalidToken
from django.db import models
from django.utils.crypto import salted_hmac


def _lock():
    # The key is made from SECRET_KEY in .env, which is never stored in the database.
    key = salted_hmac('meetings.encryption', 'v1', algorithm='sha256').digest()
    return Fernet(base64.urlsafe_b64encode(key))


class SecretField(models.TextField):
    """Text that our code can read, but that is locked (encrypted) in the database."""

    def get_prep_value(self, value):
        value = super().get_prep_value(value)
        return _lock().encrypt(value.encode()).decode() if value else ''

    def from_db_value(self, value, expression, connection):
        try:
            return _lock().decrypt(value.encode()).decode() if value else ''
        except InvalidToken:
            return ''  # SECRET_KEY was changed, so the account must be connected again.
