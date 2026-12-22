"""
Build the Windows PyInstaller executable from Linux using Wine.

The Windows Python version is resolved from requires-python in pyproject.toml.
"""

# Standard Library
import os
import re
import shutil
import subprocess
import sys
import tomllib
import urllib.request
from pathlib import Path


class WindowsDesktopBuilder:
    """
    Build the Windows PyInstaller executable from Linux using Wine in an isolated environment.
    """

    @staticmethod
    def resolve_supported_python(project_dir: Path) -> tuple[str, str, str]:
        """
        Resolve the supported Windows Python version from pyproject.toml.

        :param project_dir: The project directory containing pyproject.toml.
        :return: A tuple containing the resolved Python version, installer filename, and download URL.
        :raises SystemExit: If no downloadable Windows Python installer matches the requires-python specification.
        """

        pyproject = tomllib.loads((project_dir / "pyproject.toml").read_text())
        spec = pyproject["project"]["requires-python"]
        minimum = re.search(">=\\s*(\\d+)\\.(\\d+)(?:\\.\\d+)?", spec)
        maximum = re.search("<\\s*(\\d+)\\.(\\d+)(?:\\.\\d+)?", spec)

        if not minimum:
            raise SystemExit(f"Cannot determine minimum Python version from: {spec}")

        minimum_version = tuple(map(int, minimum.groups()))
        maximum_version = tuple(map(int, maximum.groups())) if maximum else (99, 99)

        for minor in range(maximum_version[1] - 1, minimum_version[1] - 1, -1):
            if minor < minimum_version[1]:
                continue

            for patch in range(20, -1, -1):
                version = f"{minimum_version[0]}.{minor}.{patch}"
                installer = f"python-{version}-amd64.exe"
                url = f"https://www.python.org/ftp/python/{minimum_version[0]}.{minor}.{patch}/{installer}"

                try:
                    request = urllib.request.Request(url, method="HEAD")

                    with urllib.request.urlopen(request, timeout=15) as response:
                        if response.status == 200:
                            return (version, installer, url)
                except Exception:  # pylint: disable=broad-except
                    continue

        raise SystemExit(
            f"No downloadable Windows Python installer matches requires-python: {spec}"
        )

    @staticmethod
    def run(command: list[str], env: dict[str, str]) -> None:
        """
        Run a command with the specified environment variables.

        :param command: The command to run as a list of strings.
        :param env: A dictionary of environment variables.
        :return: None
        """

        subprocess.run(command, env=env, check=True)

    @staticmethod
    def wine_command() -> str:
        """
        Find the Wine executable on the system.

        :return: The path to the Wine executable.
        """

        for executable in ("wine64", "wine"):
            path = shutil.which(executable)

            if path:
                return path

        raise SystemExit("Wine is required. Install wine64/wine and try again.")

    @staticmethod
    def wineboot_command() -> str:
        """
        Find the Wineboot executable on the system.

        :return: The path to the Wineboot executable.
        """

        for executable in ("wineboot", "wineboot64"):
            path = shutil.which(executable)

            if path:
                return path

        return ""

    @staticmethod
    def download_installer(installer: Path, url: str, version: str) -> None:
        """
        Download the Windows Python installer if it does not already exist.

        :param installer: The path to the installer file.
        :param url: The URL to download the installer from.
        :param version: The Python version being downloaded.
        :return: None
        """

        if installer.is_file():
            return

        installer.parent.mkdir(parents=True, exist_ok=True)

        print(f"Downloading Windows Python {version}...")

        urllib.request.urlretrieve(url, installer)

    @classmethod
    def main(cls) -> None:  # pylint: disable=too-many-locals too-many-statements
        """
        Main function to build the Windows PyInstaller executable using Wine.

        :return: None
        """

        project_dir = Path.cwd()

        if "--print-supported-python" in sys.argv:
            python_version, _, _ = cls.resolve_supported_python(project_dir)
            print(".".join(python_version.split(".")[:2]))

            return

        if sys.platform != "linux":
            raise SystemExit("The Wine build must be started on Linux.")

        python_version, python_installer, python_url = cls.resolve_supported_python(
            project_dir
        )
        python_major_minor = ".".join(python_version.split(".")[:2])
        python_dir_name = "Python" + python_major_minor.replace(".", "")

        wine = cls.wine_command()
        wine_prefix = (
            project_dir / "build" / "windows" / f"wine-python-{python_version}"
        )

        tools_dir = project_dir / "build" / "windows" / "tools"
        installer = tools_dir / python_installer

        env = os.environ.copy()
        env["WINEPREFIX"] = str(wine_prefix)
        env["WINEARCH"] = "wow64"
        env["WINEDEBUG"] = "-all"

        wine_prefix.mkdir(parents=True, exist_ok=True)

        cls.download_installer(installer, python_url, python_version)

        print("Initializing isolated Wine prefix...")

        wineboot = cls.wineboot_command()

        if wineboot:
            cls.run([wineboot, "-u"], env)
        else:
            cls.run([wine, "wineboot", "-u"], env)

        windows_python = f"C:\\{python_dir_name}\\python.exe"
        python_marker = wine_prefix / "drive_c" / python_dir_name / "python.exe"

        if not python_marker.is_file():
            print("Installing Windows Python under Wine...")
            cls.run(
                [
                    wine,
                    str(installer),
                    "/quiet",
                    "InstallAllUsers=1",
                    "PrependPath=1",
                    "Include_pip=1",
                    "Include_test=0",
                    f"TargetDir=C:\\{python_dir_name}",
                ],
                env,
            )

        if not python_marker.is_file():
            raise SystemExit(f"Windows Python was not installed at {windows_python}")

        print("Installing Windows build dependencies...")
        project_wine_for_extra = (
            "Z:" + str(project_dir).replace("/", "\\") + "[development]"
        )

        cls.run(
            [
                wine,
                windows_python,
                "-m",
                "pip",
                "install",
                "--upgrade",
                "pip",
                "-e",
                project_wine_for_extra,
            ],
            env,
        )

        windows_dir = project_dir / "build" / "windows"
        windows_dist = windows_dir / "dist"
        windows_dist.mkdir(parents=True, exist_ok=True)
        windows_dist_wine = "Z:" + str(windows_dist).replace("/", "\\")
        windows_work_wine = "Z:" + str(windows_dir / "pyinstaller").replace("/", "\\")

        project_wine = "Z:" + str(project_dir).replace("/", "\\")

        icon_wine = (
            project_wine
            + "\\nextcloud_contacts_to_gequdio\\desktop_app\\resources\\appicon.ico"
        )
        icon_png_wine = (
            project_wine
            + "\\nextcloud_contacts_to_gequdio\\desktop_app\\resources\\appicon.png"
        )
        desktop_script_wine = (
            project_wine + "\\nextcloud_contacts_to_gequdio\\desktop_app\\desktop.py"
        )

        changelog_wine = project_wine + "\\CHANGELOG.md"

        source_paths = (
            project_dir / "nextcloud_contacts_to_gequdio",
            project_dir / "nextcloud_contacts_to_gequdio" / "desktop_app",
            project_dir / "nextcloud_contacts_to_gequdio" / "desktop_app" / "resources",
        )

        missing_sources = [path for path in source_paths if not path.exists()]

        if missing_sources:
            raise SystemExit(
                "Missing Windows build sources: "
                + ", ".join(str(path) for path in missing_sources)
            )

        print("Building Windows executable...")

        cls.run(
            [
                wine,
                f"C:\\{python_dir_name}\\Scripts\\pyinstaller.exe",
                "--clean",
                "--noconfirm",
                "--onefile",
                "--windowed",
                "--name",
                "NextcloudContactsToGequdio",
                "--distpath",
                windows_dist_wine,
                "--workpath",
                windows_work_wine,
                "--specpath",
                windows_work_wine,
                "--icon",
                icon_wine,
                "--add-data",
                icon_png_wine + ";nextcloud_contacts_to_gequdio/desktop_app/resources",
                "--add-data",
                changelog_wine + ";.",
                "--add-data",
                project_wine
                + "\\nextcloud_contacts_to_gequdio\\desktop_app\\resources\\flags"
                + ";nextcloud_contacts_to_gequdio\\desktop_app\\resources\\flags",
                "--add-data",
                project_wine
                + "\\nextcloud_contacts_to_gequdio\\desktop_app\\l10n"
                + ";nextcloud_contacts_to_gequdio\\desktop_app\\l10n",
                "--hidden-import",
                "PySide6.QtCore",
                "--hidden-import",
                "PySide6.QtGui",
                "--hidden-import",
                "PySide6.QtWidgets",
                "--hidden-import",
                "babel",
                "--collect-all",
                "babel",
                "--paths",
                project_wine,
                "--hidden-import",
                "nextcloud_contacts_to_gequdio",
                "--hidden-import",
                "nextcloud_contacts_to_gequdio.nextcloud_to_gequdio",
                "--collect-all",
                "nextcloud_contacts_to_gequdio",
                desktop_script_wine,
            ],
            env,
        )
        output = windows_dist / "NextcloudContactsToGequdio.exe"

        if not output.is_file():
            raise SystemExit("PyInstaller did not create the Windows executable.")

        release_dir = project_dir / "dist"
        release_dir.mkdir(parents=True, exist_ok=True)
        release_output = release_dir / "NextcloudContactsToGequdio.exe"

        shutil.copy2(output, release_output)

        print(f"Windows executable created: {release_output}")


if __name__ == "__main__":
    WindowsDesktopBuilder.main()
