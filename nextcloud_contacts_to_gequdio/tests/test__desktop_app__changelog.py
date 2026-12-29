"""
Test cases for the nextcloud_contacts_to_gequdio.desktop_app.changelog module.
"""

# Standard Library
import re

# Nextcloud Contacts to GEQUDIO
from nextcloud_contacts_to_gequdio.desktop_app.changelog import ChangelogParser
from nextcloud_contacts_to_gequdio.tests import NoSocketsTests

changelog_parser = ChangelogParser()


class TestChangelogParserMarkdownToHtml(NoSocketsTests):
    """
    Test cases for inline changelog Markdown rendering.
    """

    def test_renders_inline_markdown_and_escapes_html(self):
        """
        Test that inline Markdown is correctly rendered to HTML and that HTML is escaped.

        :return: None
        """

        result = changelog_parser.markdown_to_html(
            "[README](https://example.com) with **bold**, *italic*, "
            "~~old~~, `ValueError` and <tag>"
        )

        assert 'href="https://example.com"' in result
        assert "README" in result
        assert "font-weight:700" in result
        assert "font-style:italic" in result
        assert "text-decoration: line-through" in result
        assert "ValueError" in result
        assert "&lt;tag&gt;" in result

    def test_rejects_non_external_link_protocols(self):
        """
        Test that non-external link protocols are rejected.

        :return: None
        """

        result = changelog_parser.markdown_to_html("[Unsafe](javascript:alert(1))")

        assert "<a " not in result


class TestChangelogParserLatestRelease(NoSocketsTests):
    """
    Test cases for latest_release.
    """

    def test_parses_dated_release_with_multiple_sections_and_multiline_notes(
        self, tmp_path
    ):
        """
        Test parsing of a dated release with multiple sections and multiline notes.

        :param tmp_path: Temporary path provided by pytest.
        :return: None
        """

        changelog = tmp_path / "CHANGELOG.md"
        changelog.write_text(
            "# Changelog\n\n"
            "## [1.2.3] - 2026-12-18\n"
            "### Added\n"
            "- Added contact export\n"
            "  in XML format\n"
            "- Added configurable settings\n\n"
            "### Fixed\n"
            "- Fixed duplicate entries\n\n"
            "## [1.2.2] - 2026-12-01\n"
            "### Added\n"
            "- Older feature\n",
            encoding="utf-8",
        )

        date, sections = changelog_parser.latest_release(changelog, "1.2.3")

        assert date == "2026-12-18"
        assert sections == [
            (
                "Added",
                ["Added contact export in XML format", "Added configurable settings"],
            ),
            ("Fixed", ["Fixed duplicate entries"]),
        ]

    def test_ignores_missing_changelog_file(self, tmp_path):
        """
        Test that the function returns empty values when the changelog file is missing.

        :param tmp_path: Temporary path provided by pytest.
        :return: None
        """

        changelog = tmp_path / "missing.md"

        assert changelog_parser.latest_release(changelog, "1.2.3") == ("", [])

    def test_ignores_release_version_that_is_not_present(self, tmp_path):
        """
        Test that the function returns empty values when the specified release version is not present.

        :param tmp_path: Temporary path provided by pytest.
        :return: None
        """

        changelog = tmp_path / "CHANGELOG.md"
        changelog.write_text(
            "## [1.2.2] - 2026-12-01\n" "### Fixed\n" "- Older fix\n",
            encoding="utf-8",
        )

        assert changelog_parser.latest_release(changelog, "1.2.3") == ("", [])

    def test_returns_empty_date_when_heading_has_no_dated_format(self, tmp_path):
        """
        Test that the function returns an empty date when the heading has no dated format.

        :param tmp_path: Temporary path provided by pytest.
        :return: None
        """

        changelog = tmp_path / "CHANGELOG.md"
        changelog.write_text(
            "## [1.2.3]\n" "### Added\n" "- New feature\n",
            encoding="utf-8",
        )

        assert changelog_parser.latest_release(changelog, "1.2.3") == (
            "",
            [("Added", ["New feature"])],
        )

    def test_treats_regex_characters_in_version_as_literal_text(self, tmp_path):
        """
        Test that the function treats regex characters in the version as literal text.

        :param tmp_path: Temporary path provided by pytest.
        :return: None
        """

        changelog = tmp_path / "CHANGELOG.md"
        changelog.write_text(
            "## [2.0.0-beta.1] - 2026-11-30\n" "### Changed\n" "- Beta change\n",
            encoding="utf-8",
        )

        assert changelog_parser.latest_release(changelog, "2.0.0-beta.1") == (
            "2026-11-30",
            [("Changed", ["Beta change"])],
        )

    def test_omits_sections_without_notes(self, tmp_path):
        """
        Test that the function omits sections without notes.

        :param tmp_path: Temporary path provided by pytest.
        :return: None
        """

        changelog = tmp_path / "CHANGELOG.md"
        changelog.write_text(
            "## [1.2.3] - 2026-12-18\n"
            "### Added\n"
            "### Empty\n"
            "### Fixed\n"
            "- Resolved issue\n",
            encoding="utf-8",
        )

        assert changelog_parser.latest_release(changelog, "1.2.3") == (
            "2026-12-18",
            [("Fixed", ["Resolved issue"])],
        )

    def test_omits_non_bullet_text_outside_a_note(self, tmp_path):
        """
        Test that the function omits non-bullet text outside a note.

        :param tmp_path: Temporary path provided by pytest.
        :return: None
        """

        changelog = tmp_path / "CHANGELOG.md"
        changelog.write_text(
            "## [1.2.3] - 2026-12-18\n"
            "### Added\n"
            "Introductory text\n"
            "- Actual feature\n"
            "- Another feature\n",
            encoding="utf-8",
        )

        assert changelog_parser.latest_release(changelog, "1.2.3") == (
            "2026-12-18",
            [("Added", ["Actual feature", "Another feature"])],
        )

    def test_stops_parsing_at_the_next_release_heading(self, tmp_path):
        """
        Test that the function stops parsing at the next release heading.

        :param tmp_path: Temporary path provided by pytest.
        :return: None
        """

        changelog = tmp_path / "CHANGELOG.md"
        changelog.write_text(
            "## [1.2.3] - 2026-12-18\n"
            "### Added\n"
            "- Current feature\n\n"
            "## [1.2.2] - 2026-12-01\n"
            "### Fixed\n"
            "- Older fix\n",
            encoding="utf-8",
        )

        assert changelog_parser.latest_release(changelog, "1.2.3") == (
            "2026-12-18",
            [("Added", ["Current feature"])],
        )

    def test_omits_empty_final_note(self, tmp_path):
        """
        Test that an empty final note is not added to the release sections.

        :param tmp_path: Temporary path provided by pytest.
        :return: None
        """

        changelog = tmp_path / "CHANGELOG.md"
        changelog.write_text(
            "## [1.2.3] - 2026-12-18\n" "### Added\n",
            encoding="utf-8",
        )

        assert changelog_parser.latest_release(changelog, "1.2.3") == (
            "2026-12-18",
            [],
        )


class TestChangelogParserEscapeHtmlTag(NoSocketsTests):
    """
    Test cases for escaping matched HTML tags.
    """

    def test_escapes_opening_and_closing_tags(self):
        """
        Test that opening and closing HTML tags are escaped correctly.

        :return: None
        """

        opening_match = re.search(r"<[^>\n]*>", "<strong>")
        closing_match = re.search(r"<[^>\n]*>", "</strong>")

        assert opening_match is not None
        assert closing_match is not None
        assert changelog_parser._escape_html_tag(opening_match) == "&lt;strong&gt;"
        assert changelog_parser._escape_html_tag(closing_match) == "&lt;/strong&gt;"

    def test_escapes_quotes_and_ampersands_in_tag_attributes(self):
        """
        Test that quotes and ampersands in HTML tag attributes are escaped safely.

        :return: None
        """

        match = re.search(r"<[^>\n]*>", "<img alt=\"A & B\" data-label='C'>")

        assert match is not None
        assert changelog_parser._escape_html_tag(match) == (
            "&lt;img alt=&quot;A &amp; B&quot; data-label=&#x27;C&#x27;&gt;"
        )

    def test_escapes_preescaped_html_entities_again(self):
        """
        Test that pre-escaped HTML entities in tags are escaped again to prevent injection.

        :return: None
        """

        match = re.search(r"<[^>\n]*>", "<tag name=&lt;value&gt;>")

        assert match is not None
        assert changelog_parser._escape_html_tag(match) == (
            "&lt;tag name=&amp;lt;value&amp;gt;&gt;"
        )


class TestChangelogParserSanitizeInlineLink(NoSocketsTests):
    """
    Test cases for sanitizing inline Markdown links.
    """

    def test_safe_https_links_are_preserved(self):
        """
        Test that HTTPS links are retained unchanged.

        :return: None
        """

        match = re.search(
            r"\[([^]\n]+)]\(([^)\s]+)\)",
            "[Docs](https://example.com/page)",
        )

        assert match is not None
        assert (
            changelog_parser._sanitize_inline_link(match)
            == "[Docs](https://example.com/page)"
        )

    def test_safe_protocols_are_case_insensitive(self):
        """
        Test that approved link protocols are recognized regardless of case.

        :return: None
        """

        match = re.search(
            r"\[([^]\n]+)]\(([^)\s]+)\)",
            "[Email](HTTPS://example.com)",
        )

        assert match is not None
        assert (
            changelog_parser._sanitize_inline_link(match)
            == "[Email](HTTPS://example.com)"
        )

    def test_safe_relative_fragment_and_mail_links_are_preserved(self):
        """
        Test that relative paths, fragments, and mailto links remain available.

        :return: None
        """

        links = (
            "[Guide](/docs)",
            "[Section](#changes)",
            "[Contact](mailto:team@example.com)",
        )

        for link in links:
            match = re.search(r"\[([^]\n]+)]\(([^)\s]+)\)", link)

            assert match is not None
            assert changelog_parser._sanitize_inline_link(match) == link

    def test_unsafe_links_return_only_the_escaped_label(self):
        """
        Test that unsafe URL targets are removed and HTML in labels is escaped.

        :return: None
        """

        match = re.search(
            r"\[([^]\n]+)]\(([^)\s]+)\)",
            "[Unsafe](javascript:alert(1))",
        )

        assert match is not None
        assert changelog_parser._sanitize_inline_link(match) == "Unsafe"

    def test_unsafe_link_label_escapes_ampersand_quotes_and_angle_brackets(self):
        """
        Test that label text from unsafe links is escaped for safe text rendering.

        :return: None
        """

        match = re.search(
            r"\[([^]\n]+)]\(([^)\s]+)\)",
            '[A & <tag> "value"](javascript:alert(1))',
        )

        assert match is not None
        assert changelog_parser._sanitize_inline_link(match) == (
            "A &amp; &lt;tag&gt; &quot;value&quot;"
        )
