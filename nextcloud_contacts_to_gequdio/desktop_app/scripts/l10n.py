"""
Generate and compile gettext translation files for the desktop application.
"""

# Standard Library
import argparse
import ast
import shutil
import subprocess
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from string import Formatter

PROJECT_ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PROJECT_ROOT))

try:
    # Third Party
    from babel.core import Locale, UnknownLocaleError, get_global
    from babel.messages.plurals import get_plural
except ImportError:
    Locale = None
    UnknownLocaleError = LookupError
    get_plural = None

# Nextcloud Contacts to GEQUDIO
from nextcloud_contacts_to_gequdio import __github_repo__  # noqa: E402
from nextcloud_contacts_to_gequdio.desktop_app import __weblate_url__  # noqa: E402

DESKTOP_ROOT = PROJECT_ROOT / "nextcloud_contacts_to_gequdio" / "desktop_app"
L10N_ROOT = DESKTOP_ROOT / "l10n"
GETTEXT_DOMAIN = "nextcloud_contacts_to_gequdio_desktop"


class L10n:
    """
    Internationalization helpers for the desktop application.
    """

    @staticmethod
    def uses_python_brace_format(message: str) -> bool:
        """
        Check whether a message contains a Python brace format replacement field.

        :param message: Message text to inspect.
        :return: True if the message contains a replacement field.
        """

        try:
            for _, field_name, _, _ in Formatter().parse(message):
                if not field_name:
                    continue

                base_name = field_name.split(".", 1)[0].split("[", 1)[0]

                if not base_name.isidentifier() or base_name.isdecimal():
                    continue

                return True
        except ValueError:
            return False

        return False

    @staticmethod
    def locale_territory(locale: str) -> str:
        """
        Infer a country/territory code for a locale.

        :param locale: Locale identifier.
        :return: Two-letter territory code or empty string.
        """

        normalized = locale.replace("-", "_")
        parts = normalized.split("_")

        if len(parts) == 2 and len(parts[1]) == 2:
            return parts[1].upper()

        try:
            likely_subtags = get_global("likely_subtags")
            resolved = likely_subtags.get(parts[0].lower())

            if resolved:
                resolved_parts = resolved.split("_")

                if len(resolved_parts) >= 3:
                    territory = resolved_parts[-1]

                    if len(territory) == 2:
                        return territory.upper()

        except (ImportError, KeyError, TypeError):
            pass

        return ""

    @staticmethod
    def locale_name(locale: str) -> str:
        """
        Return a human-readable locale name.

        :param locale: Locale identifier.
        :return: Human-readable language name.
        """

        normalized = locale.replace("-", "_")

        if Locale is not None:
            try:
                babel_locale = Locale.parse(normalized, sep="_")
                display_name = babel_locale.get_display_name("en")

                if display_name:
                    return display_name
            except (UnknownLocaleError, LookupError):
                pass

        base = normalized.split("_", 1)[0]

        return base.upper()

    @staticmethod
    def plural_forms(locale: str) -> str:
        """
        Return gettext Plural-Forms for a locale.

        :param locale: Locale name, optionally with region or encoding suffix.
        :return: GNU gettext Plural-Forms expression.
        """

        if get_plural is None:
            return "nplurals=2; plural=(n != 1);"

        try:
            plural = get_plural(locale.replace("-", "_"))

            return f"nplurals={plural.num_plurals}; plural={plural.plural_expr};"
        except (UnknownLocaleError, LookupError):
            return "nplurals=2; plural=(n != 1);"

    @staticmethod
    def extract_strings(source_file: Path) -> list[tuple[str, list[int], str | None]]:
        """
        Extract literal gettext calls from a Python source file.

        :param source_file: Python file to scan.
        :return: Message strings and source line numbers.
        """

        tree = ast.parse(
            source_file.read_text(encoding="utf-8"), filename=str(source_file)
        )
        strings: list[tuple[str, int, str | None]] = []

        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue

            if not isinstance(node.func, ast.Name):
                continue

            if node.func.id not in ("_", "gettext", "ngettext", "_n"):
                continue

            if not node.args or not isinstance(node.args[0], ast.Constant):
                continue

            if not isinstance(node.args[0].value, str):
                continue

            singular = node.args[0].value
            plural = None

            if node.func.id in ("ngettext", "_n"):
                if len(node.args) < 2 or not isinstance(node.args[1], ast.Constant):
                    continue

                if isinstance(node.args[1].value, str):
                    plural = node.args[1].value

            strings.append((singular, node.lineno, plural))

        grouped: dict[tuple[str, str | None], list[int]] = {}

        for singular, line, plural in sorted(strings, key=lambda item: item[1]):
            key = (singular, plural)
            grouped.setdefault(key, []).append(line)

        return [
            (singular, lines, plural) for (singular, plural), lines in grouped.items()
        ]

    @classmethod
    def generate_pot(cls) -> Path:
        """
        Generate nextcloud_contacts_to_gequdio_desktop.pot from desktop.py.

        :return: Generated POT path.
        """

        source_file = DESKTOP_ROOT / "desktop.py"

        try:
            source_path = source_file.resolve().relative_to(PROJECT_ROOT).as_posix()
        except ValueError:
            source_path = source_file.as_posix()

        output_file = L10N_ROOT / f"{GETTEXT_DOMAIN}.pot"
        L10N_ROOT.mkdir(parents=True, exist_ok=True)

        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M%z")
        year = datetime.now(timezone.utc).strftime("%Y")
        pot_lines = [
            "# Translation template for Nextcloud Contacts to GEQUDIO Desktop App.",
            f"# Copyright (C) {year} Peter Pfeufer",
            "# This file is distributed under the same license as the nextcloud-contacts-to-gequdio package.",
            "# FIRST AUTHOR <EMAIL@ADDRESS>, YEAR.",
            "#",
            'msgid ""',
            'msgstr ""',
            '"Project-Id-Version: Nextcloud Contacts to GEQUDIO\\n"',
            f'"Report-Msgid-Bugs-To: {__weblate_url__}\\n"',
            f'"POT-Creation-Date: {timestamp}\\n"',
            '"PO-Revision-Date: YEAR-MO-DA HO:MI+ZONE\\n"',
            '"Last-Translator: FULL NAME <EMAIL@ADDRESS>\\n"',
            '"Language-Team: LANGUAGE <LL@li.org>\\n"',
            '"Language: \\n"',
            '"MIME-Version: 1.0\\n"',
            '"Content-Type: text/plain; charset=UTF-8\\n"',
            '"Content-Transfer-Encoding: 8bit\\n"',
            '"Plural-Forms: nplurals=2; plural=(n != 1);\\n"',
            f'"X-GitHub-Repository: {__github_repo__}\\n"',
            "",
        ]

        for singular, source_lines, plural in cls.extract_strings(source_file):
            singular_escaped = (
                singular.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
            )
            pot_lines.extend([f"#: {source_path}:{line}" for line in source_lines])

            if cls.uses_python_brace_format(singular) or (
                plural is not None and cls.uses_python_brace_format(plural)
            ):
                pot_lines.append("#, python-brace-format")

            pot_lines.append(f'msgid "{singular_escaped}"')

            if plural is not None:
                plural_escaped = (
                    plural.replace("\\", "\\\\")
                    .replace('"', '\\"')
                    .replace("\n", "\\n")
                )
                pot_lines.extend(
                    [
                        f'msgid_plural "{plural_escaped}"',
                        'msgstr[0] ""',
                        'msgstr[1] ""',
                        "",
                    ]
                )
            else:
                pot_lines.extend(['msgstr ""', ""])

        output_file.write_text("\n".join(pot_lines), encoding="utf-8")

        return output_file

    @classmethod
    def update_translations(cls) -> list[Path]:
        """
        Merge all existing PO catalogs with the current POT template.

        Existing translated msgstr values are preserved by msgmerge.

        :return: Updated PO paths.
        """

        pot_file = cls.generate_pot()
        msgmerge = shutil.which("msgmerge")
        updated = []

        for po_file in sorted(L10N_ROOT.rglob("*.po")):
            if not msgmerge:
                raise SystemExit(
                    "msgmerge is required for l10n-update. "
                    "Install gettext tools (e.g. apt install gettext)."
                )

            subprocess.run(
                [
                    msgmerge,
                    "--update",
                    "--backup=none",
                    "--quiet",
                    str(po_file),
                    str(pot_file),
                ],
                check=True,
            )
            updated.append(po_file)

        return updated

    @classmethod
    def add_language(cls, locale: str) -> Path:
        """
        Add an empty PO catalog for a locale.

        :param locale: Locale name, for example de_DE.
        :return: Created PO path.
        """

        locale = locale.strip().replace("-", "_")

        if not locale or "/" in locale or "\\" in locale:
            raise SystemExit("Invalid language locale.")

        pot_file = cls.generate_pot()
        locale_dir = L10N_ROOT / locale / "LC_MESSAGES"
        locale_dir.mkdir(parents=True, exist_ok=True)
        po_file = locale_dir / f"{GETTEXT_DOMAIN}.po"

        if po_file.exists():
            print(po_file)

            return po_file

        pot_lines = pot_file.read_text(encoding="utf-8").splitlines()
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M%z")
        year = datetime.now(timezone.utc).strftime("%Y")
        language_name = cls.locale_name(locale)
        header = [
            f"# {language_name} translations for Nextcloud Contacts to GEQUDIO Desktop App.",
            f"# Copyright (C) {year} Peter Pfeufer",
            "# This file is distributed under the same license as the nextcloud-contacts-to-gequdio package.",
            "#",
            'msgid ""',
            'msgstr ""',
            '"Project-Id-Version: Nextcloud Contacts to GEQUDIO\\n"',
            f'"Report-Msgid-Bugs-To: {__weblate_url__}\\n"',
            f'"POT-Creation-Date: {timestamp}\\n"',
            '"PO-Revision-Date: YEAR-MO-DA HO:MI+ZONE\\n"',
            '"Last-Translator: FULL NAME <EMAIL@ADDRESS>\\n"',
            f'"Language-Team: {locale} <LL@li.org>\\n"',
            f'"Language: {locale}\\n"',
            '"MIME-Version: 1.0\\n"',
            '"Content-Type: text/plain; charset=UTF-8\\n"',
            '"Content-Transfer-Encoding: 8bit\\n"',
            f'"Plural-Forms: {cls.plural_forms(locale)}\\n"',
            f'"X-GitHub-Repository: {__github_repo__}\\n"',
            "",
        ]

        first_reference = next(
            (index for index, line in enumerate(pot_lines) if line.startswith("#:")),
            len(pot_lines),
        )
        po_file.write_text(
            "\n".join(header + pot_lines[first_reference:]),
            encoding="utf-8",
        )

        cls.add_language_flag(locale)

        print(po_file)

        return po_file

    @classmethod
    def add_language_flag(cls, locale: str) -> Path | None:
        """
        Create or locate a flag SVG for a locale.

        :param locale: Locale identifier.
        :return: Flag SVG path or None.
        """

        territory = cls.locale_territory(locale)

        if not territory:
            return None

        flags_dir = DESKTOP_ROOT / "resources" / "flags"
        flags_dir.mkdir(parents=True, exist_ok=True)
        flag_file = flags_dir / f"{locale.replace('-', '_')}.svg"

        if flag_file.exists():
            return flag_file

        try:
            with urllib.request.urlopen(
                f"https://flagcdn.com/{territory.lower()}.svg",
                timeout=15,
            ) as response:
                flag_file.write_bytes(response.read())
        except Exception as download_error:  # pylint: disable=broad-exception-caught
            print(f"Could not download flag for {locale}: {download_error}")
            language_code = territory[:1]
            flag_file.write_text(
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<svg xmlns="http://www.w3.org/2000/svg" width="32" height="24" viewBox="0 0 32 24">\n'
                f'  <rect width="32" height="24" rx="2" fill="#3b82f6"/> '
                f'  <text x="16" y="17" text-anchor="middle" '
                f'font-family="sans-serif" font-size="12" font-weight="700" fill="#fff">'
                f"{language_code}</text>\n"
                "</svg>\n",
                encoding="utf-8",
            )

        return flag_file

    @classmethod
    def main(cls) -> None:
        """Run gettext POT generation or MO compilation."""

        parser = argparse.ArgumentParser()
        parser.add_argument("action", choices=("pot", "add", "update"))
        parser.add_argument("locale", nargs="?")
        args = parser.parse_args()

        if args.action == "pot":
            print(cls.generate_pot())

        elif args.action == "update":
            updated = cls.update_translations()

            for po_file in updated:
                print(po_file)
        elif not args.locale:
            raise SystemExit("Usage: l10n.py add <locale>")
        else:
            cls.add_language(args.locale)


if __name__ == "__main__":
    L10n.main()
