# Convert Nextcloud Contacts to GEQUDIO XML

[![Version](https://img.shields.io/pypi/v/nextcloud-contacts-to-gequdio?label=release)](https://pypi.org/project/nextcloud-contacts-to-gequdio/)
[![License](https://img.shields.io/github/license/ppfeufer/nextcloud-contacts-to-gequdio)](https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/blob/master/LICENSE)
[![Python](https://img.shields.io/pypi/pyversions/nextcloud-contacts-to-gequdio)](https://pypi.org/project/nextcloud-contacts-to-gequdio/)
![pre-commit](https://img.shields.io/badge/pre--commit-enabled-brightgreen?logo=pre-commit&logoColor=white)
[![pre-commit.ci status](https://results.pre-commit.ci/badge/github/ppfeufer/nextcloud-contacts-to-gequdio/master.svg)](https://results.pre-commit.ci/latest/github/ppfeufer/nextcloud-contacts-to-gequdio/master)
[![Code Style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](http://black.readthedocs.io/en/latest/)
[![Automated Checks](https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/actions/workflows/automated-checks.yml/badge.svg)](https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/actions/workflows/automated-checks.yml)
[![codecov](https://codecov.io/gh/ppfeufer/nextcloud-contacts-to-gequdio/graph/badge.svg?token=eDQz9UcBET)](https://codecov.io/gh/ppfeufer/nextcloud-contacts-to-gequdio)

[![ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/N4N8CL1BY)

This script converts contacts exported from Nextcloud in vCard format to GEQUDIO XML
format, which can be imported into GEQUDIO phones.

______________________________________________________________________

<!-- mdformat-toc start --slug=github --maxlevel=6 --minlevel=2 -->

- [Requirements](#requirements)
- [Installation and Usage](#installation-and-usage)
  - [CLI Options](#cli-options)
- [Desktop Application](#desktop-application)
  - [Prebuilt Releases](#prebuilt-releases)
    - [Windows](#windows)
    - [Linux (x86_64)](#linux-x86_64)
    - [MacOS](#macos)
- [Importing Contacts to Your Gequdio Phone](#importing-contacts-to-your-gequdio-phone)
- [Update](#update)
- [Changelog](#changelog)
  - [4.0.0 - 2026-12-30](#400---2026-12-30)
    - [Added](#added)

<!-- mdformat-toc end -->

______________________________________________________________________

<!-- requirements:generated:start -->

## Requirements<a name="requirements"></a>

> [!NOTE]
>
> All requirements except Python are installed or updated automatically if needed.

| Requirement                                    | Version constraint |
| ---------------------------------------------- | ------------------ |
| Python                                         | `>=3.12,<3.16`     |
| [Requests](https://pypi.org/project/requests/) | `>=2.34.2`         |

<!-- requirements:generated:end -->

## Installation and Usage<a name="installation-and-usage"></a>

- Ensure you meet the Python version requirement (see above). You can check your Python
  version with:

  ```bash
  python3 --version
  ```

- Create a directory for the project and navigate into it:

  ```bash
  mkdir NextcloudToGequdio
  cd NextcloudToGequdio
  ```

- Create a virtual environment and activate it:

  ```bash
  python3 -m venv venv
  source venv/bin/activate
  ```

- Install the package using pip:

  ```bash
  pip install nextcloud-contacts-to-gequdio==4.0.0
  ```

- Copy the settings file and modify it with your details:

  ```bash
  # With wget
  wget -O settings.ini https://raw.githubusercontent.com/ppfeufer/nextcloud-contacts-to-gequdio/refs/heads/master/nextcloud_contacts_to_gequdio/settings.ini.example

  # With curl
  curl -o settings.ini https://raw.githubusercontent.com/ppfeufer/nextcloud-contacts-to-gequdio/refs/heads/master/nextcloud_contacts_to_gequdio/settings.ini.example
  ```

  You should now have the following structure:

  ```
  .
  ├── venv
  └── settings.ini
  ```

- Edit the `settings.ini` file and fill in the required information:

  - `url`: The URL of your Nextcloud instance.
  - `username`: Your Nextcloud username.
  - `password`: Your Nextcloud password.
  - `addressbook`: The name of the address book to export contacts from. (Default is
    "contacts")

- Run the script:

  ```bash
  /path/to/NextcloudToGequdio/venv/bin/nextcloud-contacts-to-gequdio
  ```

- Create a cron job to run the script periodically if desired.

  ```bash
  crontab -e
  ```

  Add the following line to run the script every day at midnight (Change the cron
  schedule as desired):

  ```cron
  0 0 * * * /path/to/NextcloudToGequdio/venv/bin/nextcloud-contacts-to-gequdio
  ```

The cron job will execute the script at the specified intervals, creating or
updating the `gequdio.xml` (which can be found in the same directory as your venv
folder and settings file) file with the latest contacts from Nextcloud. It is up to
you to ensure that your GEQUDIO phone fetches the updated `gequdio.xml` file as
needed. This may involve hosting the file on a web server or using another method to
make it accessible to your phone.

### CLI Options<a name="cli-options"></a>

| Option                                              | Description                                                                                                                         |
| --------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------- |
| `-h`, `--help`                                      | Show the available command-line options and their descriptions.                                                                     |
| `-s SETTINGS_PATH`, `--settings-path SETTINGS_PATH` | Path to the settings INI file. Defaults to `None` if not provided, using `settings.ini` in `/path/to/NextcloudToGequdio/`.          |
| `-o OUTPUT_PATH`, `--output-path OUTPUT_PATH`       | Path for the generated GEQUDIO XML file. Defaults to `None` if not provided, using `gequdio.xml` in `/path/to/NextcloudToGequdio/`. |

Example:

```bash
/path/to/NextcloudToGequdio/venv/bin/nextcloud-contacts-to-gequdio --settings-path /path/to/settings.ini --output-path /path/to/gequdio.xml
```

## Desktop Application<a name="desktop-application"></a>

If you can't run the script on a server or want a more user-friendly way to generate
the GEQUDIO XML file, you can use the desktop application. It provides a graphical
interface to configure settings and generate the XML file.

![Nextcloud to GEQUDIO Desktop Application](https://raw.githubusercontent.com/ppfeufer/nextcloud-contacts-to-gequdio/refs/heads/master/docs/images/presentation/desktop-application.jpg "Nextcloud to GEQUDIO Desktop Application")

Prebuilt releases are available from GitHub releases. You can download the appropriate
version for your operating system:

### Prebuilt Releases<a name="prebuilt-releases"></a>

#### Windows<a name="windows"></a>

`NextcloudContactsToGequdio.exe` -> [Download](https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/releases/latest/download/NextcloudContactsToGequdio.exe)

#### Linux (x86_64)<a name="linux-x86_64"></a>

`NextcloudContactsToGequdio.AppImage` -> [Download](https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/releases/latest/download/NextcloudContactsToGequdio.AppImage)

#### MacOS<a name="macos"></a>

Nope…

## Importing Contacts to Your Gequdio Phone<a name="importing-contacts-to-your-gequdio-phone"></a>

- Import the generated `gequdio.xml` file into your GEQUDIO phone as per its instructions.
- Enjoy your synchronized contacts!

## Update<a name="update"></a>

To update the script to the latest version, activate your virtual environment and run:

```bash
pip install --upgrade nextcloud-contacts-to-gequdio
```

<!-- changelog:generated:start -->

## Changelog<a name="changelog"></a>

### [4.0.0](https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/compare/v3.3.0...v4.0.0) - 2026-12-30<a name="400---2026-12-30"></a>

#### Added<a name="added"></a>

- Desktop application for Linux and Windows. These applications do not need the server
  script to be installed and can be run directly from the downloaded executable or
  AppImage. The applications can be downloaded from the [GitHub releases page](https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/releases).
  Translations are managed via Weblate and can be found [here](https://weblate.ppfeufer.de/projects/python-apps/nextcloud-contacts-to-gequdio/).
- CLI options for the `nextcloud-contacts-to-gequdio` script to specify the settings
  file path and output file path. This allows users to customize the locations of these
  files when running the script. (See [README](https://github.com/ppfeufer/nextcloud-contacts-to-gequdio#cli-options) for usage instructions)

See the [full changelog](https://github.com/ppfeufer/nextcloud-contacts-to-gequdio/blob/master/CHANGELOG.md).

<!-- changelog:generated:end -->
