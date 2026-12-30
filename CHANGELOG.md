# Change Log

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog] and this project adheres to [Semantic Versioning].

<!--
GitHub MD Syntax:
https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax

Highlighting:
https://docs.github.com/assets/cb-41128/mw-1440/images/help/writing/alerts-rendered.webp

> [!NOTE]
> Highlights information that users should take into account, even when skimming.

> [!TIP]
> Optional information to help a user be more successful.

> [!IMPORTANT]
> Crucial information necessary for users to succeed.

> [!WARNING]
> Urgent info that needs immediate user attention to avoid problems.

> [!CAUTION]
> Advised about risks or negative outcomes of certain actions.
-->

## [In Development] - Unreleased

<!--
Section Order:

### Added
### Fixed
### Changed
### Deprecated
### Removed
### Security
### Miscellaneous
-->

<!-- Your changes go here -->

## [4.0.0] - 2026-12-30

### Added

- Desktop application for Linux and Windows. These applications do not need the server
  script to be installed and can be run directly from the downloaded executable or
  AppImage. The applications can be downloaded from the [GitHub releases page](https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/releases).
  Translations are managed via Weblate and can be found [here](https://weblate.ppfeufer.de/projects/python-apps/nextcloud-contacts-to-gequdio/).
- CLI options for the `nextcloud-contacts-to-gequdio` script to specify the settings
  file path and output file path. This allows users to customize the locations of these
  files when running the script. (See [README](https://github.com/ppfeufer/nextcloud-contacts-to-gequdio#cli-options) for usage instructions)

## [4.0.0-beta.1] - 2026-12-22

### Added

- Markdown parser for the changelog to display it in the desktop applications info window

### Fixed

- Prevent the info window from being resized

## [4.0.0-alpha.4] - 2026-12-22

### Added

- CLI options for the `nextcloud-contacts-to-gequdio` script to specify the settings
  file path and output file path. This allows users to customize the locations of these
  files when running the script. (See [README](https://github.com/ppfeufer/nextcloud-contacts-to-gequdio#cli-options) for usage instructions)

### Fixed

- Prevent resizing of the desktop application window to avoid layout issues and
  maintain a consistent user interface. The window size is now fixed to ensure that all
  elements are displayed correctly without distortion or overlap. (Thanks to @Karybdhus
  for being curious, clicking around uncontrollably and finding and reporting this
  issue)
- `ValueError` when no scheme is provided in the Nextcloud URL (e.g., `https://` or
  `http://`), which caused the URL to be invalid and resulted in a `ValueError` when
  trying to parse it. Now, if the scheme is missing, `https://` will be automatically
  prepended and the URL will be validated correctly. The Desktop application will also
  display a message to inform the user about the correction. (Thanks to @thegilm for
  not knowing how to copy/paste the Nextcloud URL properly and putting in the host manually
  only to be faced with an error)

### Changed

- Frame geometry and inner margins, so it doesn't look like a "tiny" window anymore and
  the content is not cramped against the edges of the window
- App window title cleaned up

## [4.0.0-alpha.3] - 2026-12-20

### Fixed

- Windows title duplication when switching to another language

### Changed

- Close Help -> About menu after being clicked

## [4.0.0-alpha.2] - 2026-12-20

### Added

- Translation support for the desktop application. The translations are managed via
  Weblate and can be found [here](https://weblate.ppfeufer.de/projects/python-apps/nextcloud-contacts-to-gequdio/).

## [4.0.0-alpha.1] - 2026-12-19

### Added

- Desktop application for Linux and Windows. These applications do not need the server
  script to be installed and can be run directly from the downloaded executable or
  AppImage. The applications can be downloaded from the [GitHub releases page](https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/releases).

## [3.3.0] - 2026-12-10

### Added

- Support for Python 3.15

### Changed

- User Agent corrected
- Moved the `load_settings` method to the `NextcloudWebDAVClient` class for better
  encapsulation and organization of settings-related functionality

## [3.2.1] - 2026-12-09

### Changed

- Force `requests` dependency upgrade to >=2.34.2 as it's generally a good habit to
  keep dependencies updated

## [3.2.0] - 2026-12-09

### Added

- Some comments to the `settings.ini` file to clarify the purpose of each setting and
  its default value
- `verify_ssl` option in the settings file to allow users to disable SSL verification
  if needed (not recommended) - Optional (Default: True)

## [3.1.0] - 2026-12-07

### Removed

- Support for Python 3.10 and 3.11

## [3.0.0] - 2026-06-12

### Added

- Python 3.14 compatibility/support

## [2.0.2] - 2026-05-16

### Fixed

- Bad variable assignment (`Path` is not assignable to variable `path` with type `str`)

## [2.0.1] - 2026-02-16

### Fixed

- Install instructions in README

## [2.0.0] - 2026-02-16

### Changed

- Added executable script entry point in `pyproject.toml` for easier usage. Now you
  can run the tool directly from the venv bin directory via
  `/path/to/your/venv/bin/nextcloud-contacts-to-gequdio`.

## [1.2.0] - 2026-01-14

### Added

- Name prefix from the N property (e.g., "Dr.", "Prof.", etc.)
- Tests

### Fixed

- Some methods are static and should be decorated as such

### Changed

- Made it a proper Python package
- Normalize international prefix and remove non-numeric characters except `*`

### Removed

- Obsolete functions

## [1.1.1] - 2025-12-06

### Fixed

- "Home" number type was not mapped correctly. As GEQUDIO only allows 3 types
  (Mobile, Telephone, Other), "Home" is now mapped to "Other", since "Telephone" is
  displayed as "Office" on the phone.

### Changed

- Reduce the number of calls to Nextcloud by fetching all contacts in one request

## [1.1.0] - 2025-12-06

### Added

- Makefile configuration
- Changelog file
- Isort configuration
- Pylint configuration

### Changed

- Moved functions from the global namespace into the class

## [1.0.0] - 2025-12-05

### Added

- Initial release of Nextcloud Contacts to GEQUDIO XML tool

<!-- Links -->

[1.0.0]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/commits/v1.0.0 "v1.0.0"
[1.1.0]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v1.0.0...v1.1.0 "v1.1.0"
[1.1.1]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v1.1.0...v1.1.1 "v1.1.1"
[1.2.0]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v1.1.1...v1.2.0 "v1.2.0"
[2.0.0]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v1.2.0...v2.0.0 "v2.0.0"
[2.0.1]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v2.0.0...v2.0.1 "v2.0.1"
[2.0.2]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v2.0.1...v2.0.2 "v2.0.2"
[3.0.0]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v2.0.2...v3.0.0 "v3.0.0"
[3.1.0]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v3.0.0...v3.1.0 "v3.1.0"
[3.2.0]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v3.1.0...v3.2.0 "v3.2.0"
[3.2.1]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v3.2.0...v3.2.1 "v3.2.1"
[3.3.0]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v3.2.1...v3.3.0 "v3.3.0"
[4.0.0]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v3.3.0...v4.0.0 "v4.0.0"
[4.0.0-alpha.1]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v3.3.0...v4.0.0-alpha.1 "v4.0.0-alpha.1"
[4.0.0-alpha.2]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v3.3.0...v4.0.0-alpha.2 "v4.0.0-alpha.2"
[4.0.0-alpha.3]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v3.3.0...v4.0.0-alpha.3 "v4.0.0-alpha.3"
[4.0.0-alpha.4]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v3.3.0...v4.0.0-alpha.4 "v4.0.0-alpha.4"
[4.0.0-beta.1]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v3.3.0...v4.0.0-beta.1 "v4.0.0-beta.1"
[in development]: https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v4.0.0...HEAD "In Development"
[keep a changelog]: https://keepachangelog.com/en/1.0.0/ "Keep a Changelog"
[semantic versioning]: https://semver.org/spec/v2.0.0.html "Semantic Versioning"
