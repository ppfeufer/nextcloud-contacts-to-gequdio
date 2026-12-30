"""
Tests for desktop localization helpers.
"""

# Standard Library
from pathlib import Path

# Third Party
import pytest

# Nextcloud Contacts to GEQUDIO
import nextcloud_contacts_to_gequdio.desktop_app.scripts.l10n as l10n_module
from nextcloud_contacts_to_gequdio.desktop_app.scripts.l10n import L10n
from nextcloud_contacts_to_gequdio.tests import NoSocketsTests


class TestL10nLocaleTerritory(NoSocketsTests):
    """
    Test cases for L10n.locale_territory.
    """

    def test_locale_territory_prefers_region_suffix(self) -> None:
        """
        Test that regional locale suffixes take precedence over language-only defaults.

        :return: None
        """

        assert L10n.locale_territory("de_AT") == "AT"
        assert L10n.locale_territory("uk_UA") == "UA"

    def test_language_only_locale_uses_default_country(self) -> None:
        """
        Test that language-only locales use the default country mapping.

        :return: None
        """

        assert L10n.locale_territory("de") == "DE"
        assert L10n.locale_territory("es") == "ES"
        assert L10n.locale_territory("uk") == "UA"

    def test_language_territories_use_language_and_region_codes(self) -> None:
        """
        Test that language-only and regional locales resolve to mapped territory codes.

        :return: None
        """

        assert L10n.locale_territory("uk") == "UA"
        assert L10n.locale_territory("uk_UA") == "UA"
        assert L10n.locale_territory("de") == "DE"
        assert L10n.locale_territory("de_AT") == "AT"


class TestL10nPluralForms(NoSocketsTests):
    """
    Test cases for L10n.plural_forms.
    """

    def test_czech_plural_forms_include_decimal_and_four_forms(self) -> None:
        """
        Test that the Czech locale uses the decimal-aware four-form plural expression.

        :return: None
        """

        assert L10n.plural_forms("cs_CZ") == (
            "nplurals=3; " "plural=(n == 1 ? 0 : n >= 2 && n <= 4 ? 1 : 2);"
        )

    def test_ukrainian_plural_forms_have_four_forms(self) -> None:
        """
        Test that the Ukrainian locale uses its locale-specific four-form plural expression.

        :return: None
        """

        assert L10n.plural_forms("uk_UA") == (
            "nplurals=3; "
            "plural=n % 10 == 1 && n % 100 != 11 ? 0 : "
            "n % 10 >= 2 && n % 10 <= 4 && "
            "(n % 100 < 12 || n % 100 > 14) ? 1 : 2;"
        )


class TestL10nExtractStrings(NoSocketsTests):
    """
    Test cases for L10n.extract_strings.
    """

    def test_pot_contains_ngettext_plural_entry(self, tmp_path: Path) -> None:
        """
        Test that POT extraction includes plural entries for ngettext calls.

        :param tmp_path: pytest temporary path fixture.
        :return: None
        """

        source_file = tmp_path / "desktop.py"
        source_file.write_text(
            'ngettext("Created {count} contact", '
            '"Created {count} contacts", count)\n',
            encoding="utf-8",
        )

        assert L10n.extract_strings(source_file) == [
            (
                "Created {count} contact",
                [1],
                "Created {count} contacts",
            )
        ]


class TestL10nUsesPythonBraceFormat(NoSocketsTests):
    """
    Test cases for L10n.uses_python_brace_format.
    """

    def test_detects_replacement_fields(self) -> None:
        """
        Test that Python replacement fields are detected.

        :return: None
        """

        assert L10n.uses_python_brace_format("Hello {name}") is True
        assert L10n.uses_python_brace_format("Hello {{name}}") is False
        assert L10n.uses_python_brace_format("Hello name") is False
        assert L10n.uses_python_brace_format("Hello {}") is False
        assert L10n.uses_python_brace_format("Hello {0}") is False


class TestL10nGeneratePot(NoSocketsTests):
    """
    Test cases for L10n.generate_pot.
    """

    def test_adds_python_brace_format_comment(
        self,
        tmp_path: Path,
        monkeypatch: pytest.MonkeyPatch,
    ) -> None:
        """
        Test that brace-formatted messages get the gettext flag.

        :param tmp_path: pytest temporary path fixture.
        :param monkeypatch: pytest monkeypatch fixture.
        :return: None
        """

        desktop_root = tmp_path / "desktop_app"
        desktop_root.mkdir()
        source_file = desktop_root / "desktop.py"
        source_file.write_text(
            '_("Plain message")\n'
            '_("Hello {name}")\n'
            'ngettext("Created {count} contact", '
            '"Created {count} contacts", count)\n',
            encoding="utf-8",
        )

        monkeypatch.setattr(l10n_module, "DESKTOP_ROOT", desktop_root)
        monkeypatch.setattr(l10n_module, "L10N_ROOT", tmp_path / "l10n")

        pot_file = L10n.generate_pot()
        pot_text = pot_file.read_text(encoding="utf-8")

        assert '#, python-brace-format\nmsgid "Hello {name}"' in pot_text
        assert '#, python-brace-format\nmsgid "Created {count} contact"' in pot_text
        assert 'msgid "Plain message"\nmsgstr ""' in pot_text
