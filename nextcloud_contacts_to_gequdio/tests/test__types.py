"""
Test cases for the nextcloud_to_gequdio.types module.
"""

# Nextcloud Contacts to GEQUDIO
from nextcloud_contacts_to_gequdio.tests import NoSocketsTests
from nextcloud_contacts_to_gequdio.types import NextcloudSettings


class TestNextcloudSettings(NoSocketsTests):
    """
    Test cases for the NextcloudSettings TypedDict.
    """

    def test_defines_all_connection_settings(self) -> None:
        """
        Test that the NextcloudSettings TypedDict defines all expected connection settings.

        :return: None
        """

        settings: NextcloudSettings = {
            "url": "https://nextcloud.example.com",
            "username": "Jean Luc Picard",
            "password": "enterprise",
            "addressbook": "contacts",
            "verify_ssl": True,
        }

        assert set(settings) == {
            "url",
            "username",
            "password",
            "addressbook",
            "verify_ssl",
        }

    def test_declares_all_fields_as_required(self) -> None:
        """
        Test that every connection setting is required in the TypedDict.

        :return: None
        """

        assert NextcloudSettings.__required_keys__ == {
            "url",
            "username",
            "password",
            "addressbook",
            "verify_ssl",
        }
        assert NextcloudSettings.__optional_keys__ == set()

    def test_accepts_missing_optional_url(self) -> None:
        """
        Test that the URL field can be None in the connection settings.

        :return: None
        """

        settings: NextcloudSettings = {
            "url": None,
            "username": "Jean Luc Picard",
            "password": "enterprise",
            "addressbook": "contacts",
            "verify_ssl": False,
        }

        assert settings["url"] is None
        assert settings["verify_ssl"] is False
