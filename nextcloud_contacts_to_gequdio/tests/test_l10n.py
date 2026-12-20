"""
Tests for desktop localization helpers.
"""

# Nextcloud Contacts to GEQUDIO
from nextcloud_contacts_to_gequdio.desktop_app.scripts.l10n import (
    extract_strings,
    locale_territory,
    plural_forms,
)


def test_locale_territory_prefers_region_suffix():
    """
    Regional locale suffixes take precedence over language-only defaults.

    :return:
    """

    assert locale_territory("de_AT") == "AT"
    assert locale_territory("uk_UA") == "UA"


def test_language_only_locale_uses_default_country():
    """
    Language-only locales use the default country mapping.

    :return:
    """

    assert locale_territory("de") == "DE"
    assert locale_territory("es") == "ES"
    assert locale_territory("uk") == "UA"


def test_czech_plural_forms_include_decimal_and_four_forms():
    """
    Czech must use the decimal-aware four-form plural expression.

    :return:
    """

    assert plural_forms("cs_CZ") == (
        "nplurals=3; " "plural=(n == 1 ? 0 : n >= 2 && n <= 4 ? 1 : 2);"
    )


def test_ukrainian_plural_forms_have_four_forms():
    """
    Ukrainian must use the locale-specific four-form plural expression.

    :return:
    """

    assert plural_forms("uk_UA") == (
        "nplurals=3; "
        "plural=n % 10 == 1 && n % 100 != 11 ? 0 : "
        "n % 10 >= 2 && n % 10 <= 4 && "
        "(n % 100 < 12 || n % 100 > 14) ? 1 : 2;"
    )


def test_language_territories_use_language_and_region_codes():
    """
    Language-only locales use their mapped territory and regional locales use
    the explicit region suffix.

    :return:
    """

    assert locale_territory("uk") == "UA"
    assert locale_territory("uk_UA") == "UA"
    assert locale_territory("de") == "DE"
    assert locale_territory("de_AT") == "AT"


def test_pot_contains_ngettext_plural_entry(tmp_path):
    """
    POT extraction must include msgid_plural and indexed msgstr entries.

    :return:
    """

    source_file = tmp_path / "desktop.py"
    source_file.write_text(
        'ngettext("Created {count} contact", ' '"Created {count} contacts", count)\n',
        encoding="utf-8",
    )

    assert extract_strings(source_file) == [
        (
            "Created {count} contact",
            [1],
            "Created {count} contacts",
        )
    ]
