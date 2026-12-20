"""
Internationalization helpers for the desktop application.
"""

# Standard Library
import gettext
import os
import sys
from pathlib import Path

# Third Party
from babel.core import Locale, UnknownLocaleError

GETTEXT_DOMAIN = "nextcloud_contacts_to_gequdio_desktop"


def _normalize_locale(locale_name: str) -> str:
    """
    Normalize a system locale string for gettext lookup.

    :param locale_name: Environment locale value.
    :return: Locale identifier.
    """

    locale_name = locale_name.strip()
    if "." in locale_name:
        locale_name = locale_name.split(".", 1)[0]
    if "@" in locale_name:
        locale_name = locale_name.split("@", 1)[0]

    return locale_name.replace("-", "_")


def system_languages() -> list[str]:
    """
    Get normalized system languages that have available MO catalogs.

    :return: Ordered gettext language candidates.
    """

    raw_languages = []
    language = os.environ.get("LANGUAGE")
    if language:
        raw_languages.extend(language.split(":"))

    for variable in ("LC_ALL", "LC_MESSAGES", "LANG"):
        locale_name = os.environ.get(variable)
        if locale_name:
            raw_languages.append(locale_name)

    catalog_directory = locale_directory()
    candidates = []

    for raw_locale in raw_languages:
        locale_name = _normalize_locale(raw_locale)
        if not locale_name:
            continue

        if locale_name not in candidates:
            candidates.append(locale_name)

        base_locale = locale_name.split("_", 1)[0]
        if base_locale not in candidates:
            candidates.append(base_locale)

    available = []
    for locale_name in candidates:
        catalog = (
            catalog_directory / locale_name / "LC_MESSAGES" / f"{GETTEXT_DOMAIN}.mo"
        )
        if catalog.is_file():
            available.append(locale_name)

    if not available:
        for locale_name in candidates:
            base_locale = locale_name.split("_", 1)[0]
            catalog = (
                catalog_directory / base_locale / "LC_MESSAGES" / f"{GETTEXT_DOMAIN}.mo"
            )
            if catalog.is_file() and base_locale not in available:
                available.append(base_locale)

    return available


def locale_directory() -> Path:
    """
    Locate the desktop application's gettext locale directory.

    :return: Locale directory path.
    """

    bundled_dir = getattr(sys, "_MEIPASS", None)
    if bundled_dir:
        bundled = (
            Path(bundled_dir) / "nextcloud_contacts_to_gequdio" / "desktop_app" / "l10n"
        )
        if bundled.is_dir():
            return bundled

    return Path(__file__).resolve().parent / "l10n"


def available_languages() -> list[str]:
    """
    List locale identifiers that have an available MO catalog.

    :return: Sorted locale identifiers.
    """

    directory = locale_directory()
    return sorted(
        {
            locale_dir.name
            for locale_dir in directory.iterdir()
            if (locale_dir / "LC_MESSAGES" / f"{GETTEXT_DOMAIN}.mo").is_file()
        }
    )


def install_translation() -> gettext.NullTranslations:
    """
    Install the desktop application's gettext translation.

    :return: Translation object.
    """

    languages = system_languages()

    translation = gettext.translation(
        GETTEXT_DOMAIN,
        localedir=str(locale_directory()),
        languages=languages or None,
        fallback=True,
    )
    translation.install()

    return translation


def install_language(locale_name: str) -> gettext.NullTranslations:
    """
    Install translations for a selected locale.

    :param locale_name: Locale identifier.
    :return: Translation object.
    """

    if locale_name == "en":
        translation = gettext.NullTranslations()
    elif locale_name not in available_languages():
        translation = gettext.NullTranslations()
    else:
        translation = gettext.translation(
            GETTEXT_DOMAIN,
            localedir=str(locale_directory()),
            languages=[locale_name],
            fallback=True,
        )

    translation.install()
    return translation


def language_name(locale_name: str) -> str:
    """
    Get a display name for a locale.

    :param locale_name: Locale identifier.
    :return: User-facing language name.
    """

    if locale_name == "en":
        return "English"

    try:
        locale = Locale.parse(
            locale_name.replace("-", "_"),
            sep="_",
        )
        display_name = locale.get_display_name(locale)
        if display_name:
            return display_name
    except (UnknownLocaleError, LookupError):
        pass

    return locale_name
