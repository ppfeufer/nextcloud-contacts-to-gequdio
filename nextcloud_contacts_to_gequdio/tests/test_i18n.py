"""
Tests for desktop internationalization helpers.
"""

# Standard Library
from pathlib import Path
from unittest.mock import Mock, patch

# Third Party
import pytest

# Nextcloud Contacts to GEQUDIO
from nextcloud_contacts_to_gequdio.desktop_app import i18n


def create_catalog(locale_directory, locale_name):
    """
    Creates a mock gettext catalog file for the specified locale.

    :param locale_directory:
    :param locale_name:
    :return:
    """

    catalog = (
        locale_directory
        / locale_name
        / "LC_MESSAGES"
        / f"{i18n.I18n.GETTEXT_DOMAIN}.mo"
    )
    catalog.parent.mkdir(parents=True)
    catalog.write_bytes(b"catalog")


def clears_locale_environment(monkeypatch):
    """
    Clears the locale environment variables that influence gettext catalog selection.

    :param monkeypatch:
    :return:
    """

    for variable in ("LANGUAGE", "LC_ALL", "LC_MESSAGES", "LANG"):
        monkeypatch.delenv(variable, raising=False)


class TestNormalizeLocale:
    """
    Tests for the _normalize_locale function.
    """

    @pytest.mark.parametrize(
        ("locale_name", "expected"),
        [
            ("de_DE", "de_DE"),
            ("de-DE", "de_DE"),
            ("  de_DE  ", "de_DE"),
            ("de_DE.UTF-8", "de_DE"),
            ("de_DE@euro", "de_DE"),
            ("de-DE.UTF-8@euro", "de_DE"),
            ("en", "en"),
            ("", ""),
            ("   ", ""),
        ],
    )
    def test_normalizes_locale_for_gettext_lookup(self, locale_name, expected):
        """
        Locale strings are normalized for gettext catalog lookup.

        :param locale_name:
        :param expected:
        :return:
        """

        assert i18n.I18n.normalize_locale(locale_name) == expected


class TestSystemLanguages:
    """
    Tests for the system_languages function.
    """

    def test_returns_language_catalogs_in_preference_order(self, monkeypatch, tmp_path):
        """
        Tests that system_languages returns language catalogs in the correct preference order.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        clears_locale_environment(monkeypatch)
        monkeypatch.setenv("LANGUAGE", "de_DE:uk_UA")
        monkeypatch.setenv("LC_ALL", "es_ES")
        create_catalog(tmp_path, "de_DE")
        create_catalog(tmp_path, "uk_UA")
        create_catalog(tmp_path, "es_ES")
        monkeypatch.setattr(i18n.I18n, "locale_directory", lambda _self: tmp_path)

        assert i18n.I18n().system_languages() == ["de_DE", "uk_UA", "es_ES"]

    def test_falls_back_to_the_language_catalog(self, monkeypatch, tmp_path):
        """
        Tests that system_languages falls back to the language catalog when the regional catalog is not available.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        clears_locale_environment(monkeypatch)
        monkeypatch.setenv("LANGUAGE", "sr_RS")
        create_catalog(tmp_path, "sr")
        monkeypatch.setattr(i18n.I18n, "locale_directory", lambda _self: tmp_path)

        assert i18n.I18n().system_languages() == ["sr"]

    def test_prefers_exact_regional_catalog_over_language_catalog(
        self, monkeypatch, tmp_path
    ):
        """
        Tests that system_languages prefers the exact regional catalog over the language catalog when both are available.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        clears_locale_environment(monkeypatch)
        monkeypatch.setenv("LANGUAGE", "sr_RS")
        create_catalog(tmp_path, "sr_RS")
        create_catalog(tmp_path, "sr")
        monkeypatch.setattr(i18n.I18n, "locale_directory", lambda _self: tmp_path)

        assert i18n.I18n().system_languages() == ["sr_RS", "sr"]

    def test_normalizes_language_environment_entries(self, monkeypatch, tmp_path):
        """
        Tests that system_languages normalizes language environment entries with extra whitespace and encoding information.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        clears_locale_environment(monkeypatch)
        monkeypatch.setenv("LANGUAGE", " pt-BR.UTF-8@latin : ")
        create_catalog(tmp_path, "pt_BR")
        monkeypatch.setattr(i18n.I18n, "locale_directory", lambda _self: tmp_path)

        assert i18n.I18n().system_languages() == ["pt_BR"]

    def test_reads_locale_variables_when_language_is_unset(self, monkeypatch, tmp_path):
        """
        Tests that system_languages reads locale variables when LANGUAGE is unset.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        clears_locale_environment(monkeypatch)
        monkeypatch.setenv("LC_ALL", "de_DE.UTF-8")
        monkeypatch.setenv("LC_MESSAGES", "fr_FR.UTF-8")
        monkeypatch.setenv("LANG", "es_ES.UTF-8")
        create_catalog(tmp_path, "fr")
        create_catalog(tmp_path, "es")
        monkeypatch.setattr(i18n.I18n, "locale_directory", lambda _self: tmp_path)

        assert i18n.I18n().system_languages() == ["fr", "es"]

    def test_returns_no_languages_without_a_matching_catalog(
        self, monkeypatch, tmp_path
    ):
        """
        Tests that system_languages returns no languages when there is no matching catalog.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        clears_locale_environment(monkeypatch)
        monkeypatch.setenv("LANGUAGE", "de_DE")
        monkeypatch.setattr(i18n.I18n, "locale_directory", lambda _self: tmp_path)

        assert i18n.I18n().system_languages() == []

    def test_ignores_empty_environment_values(self, monkeypatch, tmp_path):
        """
        Tests that system_languages ignores empty environment values.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        clears_locale_environment(monkeypatch)
        monkeypatch.setenv("LANGUAGE", ":   :")
        monkeypatch.setattr(i18n.I18n, "locale_directory", lambda _self: tmp_path)

        assert i18n.I18n().system_languages() == []

    def test_duplicate_locale_candidates_do_not_add_duplicate_entries(
        self, monkeypatch, tmp_path
    ):
        """
        Repeated locale values do not add duplicate catalog candidates.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        clears_locale_environment(monkeypatch)
        monkeypatch.setenv("LANGUAGE", "de_DE:de-DE")
        create_catalog(tmp_path, "de_DE")
        monkeypatch.setattr(i18n.I18n, "locale_directory", lambda _self: tmp_path)

        assert i18n.I18n().system_languages() == ["de_DE"]

    def test_base_catalog_is_added_when_fallback_condition_is_true(
        self, monkeypatch, tmp_path
    ):
        """
        A base-language catalog is added when both parts of the fallback condition are true.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        clears_locale_environment(monkeypatch)
        monkeypatch.setenv("LANGUAGE", "sr_RS")
        monkeypatch.setattr(i18n.I18n, "locale_directory", lambda _self: tmp_path)

        base_catalog = (
            tmp_path / "sr" / "LC_MESSAGES" / f"{i18n.I18n.GETTEXT_DOMAIN}.mo"
        )
        base_catalog_checks = 0

        def catalog_availability(path):
            nonlocal base_catalog_checks
            if path == base_catalog:
                base_catalog_checks += 1
                return base_catalog_checks >= 2
            return False

        monkeypatch.setattr(Path, "is_file", catalog_availability)

        assert i18n.I18n().system_languages() == ["sr"]


class TestLocaleDirectory:
    """
    Tests for the locale_directory function.
    """

    def test_locale_directory_uses_bundled_locale_directory(
        self, monkeypatch, tmp_path
    ):
        """
        A usable bundled locale directory is returned for packaged applications.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        bundled = tmp_path / "bundle"
        locale_directory = (
            bundled / "nextcloud_contacts_to_gequdio" / "desktop_app" / "l10n"
        )
        locale_directory.mkdir(parents=True)
        monkeypatch.setattr(i18n.sys, "_MEIPASS", str(bundled), raising=False)

        assert i18n.I18n().locale_directory() == locale_directory

    @pytest.mark.parametrize("bundled_path_exists", [False, True])
    def test_locale_directory_falls_back_when_bundle_directory_is_unavailable(
        self, monkeypatch, tmp_path, bundled_path_exists
    ):
        """
        Missing or non-directory bundled locale paths fall back to the source locale directory.

        :param monkeypatch:
        :param tmp_path:
        :param bundled_path_exists:
        :return:
        """

        bundled = tmp_path / "bundle"
        if bundled_path_exists:
            bundled_locale_directory = (
                bundled / "nextcloud_contacts_to_gequdio" / "desktop_app" / "l10n"
            )
            bundled_locale_directory.parent.mkdir(parents=True)
            bundled_locale_directory.write_text("not a directory", encoding="utf-8")

        monkeypatch.setattr(i18n.sys, "_MEIPASS", str(bundled), raising=False)
        source_file = tmp_path / "source" / "i18n.py"
        monkeypatch.setattr(i18n, "__file__", str(source_file))

        assert i18n.I18n().locale_directory() == source_file.resolve().parent / "l10n"

    def test_locale_directory_falls_back_without_bundled_path(
        self, monkeypatch, tmp_path
    ):
        """
        A source installation without PyInstaller metadata uses the source locale directory.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        monkeypatch.setattr(i18n.sys, "_MEIPASS", "", raising=False)
        source_file = tmp_path / "source" / "i18n.py"
        monkeypatch.setattr(i18n, "__file__", str(source_file))

        assert i18n.I18n().locale_directory() == source_file.resolve().parent / "l10n"


class TestAvailableLanguages:
    """
    Tests for the available_languages function.
    """

    def test_available_languages_returns_sorted_catalog_locales(
        self, monkeypatch, tmp_path
    ):
        """
        Available locale identifiers are sorted alphabetically.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        create_catalog(tmp_path, "uk")
        create_catalog(tmp_path, "de")
        monkeypatch.setattr(i18n.I18n, "locale_directory", lambda _self: tmp_path)

        assert i18n.I18n().available_languages() == ["de", "uk"]

    def test_available_languages_ignores_directories_without_catalogs(
        self, monkeypatch, tmp_path
    ):
        """
        Locale directories without a matching MO catalog are ignored.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        (tmp_path / "fr").mkdir()
        (tmp_path / "de" / "LC_MESSAGES").mkdir(parents=True)
        (tmp_path / "de" / "LC_MESSAGES" / "other.mo").write_bytes(b"catalog")
        monkeypatch.setattr(i18n.I18n, "locale_directory", lambda _self: tmp_path)

        assert i18n.I18n().available_languages() == []

    def test_available_languages_ignores_catalog_files_outside_locale_directories(
        self, monkeypatch, tmp_path
    ):
        """
        MO files outside a locale directory are not reported as languages.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        (tmp_path / f"{i18n.I18n.GETTEXT_DOMAIN}.mo").write_bytes(b"catalog")
        monkeypatch.setattr(i18n.I18n, "locale_directory", lambda _self: tmp_path)

        assert i18n.I18n().available_languages() == []

    def test_available_languages_returns_empty_list_for_empty_directory(
        self, monkeypatch, tmp_path
    ):
        """
        An empty locale directory has no available languages.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        monkeypatch.setattr(i18n.I18n, "locale_directory", lambda _self: tmp_path)

        assert i18n.I18n().available_languages() == []

    def test_available_languages_includes_each_locale_only_once(
        self, monkeypatch, tmp_path
    ):
        """
        A locale with an available catalog is returned once.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        create_catalog(tmp_path, "de")
        monkeypatch.setattr(i18n.I18n, "locale_directory", lambda _self: tmp_path)

        assert i18n.I18n().available_languages() == ["de"]


class TestInstallTranslation:
    """
    Tests for the install_translation function.
    """

    def test_installs_detected_languages(self, monkeypatch, tmp_path):
        """
        The detected language list is used to load and install a gettext translation.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        translation = Mock()
        monkeypatch.setattr(
            i18n.I18n, "system_languages", lambda _self: ["de_DE", "de"]
        )
        monkeypatch.setattr(i18n.I18n, "locale_directory", lambda _self: tmp_path)

        with patch.object(
            i18n.gettext, "translation", return_value=translation
        ) as load:
            result = i18n.I18n().install_translation()

        load.assert_called_once_with(
            i18n.I18n.GETTEXT_DOMAIN,
            localedir=str(tmp_path),
            languages=["de_DE", "de"],
            fallback=True,
        )
        translation.install.assert_called_once_with()
        assert result is translation

    def test_installs_with_default_language_selection_when_none_are_detected(
        self, monkeypatch, tmp_path
    ):
        """
        No detected languages are passed as None so gettext uses its default selection.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        translation = Mock()
        monkeypatch.setattr(i18n.I18n, "system_languages", lambda _self: [])
        monkeypatch.setattr(i18n.I18n, "locale_directory", lambda _self: tmp_path)

        with patch.object(
            i18n.gettext, "translation", return_value=translation
        ) as load:
            result = i18n.I18n().install_translation()

        load.assert_called_once_with(
            i18n.I18n.GETTEXT_DOMAIN,
            localedir=str(tmp_path),
            languages=None,
            fallback=True,
        )
        translation.install.assert_called_once_with()
        assert result is translation

    def test_returns_the_fallback_translation_when_catalog_loading_is_unavailable(
        self, monkeypatch, tmp_path
    ):
        """
        gettext fallback remains enabled and the returned fallback object is installed.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        fallback_translation = Mock()
        monkeypatch.setattr(i18n.I18n, "system_languages", lambda _self: ["fr"])
        monkeypatch.setattr(i18n.I18n, "locale_directory", lambda _self: tmp_path)

        with patch.object(
            i18n.gettext,
            "translation",
            return_value=fallback_translation,
        ) as load:
            result = i18n.I18n().install_translation()

        load.assert_called_once_with(
            i18n.I18n.GETTEXT_DOMAIN,
            localedir=str(tmp_path),
            languages=["fr"],
            fallback=True,
        )
        fallback_translation.install.assert_called_once_with()
        assert result is fallback_translation


class TestInstallLanguage:
    """
    Tests for the install_language function.
    """

    def test_install_language_selects_english_without_loading_catalog(
        self, monkeypatch
    ):
        """
        English uses an empty null translation and does not require a catalog.

        :param monkeypatch:
        :return:
        """

        null_translation = Mock()

        with patch.object(
            i18n.gettext, "NullTranslations", return_value=null_translation
        ) as null:
            monkeypatch.setattr(
                i18n.I18n, "available_languages", lambda _self: ["de", "uk"]
            )
            monkeypatch.setattr(i18n.gettext, "translation", Mock())

            result = i18n.I18n().install_language("en")

        null.assert_called_once_with()
        i18n.gettext.translation.assert_not_called()
        null_translation.install.assert_called_once_with()
        assert result is null_translation

    def test_install_language_uses_null_translation_for_unavailable_locale(
        self, monkeypatch
    ):
        """
        An unavailable selected locale falls back to a null translation.

        :param monkeypatch:
        :return:
        """

        null_translation = Mock()

        with patch.object(
            i18n.gettext, "NullTranslations", return_value=null_translation
        ) as null:
            monkeypatch.setattr(
                i18n.I18n, "available_languages", lambda _self: ["de", "uk"]
            )
            monkeypatch.setattr(i18n.gettext, "translation", Mock())

            result = i18n.I18n().install_language("fr")

        null.assert_called_once_with()
        i18n.gettext.translation.assert_not_called()
        null_translation.install.assert_called_once_with()
        assert result is null_translation

    def test_install_language_loads_available_selected_locale(
        self, monkeypatch, tmp_path
    ):
        """
        An available selected locale is loaded from the locale directory.

        :param monkeypatch:
        :param tmp_path:
        :return:
        """

        translation = Mock()
        monkeypatch.setattr(
            i18n.I18n, "available_languages", lambda _self: ["de", "uk"]
        )
        monkeypatch.setattr(i18n.I18n, "locale_directory", lambda _self: tmp_path)

        with patch.object(
            i18n.gettext, "translation", return_value=translation
        ) as load:
            result = i18n.I18n().install_language("de")

        load.assert_called_once_with(
            i18n.I18n.GETTEXT_DOMAIN,
            localedir=str(tmp_path),
            languages=["de"],
            fallback=True,
        )
        translation.install.assert_called_once_with()
        assert result is translation


class TestLanguageName:
    """
    Tests for the language_name function.
    """

    def test_language_name_returns_english_for_english_locale(self):
        """
        The English locale has a stable English display name.

        :return:
        """

        assert i18n.I18n.language_name("en") == "English"

    def test_language_name_returns_locale_display_name(self, monkeypatch):
        """
        A recognized locale resolves to a display name in its own locale.

        :param monkeypatch:
        :return:
        """

        locale = Mock()
        locale.get_display_name.return_value = "Deutsch"

        with patch.object(i18n.Locale, "parse", return_value=locale) as parse:
            assert i18n.I18n.language_name("de-DE") == "Deutsch"

        parse.assert_called_once_with("de_DE", sep="_")
        locale.get_display_name.assert_called_once_with(locale)

    def test_language_name_falls_back_when_display_name_is_empty(self, monkeypatch):
        """
        A locale without a display name falls back to its identifier.

        :param monkeypatch:
        :return:
        """

        locale = Mock()
        locale.get_display_name.return_value = ""

        with patch.object(i18n.Locale, "parse", return_value=locale):
            assert i18n.I18n.language_name("de_AT") == "de_AT"

    def test_language_name_falls_back_for_unknown_locale(self, monkeypatch):
        """
        An unknown locale identifier is returned unchanged.

        :param monkeypatch:
        :return:
        """

        with patch.object(
            i18n.Locale,
            "parse",
            side_effect=i18n.UnknownLocaleError("xx_XX"),
        ):
            assert i18n.I18n.language_name("xx-XX") == "xx-XX"

    def test_language_name_falls_back_for_lookup_error(self, monkeypatch):
        """
        Locale display-name lookup failures preserve the locale identifier.

        :param monkeypatch:
        :return:
        """

        with patch.object(i18n.Locale, "parse", side_effect=LookupError):
            assert i18n.I18n.language_name("invalid") == "invalid"
