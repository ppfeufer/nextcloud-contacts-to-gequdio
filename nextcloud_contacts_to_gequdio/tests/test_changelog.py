"""
Test cases for changelog parsing helpers.
"""

# Standard Library

# Nextcloud Contacts to GEQUDIO
from nextcloud_contacts_to_gequdio.desktop_app.changelog import latest_release


class TestLatestRelease:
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

        date, sections = latest_release(changelog, "1.2.3")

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

        assert latest_release(changelog, "1.2.3") == ("", [])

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

        assert latest_release(changelog, "1.2.3") == ("", [])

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

        assert latest_release(changelog, "1.2.3") == (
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

        assert latest_release(changelog, "2.0.0-beta.1") == (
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

        assert latest_release(changelog, "1.2.3") == (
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

        assert latest_release(changelog, "1.2.3") == (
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

        assert latest_release(changelog, "1.2.3") == (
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

        assert latest_release(changelog, "1.2.3") == ("2026-12-18", [])
