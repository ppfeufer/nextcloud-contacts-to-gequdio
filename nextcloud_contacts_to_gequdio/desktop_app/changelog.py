"""
Shared changelog parsing helpers.
"""

# Standard Library
import re
from pathlib import Path


def latest_release(
    changelog: Path, version: str
) -> tuple[str, list[tuple[str, list[str]]]]:
    """
    Parse the changelog section for a specific version.

    :param changelog: Path to CHANGELOG.md.
    :param version: Package version to extract.
    :return: Release date and categorized release notes.
    """

    if not changelog.is_file():
        return "", []

    text = changelog.read_text(encoding="utf-8")
    heading = re.search(
        rf"^## \[{re.escape(version)}][^\n]*\n(.*?)(?=^## |\Z)",
        text,
        re.MULTILINE | re.DOTALL,
    )

    if not heading:
        return "", []

    sections: list[tuple[str, list[str]]] = []
    current_section = ""
    current_notes: list[str] = []
    current_note = ""

    for line in heading.group(1).splitlines():
        line = line.strip()

        if line.startswith("#"):
            if current_note:
                current_notes.append(current_note)
                current_note = ""

            if current_section and current_notes:
                sections.append((current_section, current_notes))

            current_section = line.lstrip("#").strip()
            current_notes = []
        elif line.startswith("- "):
            if current_note:
                current_notes.append(current_note)

            current_note = line[2:].strip()
        elif current_note and line:
            current_note += " " + line

    if current_note:
        current_notes.append(current_note)

    if current_section and current_notes:
        sections.append((current_section, current_notes))

    date_match = re.search(
        rf"^## \[{re.escape(version)}\] - ([0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}})",
        text,
        re.MULTILINE,
    )

    return date_match.group(1) if date_match else "", sections
