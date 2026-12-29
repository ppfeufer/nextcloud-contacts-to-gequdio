"""
Fixtures for Nextcloud WebDAV client tests.
"""

# Standard Library
from unittest.mock import Mock

# Third Party
import pytest

# Nextcloud Contacts to GEQUDIO
from nextcloud_contacts_to_gequdio.nextcloud_to_gequdio import NextcloudWebDAVClient


@pytest.fixture
def mock_client_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Mock the Nextcloud WebDAV client settings loader.

    :param monkeypatch: pytest monkeypatch fixture.
    """

    monkeypatch.setattr(
        NextcloudWebDAVClient,
        "load_settings",
        Mock(
            return_value={
                "url": "https://example.com",
                "username": "user",
                "password": "pass",
                "addressbook": "contacts",
                "verify_ssl": True,
            }
        ),
    )
