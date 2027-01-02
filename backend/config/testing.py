from tempfile import TemporaryDirectory

from django.test.runner import DiscoverRunner
from django.test.utils import override_settings


class Runner(DiscoverRunner):
    """Gives the tests an empty photo folder, so they can never touch the real photos."""

    def setup_test_environment(self, **options):
        super().setup_test_environment(**options)
        self.folder = TemporaryDirectory()
        self.media = override_settings(MEDIA_ROOT=self.folder.name)
        self.media.enable()

    def teardown_test_environment(self, **options):
        self.media.disable()
        self.folder.cleanup()
        super().teardown_test_environment(**options)
