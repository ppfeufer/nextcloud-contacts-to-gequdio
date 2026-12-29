"""
Fixtures for desktop application tests.
"""

# Third Party
import pytest

# Nextcloud Contacts to GEQUDIO
from nextcloud_contacts_to_gequdio.desktop_app import desktop as desktop_module


@pytest.fixture(scope="module")
def qapplication() -> object:
    """
    Ensure a QApplication instance is available for the tests.

    :return: The shared QApplication instance.
    """

    app = desktop_module.QApplication.instance()

    if app is None:
        app = desktop_module.QApplication([])

    yield app
