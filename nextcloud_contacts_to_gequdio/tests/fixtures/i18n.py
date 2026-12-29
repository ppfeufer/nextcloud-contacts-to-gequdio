"""
Helpers for desktop internationalization tests.
"""

# Standard Library
from pathlib import Path

# Third Party
import pytest

# Nextcloud Contacts to GEQUDIO
from nextcloud_contacts_to_gequdio.desktop_app import i18n


def create_catalog(locale_directory: Path, locale_name: str) -> None:
    """
    Create a mock gettext catalog file.

    :param locale_directory: Directory containing locale catalogs.
    :param locale_name: Locale identifier.
    """

    catalog = (
        locale_directory
        / locale_name
        / "LC_MESSAGES"
        / f"{i18n.I18n.GETTEXT_DOMAIN}.mo"
    )
    catalog.parent.mkdir(parents=True)
    catalog.write_bytes(b"catalog")


def clears_locale_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """
    Clear locale environment variables that influence gettext selection.

    :param monkeypatch: pytest monkeypatch fixture.
    """

    for variable in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        monkeypatch.delenv(variable, raising=False)
