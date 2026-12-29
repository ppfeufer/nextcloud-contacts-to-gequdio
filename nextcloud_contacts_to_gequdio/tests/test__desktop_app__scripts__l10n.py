"""
Tests for desktop localization helpers.
"""

# Nextcloud Contacts to GEQUDIO
from nextcloud_contacts_to_gequdio.desktop_app.scripts.l10n import L10n
from nextcloud_contacts_to_gequdio.tests import NoSocketsTests


class TestL10nLocaleTerritory(NoSocketsTests):
    """
    Test cases for L10n.locale_territory.
    """

    def test_locale_territory_prefers_region_suffix(self):
        """
        Test that regional locale suffixes take precedence over language-only defaults.

        :return: None
        """

        assert L10n.locale_territory("de_AT") == "AT"
        assert L10n.locale_territory("uk_UA") == "UA"

    def test_language_only_locale_uses_default_country(self):
        """
        Test that language-only locales use the default country mapping.

        :return: None
        """

        assert L10n.locale_territory("de") == "DE"
        assert L10n.locale_territory("es") == "ES"
        assert L10n.locale_territory("uk") == "UA"

    def test_language_territories_use_language_and_region_codes(self):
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

    def test_czech_plural_forms_include_decimal_and_four_forms(self):
        """
        Test that the Czech locale uses the decimal-aware four-form plural expression.

        :return: None
        """

        assert L10n.plural_forms("cs_CZ") == (
            "nplurals=3; " "plural=(n == 1 ? 0 : n >= 2 && n <= 4 ? 1 : 2);"
        )

    def test_ukrainian_plural_forms_have_four_forms(self):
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

    def test_pot_contains_ngettext_plural_entry(self, tmp_path):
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
