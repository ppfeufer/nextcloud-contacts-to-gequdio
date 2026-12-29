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


class I18n:
    """
    Internationalization helpers for the desktop application.
    """

    GETTEXT_DOMAIN = "nextcloud_contacts_to_gequdio_desktop"

    @staticmethod
    def normalize_locale(locale_name: str) -> str:
        """
        Normalize a system locale string for gettext lookup.

        :param locale_name:
        :return:
        """

        locale_name = locale_name.strip()

        if "." in locale_name:
            locale_name = locale_name.split(".", 1)[0]

        if "@" in locale_name:
            locale_name = locale_name.split("@", 1)[0]

        return locale_name.replace("-", "_")

    def locale_directory(self) -> Path:
        """
        Get the directory containing gettext MO catalogs.

        :return:
        """

        bundled_dir = getattr(sys, "_MEIPASS", None)

        if bundled_dir:
            bundled = (
                Path(bundled_dir)
                / "nextcloud_contacts_to_gequdio"
                / "desktop_app"
                / "l10n"
            )

            if bundled.is_dir():
                return bundled

        return Path(__file__).resolve().parent / "l10n"

    def system_languages(self) -> list[str]:
        """
        Get a list of system locale identifiers suitable for gettext.

        :return:
        """

        raw_languages: list[str] = []
        language = os.environ.get("LANGUAGE")

        if language:
            raw_languages.extend(language.split(":"))

        for variable in ("LC_ALL", "LC_MESSAGES", "LANG"):
            locale_name = os.environ.get(variable)

            if locale_name:
                raw_languages.append(locale_name)

        catalog_directory = self.locale_directory()
        candidates: list[str] = []

        for raw_locale in raw_languages:
            locale_name = self.normalize_locale(raw_locale)

            if not locale_name:
                continue

            if locale_name not in candidates:
                candidates.append(locale_name)

            base_locale = locale_name.split("_", 1)[0]

            if base_locale not in candidates:
                candidates.append(base_locale)

        available: list[str] = []

        for locale_name in candidates:
            catalog = (
                catalog_directory
                / locale_name
                / "LC_MESSAGES"
                / f"{self.GETTEXT_DOMAIN}.mo"
            )

            if catalog.is_file():
                available.append(locale_name)

        if not available:
            for locale_name in candidates:
                base_locale = locale_name.split("_", 1)[0]
                catalog = (
                    catalog_directory
                    / base_locale
                    / "LC_MESSAGES"
                    / f"{self.GETTEXT_DOMAIN}.mo"
                )

                if catalog.is_file() and base_locale not in available:
                    available.append(base_locale)

        return available

    def available_languages(self) -> list[str]:
        """
        Get a list of available languages for the desktop application.

        :return:
        """

        directory = self.locale_directory()

        return sorted(
            {
                locale_dir.name
                for locale_dir in directory.iterdir()
                if (locale_dir / "LC_MESSAGES" / f"{self.GETTEXT_DOMAIN}.mo").is_file()
            }
        )

    def install_translation(self) -> gettext.NullTranslations:
        """
        Install translations for the desktop application based on system locale.

        :return:
        """

        languages = self.system_languages()

        translation = gettext.translation(
            self.GETTEXT_DOMAIN,
            localedir=str(self.locale_directory()),
            languages=languages or None,
            fallback=True,
        )
        translation.install()

        return translation

    def install_language(self, locale_name: str) -> gettext.NullTranslations:
        """
        Install translations for a selected locale.

        :param locale_name:
        :return:
        """

        if locale_name == "en":
            translation = gettext.NullTranslations()
        elif locale_name not in self.available_languages():
            translation = gettext.NullTranslations()
        else:
            translation = gettext.translation(
                self.GETTEXT_DOMAIN,
                localedir=str(self.locale_directory()),
                languages=[locale_name],
                fallback=True,
            )

        translation.install()

        return translation

    @staticmethod
    def language_name(locale_name: str) -> str:
        """
        Get a display name for a locale.

        :param locale_name:
        :return:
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
