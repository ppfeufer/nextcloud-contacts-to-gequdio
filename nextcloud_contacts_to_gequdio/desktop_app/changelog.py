"""
Shared changelog parsing helpers.
"""

# Standard Library
import html as html_lib
import re
from pathlib import Path

# Third Party
from PySide6.QtGui import QTextDocument


class ChangelogParser:
    """
    Parse changelog releases and render Markdown notes for Qt.
    """

    SAFE_LINK_PROTOCOL = re.compile(r"^(?:https?:|mailto:|#|/)", re.IGNORECASE)
    INLINE_LINK = re.compile(r"\[([^]\n]+)]\(([^)\s]+)\)")
    HTML_TAG = re.compile(r"<[^>\n]*>")

    @staticmethod
    def _escape_html_tag(match: re.Match[str]) -> str:
        """
        Escape HTML tags to prevent injection.

        :param match: Regex match for an HTML tag.
        :return: Escaped HTML tag text.
        """

        return html_lib.escape(match.group(0))

    def _sanitize_inline_link(self, match: re.Match[str]) -> str:
        """
        Sanitize inline Markdown links to prevent unsafe URLs.

        :param match: Regex match for an inline Markdown link.
        :return: Safe Markdown link or escaped label text.
        """

        url = match.group(2)

        if self.SAFE_LINK_PROTOCOL.match(url):
            return match.group(0)

        return html_lib.escape(match.group(1))

    def markdown_to_html(self, text: str) -> str:
        """
        Render inline changelog Markdown as HTML.

        :param text: Inline Markdown text.
        :return: HTML formatted text.
        """

        text = self.HTML_TAG.sub(self._escape_html_tag, text)
        text = self.INLINE_LINK.sub(self._sanitize_inline_link, text)

        document = QTextDocument()
        document.setMarkdown(text)
        html = document.toHtml()
        body_match = re.search(r"<body[^>]*>(.*)</body>", html, re.DOTALL)
        rendered = body_match.group(1).strip() if body_match else ""
        paragraph_match = re.fullmatch(r"<p[^>]*>(.*)</p>", rendered, re.DOTALL)

        return paragraph_match.group(1).strip() if paragraph_match else rendered

    @staticmethod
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
            rf"^## \[{re.escape(version)}] - ([0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}})",
            text,
            re.MULTILINE,
        )

        return date_match.group(1) if date_match else "", sections
