"""
Test cases for the nextcloud-contacts-to-gequdio.desktop_app.desktop module.
"""

# Standard Library
import builtins
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

# Third Party
import pytest
from PySide6.QtCore import QEvent

# Nextcloud Contacts to GEQUDIO
from nextcloud_contacts_to_gequdio.desktop_app import desktop as desktop_module
from nextcloud_contacts_to_gequdio.desktop_app.desktop import (
    DesktopConfig,
    DesktopDialogs,
    DesktopResources,
    ExportWorker,
    MainWindow,
    main,
)
from nextcloud_contacts_to_gequdio.tests import NoSocketsTests

DESKTOP_MODULE_PATH = Path(__file__).parents[1] / "desktop_app" / "desktop.py"


class TestDesktopModuleLoading(NoSocketsTests):
    """
    Test cases for desktop module dependency handling.
    """

    def test_loads_desktop_module_when_qt_dependencies_are_available(self):
        """
        The desktop module loads normally when PySide6 is available.

        :return: None
        """

        namespace = runpy.run_path(str(DESKTOP_MODULE_PATH), run_name="desktop_test")

        assert callable(namespace["DesktopConfig"].config_dir)
        assert callable(namespace["main"])

    def test_missing_pyside6_dependency_displays_installation_guidance(
        self, monkeypatch
    ):
        """
        Test that a missing PySide6 package exits with installation guidance.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :return: None
        """

        original_import = builtins.__import__

        def import_without_pyside6(name, *args, **kwargs):
            """
            Test the import function with PySide6 unavailable.

            :param name: Name of the module being imported.
            :param args: Positional arguments passed to the import function.
            :param kwargs: Keyword arguments passed to the import function.
            :return: The result of the original import function if the module is not PySide6.
            """

            if name == "PySide6" or name.startswith("PySide6."):
                raise ImportError("PySide6 is unavailable")

            return original_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", import_without_pyside6)

        with pytest.raises(SystemExit) as exc_info:
            runpy.run_path(str(DESKTOP_MODULE_PATH), run_name="desktop_test")

        assert exc_info.value.code == (
            "Qt desktop dependencies are not installed. "
            "Install development dependencies with: "
            "pip install 'nextcloud-contacts-to-gequdio[development]'"
        )

    @pytest.mark.parametrize(
        "missing_module",
        ["PySide6.QtCore", "PySide6.QtGui", "PySide6.QtWidgets"],
    )
    def test_missing_qt_component_displays_installation_guidance(
        self, monkeypatch, missing_module
    ):
        """
        Test that a missing Qt component triggers installation guidance.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :param missing_module: The specific PySide6 module that is missing.
        :return: None
        """

        original_import = builtins.__import__

        def import_with_missing_component(name, *args, **kwargs):
            """
            Test the import function with a specific PySide6 component unavailable.

            :param name: Name of the module being imported.
            :param args: Positional arguments passed to the import function.
            :param kwargs: Keyword arguments passed to the import function.
            :return: The result of the original import function if the module is not the missing component.
            """

            if name == missing_module:
                raise ImportError(f"No module named '{missing_module}'")

            return original_import(name, *args, **kwargs)

        monkeypatch.setattr(builtins, "__import__", import_with_missing_component)

        with pytest.raises(SystemExit) as exc_info:
            runpy.run_path(str(DESKTOP_MODULE_PATH), run_name="desktop_test")

        assert exc_info.value.code == (
            "Qt desktop dependencies are not installed. "
            "Install development dependencies with: "
            "pip install 'nextcloud-contacts-to-gequdio[development]'"
        )
        assert isinstance(exc_info.value.__cause__, ImportError)


class TestDesktopConfigConfigDir(NoSocketsTests):
    """
    Test cases for desktop_config_dir.
    """

    def test_uses_appdata_directory_on_windows(self, monkeypatch, tmp_path):
        """
        Test that the configuration directory uses the APPDATA path on Windows.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        appdata = tmp_path / "Roaming"
        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.setenv("APPDATA", str(appdata))

        assert DesktopConfig.config_dir() == appdata / "nextcloud-contacts-to-gequdio"

    def test_falls_back_to_user_profile_on_windows(self, monkeypatch, tmp_path):
        """
        Test that the configuration directory falls back to the user profile on Windows when APPDATA is not set.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.delenv("APPDATA", raising=False)
        monkeypatch.setattr(
            "nextcloud_contacts_to_gequdio.desktop_app.desktop.Path.home",
            lambda: tmp_path,
        )

        expected = tmp_path / "AppData" / "Roaming" / "nextcloud-contacts-to-gequdio"

        assert DesktopConfig.config_dir() == expected

    def test_uses_application_support_directory_on_macos(self, monkeypatch, tmp_path):
        """
        Test that the configuration directory uses the Application Support path on macOS.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        monkeypatch.setattr(sys, "platform", "darwin")
        monkeypatch.setattr(
            "nextcloud_contacts_to_gequdio.desktop_app.desktop.Path.home",
            lambda: tmp_path,
        )

        expected = (
            tmp_path
            / "Library"
            / "Application Support"
            / "nextcloud-contacts-to-gequdio"
        )

        assert DesktopConfig.config_dir() == expected

    def test_uses_xdg_config_home_on_linux(self, monkeypatch, tmp_path):
        """
        Test that the configuration directory uses XDG_CONFIG_HOME on Linux when it is set.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        xdg_config_home = tmp_path / "xdg-config"
        monkeypatch.setattr(sys, "platform", "linux")
        monkeypatch.setenv("XDG_CONFIG_HOME", str(xdg_config_home))

        assert (
            DesktopConfig.config_dir()
            == xdg_config_home / "nextcloud-contacts-to-gequdio"
        )

    def test_falls_back_to_dot_config_on_linux(self, monkeypatch, tmp_path):
        """
        Test that the configuration directory falls back to ~/.config on Linux when XDG_CONFIG_HOME is not set.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        monkeypatch.setattr(sys, "platform", "linux")
        monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
        monkeypatch.setattr(
            "nextcloud_contacts_to_gequdio.desktop_app.desktop.Path.home",
            lambda: tmp_path,
        )

        expected = tmp_path / ".config" / "nextcloud-contacts-to-gequdio"

        assert DesktopConfig.config_dir() == expected

    def test_accepts_empty_xdg_config_home_without_substituting_fallback(
        self, monkeypatch
    ):
        """
        Test that an explicitly empty XDG_CONFIG_HOME is preserved as set.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :return: None
        """

        monkeypatch.setattr(sys, "platform", "linux")
        monkeypatch.setenv("XDG_CONFIG_HOME", "")

        assert DesktopConfig.config_dir() == Path("nextcloud-contacts-to-gequdio")


class TestDesktopResourcesApplicationIcon(NoSocketsTests):
    """
    Test cases for application icon discovery.
    """

    def test_uses_bundled_icon_before_source_icon(self, monkeypatch, tmp_path):
        """
        Test that the bundled icon is used before the source icon when both are available.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        bundled_dir = tmp_path / "bundle"
        bundled_icon = (
            bundled_dir
            / "nextcloud_contacts_to_gequdio"
            / "desktop_app"
            / "resources"
            / "appicon.png"
        )
        bundled_icon.parent.mkdir(parents=True)
        bundled_icon.write_bytes(b"bundled")

        source_dir = tmp_path / "source" / "desktop_app"
        source_icon = source_dir / "resources" / "appicon.png"
        source_icon.parent.mkdir(parents=True)
        source_icon.write_bytes(b"source")

        monkeypatch.setattr(sys, "_MEIPASS", str(bundled_dir), raising=False)
        monkeypatch.setattr(desktop_module, "__file__", str(source_dir / "desktop.py"))
        expected_icon = object()

        with patch.object(desktop_module, "QIcon", return_value=expected_icon) as qicon:
            result = DesktopResources.application_icon()

        assert result is expected_icon
        qicon.assert_called_once_with(str(bundled_icon))

    def test_falls_back_to_source_icon_when_bundled_icon_is_missing(
        self, monkeypatch, tmp_path
    ):
        """
        Test that the source icon is used when the bundled icon is absent.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        bundled_dir = tmp_path / "bundle"
        bundled_dir.mkdir()

        source_dir = tmp_path / "source" / "desktop_app"
        source_icon = source_dir / "resources" / "appicon.png"
        source_icon.parent.mkdir(parents=True)
        source_icon.write_bytes(b"source")

        monkeypatch.setattr(sys, "_MEIPASS", str(bundled_dir), raising=False)
        monkeypatch.setattr(desktop_module, "__file__", str(source_dir / "desktop.py"))
        expected_icon = object()

        with patch.object(desktop_module, "QIcon", return_value=expected_icon) as qicon:
            result = DesktopResources.application_icon()

        assert result is expected_icon
        qicon.assert_called_once_with(str(source_icon))

    def test_ignores_bundled_location_when_meipass_is_empty(
        self, monkeypatch, tmp_path
    ):
        """
        Test that the bundled icon is ignored when MEIPASS is empty.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        source_dir = tmp_path / "source" / "desktop_app"
        source_icon = source_dir / "resources" / "appicon.png"
        source_icon.parent.mkdir(parents=True)
        source_icon.write_bytes(b"source")

        monkeypatch.setattr(sys, "_MEIPASS", "", raising=False)
        monkeypatch.setattr(desktop_module, "__file__", str(source_dir / "desktop.py"))
        expected_icon = object()

        with patch.object(desktop_module, "QIcon", return_value=expected_icon) as qicon:
            result = DesktopResources.application_icon()

        assert result is expected_icon
        qicon.assert_called_once_with(str(source_icon))

    def test_ignores_icon_candidate_that_is_a_directory(self, monkeypatch, tmp_path):
        """
        Test that an icon candidate that is a directory is ignored.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        source_dir = tmp_path / "source" / "desktop_app"
        source_icon = source_dir / "resources" / "appicon.png"
        source_icon.mkdir(parents=True)

        monkeypatch.setattr(sys, "_MEIPASS", None, raising=False)
        monkeypatch.setattr(desktop_module, "__file__", str(source_dir / "desktop.py"))
        expected_icon = object()

        with patch.object(desktop_module, "QIcon", return_value=expected_icon) as qicon:
            result = DesktopResources.application_icon()

        assert result is expected_icon
        qicon.assert_called_once_with()

    def test_returns_empty_icon_when_no_icon_file_exists(self, monkeypatch, tmp_path):
        """
        Test that an empty icon is returned when no icon file exists.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        source_dir = tmp_path / "source" / "desktop_app"
        source_dir.mkdir(parents=True)

        monkeypatch.setattr(sys, "_MEIPASS", None, raising=False)
        monkeypatch.setattr(desktop_module, "__file__", str(source_dir / "desktop.py"))
        expected_icon = object()

        with patch.object(desktop_module, "QIcon", return_value=expected_icon) as qicon:
            result = DesktopResources.application_icon()

        assert result is expected_icon
        qicon.assert_called_once_with()


class TestDesktopDialogsSelectOutputFile(NoSocketsTests):
    """
    Test cases for output-file selection.
    """

    def test_returns_selected_path_from_zenity(self, monkeypatch, tmp_path):
        """
        Test that Zenity returns a selected output path on Linux.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        selected = str(tmp_path / "contacts.xml")
        monkeypatch.setattr(sys, "platform", "linux")
        monkeypatch.setattr(
            desktop_module.shutil,
            "which",
            lambda name: "/usr/bin/zenity" if name == "zenity" else None,
        )

        with patch.object(
            desktop_module.subprocess,
            "run",
            return_value=SimpleNamespace(returncode=0, stdout=selected + "\n"),
        ):
            result = DesktopDialogs.select_output_file(object())

        assert result == selected

    def test_returns_none_when_zenity_is_cancelled(self, monkeypatch):
        """
        Test that None is returned when Zenity is cancelled.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :return: None
        """

        monkeypatch.setattr(sys, "platform", "linux")
        monkeypatch.setattr(
            desktop_module.shutil,
            "which",
            lambda name: "/usr/bin/zenity" if name == "zenity" else None,
        )

        with patch.object(
            desktop_module.subprocess,
            "run",
            return_value=SimpleNamespace(returncode=1, stdout=""),
        ):
            result = DesktopDialogs.select_output_file(object())

        assert result is None

    def test_ignores_empty_zenity_output(self, monkeypatch):
        """
        Test that an empty Zenity output is treated as cancellation.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :return: None
        """

        monkeypatch.setattr(sys, "platform", "linux")
        monkeypatch.setattr(
            desktop_module.shutil,
            "which",
            lambda name: "/usr/bin/zenity" if name == "zenity" else None,
        )

        with patch.object(
            desktop_module.subprocess,
            "run",
            return_value=SimpleNamespace(returncode=0, stdout="  \n"),
        ):
            result = DesktopDialogs.select_output_file(object())

        assert result is None

    def test_falls_back_to_kdialog_when_zenity_is_unavailable(
        self, monkeypatch, tmp_path
    ):
        """
        Test that KDialog is used when Zenity is unavailable.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        selected = str(tmp_path / "contacts.xml")
        monkeypatch.setattr(sys, "platform", "linux")
        monkeypatch.setattr(desktop_module.Path, "home", lambda: tmp_path)

        def find_dialog(name):
            return "/usr/bin/kdialog" if name == "kdialog" else None

        monkeypatch.setattr(desktop_module.shutil, "which", find_dialog)

        with patch.object(
            desktop_module.subprocess,
            "run",
            return_value=SimpleNamespace(returncode=0, stdout=selected + "\n"),
        ):
            result = DesktopDialogs.select_output_file(object())

        assert result == selected

    def test_returns_none_when_kdialog_is_cancelled(self, monkeypatch):
        """
        Test that None is returned when KDialog is cancelled.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :return: None
        """

        monkeypatch.setattr(sys, "platform", "linux")

        def find_dialog(name):
            return "/usr/bin/kdialog" if name == "kdialog" else None

        monkeypatch.setattr(desktop_module.shutil, "which", find_dialog)

        with patch.object(
            desktop_module.subprocess,
            "run",
            return_value=SimpleNamespace(returncode=1, stdout=""),
        ):
            result = DesktopDialogs.select_output_file(object())

        assert result is None

    def test_falls_back_to_qt_dialog_when_linux_helpers_are_unavailable(
        self, monkeypatch, tmp_path
    ):
        """
        Test that the Qt save dialog is used when Linux native dialogs are unavailable.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        selected = str(tmp_path / "contacts.xml")
        parent = object()
        monkeypatch.setattr(sys, "platform", "linux")
        monkeypatch.setattr(desktop_module.Path, "home", lambda: tmp_path)
        monkeypatch.setattr(desktop_module.shutil, "which", lambda name: None)

        with patch.object(
            desktop_module.QFileDialog,
            "getSaveFileName",
            return_value=(selected, "XML files (*.xml)"),
        ):
            result = DesktopDialogs.select_output_file(parent)

        assert result == selected

    def test_returns_none_when_qt_dialog_is_cancelled(self, monkeypatch, tmp_path):
        """
        Test that None is returned when the Qt save dialog is cancelled.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        parent = object()
        monkeypatch.setattr(sys, "platform", "darwin")
        monkeypatch.setattr(desktop_module.Path, "home", lambda: tmp_path)

        with patch.object(
            desktop_module.QFileDialog,
            "getSaveFileName",
            return_value=("", ""),
        ):
            result = DesktopDialogs.select_output_file(parent)

        assert result is None

    def test_returns_selected_path_from_windows_dialog(self, monkeypatch, tmp_path):
        """
        Test that the selected file path is returned when using the native Windows save dialog.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        selected = str(tmp_path / "contacts.xml")
        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.setattr(desktop_module.Path, "home", lambda: tmp_path)

        fake_buffer = SimpleNamespace(value=str(tmp_path / "gequdio.xml"))
        real_cast = desktop_module.ctypes.cast
        real_sizeof = desktop_module.ctypes.sizeof

        monkeypatch.setattr(
            desktop_module.ctypes,
            "create_unicode_buffer",
            lambda *args, **kwargs: fake_buffer,
        )
        monkeypatch.setattr(
            desktop_module.ctypes,
            "cast",
            lambda obj, typ: None if obj is fake_buffer else real_cast(obj, typ),
        )
        monkeypatch.setattr(
            desktop_module.ctypes,
            "sizeof",
            lambda obj: 32768 * 4 if obj is fake_buffer else real_sizeof(obj),
        )

        class FakeGetSaveFileName:
            argtypes = None
            restype = None

            def __call__(self, pointer):
                fake_buffer.value = selected

                return 1

        fake_comdlg = SimpleNamespace(GetSaveFileNameW=FakeGetSaveFileName())
        monkeypatch.setattr(
            desktop_module.ctypes,
            "windll",
            SimpleNamespace(comdlg32=fake_comdlg),
            raising=False,
        )

        assert DesktopDialogs.select_output_file(object()) == selected

    def test_returns_none_when_windows_dialog_is_cancelled(self, monkeypatch, tmp_path):
        """
        Test that None is returned when the native Windows save dialog is cancelled.

        :param monkeypatch: pytest monkeypatch fixture for modifying imports.
        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        monkeypatch.setattr(sys, "platform", "win32")
        monkeypatch.setattr(desktop_module.Path, "home", lambda: tmp_path)

        class FakeGetSaveFileName:
            argtypes = None
            restype = None

            def __call__(self, pointer):
                return 0

        fake_comdlg = SimpleNamespace(GetSaveFileNameW=FakeGetSaveFileName())
        monkeypatch.setattr(
            desktop_module.ctypes,
            "windll",
            SimpleNamespace(comdlg32=fake_comdlg),
            raising=False,
        )

        assert DesktopDialogs.select_output_file(object()) is None


class TestExportWorkerInit(NoSocketsTests):
    """
    Test cases for ExportWorker initialization.
    """

    def test_stores_settings_and_output_paths(self, tmp_path):
        """
        Test that the ExportWorker stores the provided settings and output paths correctly.

        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        settings_path = tmp_path / "settings.ini"
        output_path = tmp_path / "gequdio.xml"

        worker = ExportWorker(settings_path, output_path)

        assert worker.settings_path == settings_path
        assert worker.output_path == output_path


class TestExportWorkerRun(NoSocketsTests):
    """
    Test cases for ExportWorker.run.
    """

    def test_exports_contacts_and_reports_success(self, tmp_path):
        """
        Test that a successful download and XML creation emits the result and contact count.

        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        settings_path = tmp_path / "settings.ini"
        output_path = tmp_path / "gequdio.xml"
        contacts = [{"FN": "Ada Lovelace"}, {"FN": "Grace Hopper"}]
        client = Mock()
        client.download_all_contacts.return_value = contacts
        finished = Mock()
        failed = Mock()

        worker = ExportWorker(settings_path, output_path)
        worker.finished.connect(finished)
        worker.failed.connect(failed)

        with patch.object(
            desktop_module, "NextcloudWebDAVClient", return_value=client
        ) as client_class:
            worker.run()

        client_class.assert_called_once_with(
            settings_path=settings_path,
            output_path=output_path,
        )
        client.download_all_contacts.assert_called_once_with()
        client.create_gequdio_contact_xml.assert_called_once_with(
            contacts,
            write_path=str(output_path),
        )
        finished.assert_called_once_with(2, str(output_path))
        failed.assert_not_called()

    def test_reports_success_when_no_contacts_are_found(self, tmp_path):
        """
        Test that an empty contact list is exported successfully and reports zero contacts.

        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        settings_path = tmp_path / "settings.ini"
        output_path = tmp_path / "gequdio.xml"
        client = Mock()
        client.download_all_contacts.return_value = []
        finished = Mock()
        failed = Mock()

        worker = ExportWorker(settings_path, output_path)
        worker.finished.connect(finished)
        worker.failed.connect(failed)

        with patch.object(desktop_module, "NextcloudWebDAVClient", return_value=client):
            worker.run()

        client.create_gequdio_contact_xml.assert_called_once_with(
            [],
            write_path=str(output_path),
        )
        finished.assert_called_once_with(0, str(output_path))
        failed.assert_not_called()

    def test_reports_download_failure(self, tmp_path):
        """
        Test that a contact download exception is reported as a worker failure.

        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        settings_path = tmp_path / "settings.ini"
        output_path = tmp_path / "gequdio.xml"
        client = Mock()
        client.download_all_contacts.side_effect = RuntimeError("network unavailable")
        finished = Mock()
        failed = Mock()

        worker = ExportWorker(settings_path, output_path)
        worker.finished.connect(finished)
        worker.failed.connect(failed)

        with patch.object(desktop_module, "NextcloudWebDAVClient", return_value=client):
            worker.run()

        client.create_gequdio_contact_xml.assert_not_called()
        failed.assert_called_once_with("network unavailable")
        finished.assert_not_called()

    def test_reports_xml_creation_failure(self, tmp_path):
        """
        Test that an XML creation exception is reported as a worker failure.

        :param tmp_path: Temporary path provided by pytest for testing.
        :return: None
        """

        settings_path = tmp_path / "settings.ini"
        output_path = tmp_path / "gequdio.xml"
        client = Mock()
        client.download_all_contacts.return_value = [{"FN": "Ada Lovelace"}]
        client.create_gequdio_contact_xml.side_effect = OSError("cannot write output")
        finished = Mock()
        failed = Mock()

        worker = ExportWorker(settings_path, output_path)
        worker.finished.connect(finished)
        worker.failed.connect(failed)

        with patch.object(desktop_module, "NextcloudWebDAVClient", return_value=client):
            worker.run()

        failed.assert_called_once_with("cannot write output")
        finished.assert_not_called()


class TestMainWindowInit(NoSocketsTests):
    """
    Test cases for MainWindow initialization.
    """

    def test_makes_window_with_default_controls(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that the window initializes with the expected controls and default values.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        assert window.url.text() == ""
        assert window.user.text() == ""
        assert window.password.text() == ""
        assert window.addressbook.text() == "contacts"
        assert window.verify_ssl.isChecked()
        assert window.worker is None
        assert window.status.text() == "Ready"
        margins = window.centralWidget().layout().contentsMargins()
        assert margins.left() == 25
        assert margins.top() == 25
        assert margins.right() == 25
        assert margins.bottom() == 25
        assert window.status.height() >= window.status.fontMetrics().height() * 3
        fixed_geometry = window._fixed_geometry
        assert fixed_geometry.width() > 0
        assert fixed_geometry.height() > 0


class TestMainWindowLoadSettings(NoSocketsTests):
    """
    Test cases for loading saved settings into the MainWindow controls.
    """

    def test_loads_saved_settings_into_controls(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that saved settings are correctly loaded into the window controls.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        settings_path = tmp_path / "settings.ini"
        settings_path.write_text(
            "[nextcloud]\n"
            "url=https://cloud.example.com\n"
            "user=alice\n"
            "password=secret\n"
            "addressbook=family\n"
            "verify_ssl=False\n",
            encoding="utf-8",
        )
        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        assert window.url.text() == "https://cloud.example.com"
        assert window.user.text() == "alice"
        assert window.password.text() == "secret"
        assert window.addressbook.text() == "family"
        assert not window.verify_ssl.isChecked()

    def test_shows_notice_when_nextcloud_url_scheme_is_missing(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that a notice is shown when the Nextcloud URL scheme is missing.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """
        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()

        window.url.setText("cloud.example.com")

        assert "Scheme missing" in window.nextcloud_url_notice.text()
        assert "HTTPS" in window.nextcloud_url_notice.text()
        assert "color: palette(link)" in window.nextcloud_url_notice.styleSheet()
        hint_height = window.nextcloud_url_notice.height()

        window.url.setText("http://cloud.example.com")
        assert window.nextcloud_url_notice.text() == ""
        assert window.nextcloud_url_notice.styleSheet() == ""
        assert window.nextcloud_url_notice.height() == hint_height

    def test_leaves_defaults_when_settings_file_is_missing(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that default control values are left unchanged when the settings file is missing.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        assert window.url.text() == ""
        assert window.user.text() == ""
        assert window.password.text() == ""
        assert window.addressbook.text() == "contacts"
        assert window.verify_ssl.isChecked()

    def test_leaves_defaults_when_nextcloud_section_is_missing(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that default control values are left unchanged when the nextcloud section is missing.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        (tmp_path / "settings.ini").write_text("[other]\nkey=value\n", encoding="utf-8")
        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        assert window.url.text() == ""
        assert window.addressbook.text() == "contacts"
        assert window.verify_ssl.isChecked()


class TestMainWindowSaveSettings(NoSocketsTests):
    """
    Test cases for verifying that MainWindow correctly saves settings to the configuration file.
    """

    def test_saves_current_settings(self, monkeypatch, tmp_path, qapplication):
        """
        Test that the current control values are correctly saved to the settings file.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        window.url.setText("  https://cloud.example.com  ")
        window.user.setText("  alice  ")
        window.password.setText("secret")
        window.addressbook.setText("  ")
        window.verify_ssl.setChecked(False)
        assert window.save_settings()
        config = desktop_module.configparser.ConfigParser()
        config.read(window.settings_path)
        section = config["nextcloud"]
        assert section["url"] == "https://cloud.example.com"
        assert section["user"] == "alice"
        assert section["password"] == "secret"
        assert section["addressbook"] == "contacts"
        assert section["verify_ssl"] == "False"
        assert window.status.text() == "Settings saved."

    def test_preserves_existing_sections_when_settings_file_exists(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that saving settings preserves existing sections and options from the settings file.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )

        settings_path = tmp_path / "settings.ini"
        settings_path.write_text(
            "[desktop]\nlanguage=de-DE\n\n"
            "[nextcloud]\nurl=https://old.example.com\n",
            encoding="utf-8",
        )

        window = MainWindow()
        window.url.setText("https://cloud.example.com")

        assert window.save_settings()

        config = desktop_module.configparser.ConfigParser()
        config.read(settings_path, encoding="utf-8")
        assert config["desktop"]["language"] == "de-DE"
        assert config["nextcloud"]["url"] == "https://cloud.example.com"

    def test_reports_save_failure(self, monkeypatch, tmp_path, qapplication):
        """
        Test that a settings write error is reported and save_settings returns False.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        monkeypatch.setattr(
            desktop_module.Path, "open", Mock(side_effect=OSError("disk full"))
        )
        critical = Mock()
        monkeypatch.setattr(desktop_module.QMessageBox, "critical", critical)
        assert not window.save_settings()
        critical.assert_called_once_with(window, "Could not save settings", "disk full")


class TestMainWindowExportContacts(NoSocketsTests):
    """
    Test cases for the export contacts functionality of the MainWindow class.
    """

    def test_aborts_export_when_save_fails(self, monkeypatch, tmp_path, qapplication):
        """
        Test that the export process stops before selecting an output file when saving fails.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        window.save_settings = Mock(return_value=False)
        with patch.object(
            desktop_module.DesktopDialogs, "select_output_file"
        ) as select_output:
            window.export_contacts()
        select_output.assert_not_called()

    def test_leaves_export_cancelled_without_starting_worker(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that canceling the output dialog leaves export untouched and reports cancellation.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        window.save_settings = Mock(return_value=True)
        with patch.object(
            desktop_module.DesktopDialogs, "select_output_file", return_value=None
        ):
            window.export_contacts()
        assert window.status.text() == "XML export cancelled."
        assert window.worker is None

    def test_starts_export_and_appends_xml_extension(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that selecting an output path without an XML extension appends the extension and starts the export.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        window.save_settings = Mock(return_value=True)
        output_path = tmp_path / "contacts"
        worker = Mock()

        with (
            patch.object(
                desktop_module.DesktopDialogs,
                "select_output_file",
                return_value=str(output_path),
            ),
            patch.object(
                desktop_module, "ExportWorker", return_value=worker
            ) as worker_class,
        ):
            window.export_contacts()

        worker_class.assert_called_once_with(
            window.settings_path, Path(str(output_path) + ".xml")
        )
        worker.finished.connect.assert_called_once_with(window.export_finished)
        worker.failed.connect.assert_called_once_with(window.export_failed)
        worker.start.assert_called_once_with()

        assert not window.export_button.isEnabled()
        assert not window.save_button.isEnabled()
        assert window.status.text() == "Fetching contacts…"

    def test_starts_export_without_duplicate_xml_extension(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that selecting an output path with an existing XML extension does not append another extension and starts the export.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        window.save_settings = Mock(return_value=True)
        output_path = tmp_path / "contacts.XML"
        worker = Mock()
        with (
            patch.object(
                desktop_module.DesktopDialogs,
                "select_output_file",
                return_value=str(output_path),
            ),
            patch.object(
                desktop_module, "ExportWorker", return_value=worker
            ) as worker_class,
        ):
            window.export_contacts()
        worker_class.assert_called_once_with(window.settings_path, output_path)
        worker.start.assert_called_once_with()


class TestMainWindowExportFinished(NoSocketsTests):
    """
    Test cases for the export_finished method of MainWindow.
    """

    def test_reports_singular_export_status(self, monkeypatch, tmp_path, qapplication):
        """
        Test that the export_finished method correctly reports the creation of a single contact.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()

        window.export_finished(1, "/tmp/gequdio.xml")

        assert window.status.text() == "Created 1 contact in:\n/tmp/gequdio.xml"
        assert window.export_button.isEnabled()
        assert window.save_button.isEnabled()


class TestMainWindowExportFailed(NoSocketsTests):
    """
    Test cases for the export_failed method of MainWindow.
    """

    def test_restores_controls_and_reports_failed_export(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that the export_failed method restores the state of the controls and reports the failed export.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        window.export_button.setEnabled(False)
        window.save_button.setEnabled(False)
        critical = Mock()
        monkeypatch.setattr(desktop_module.QMessageBox, "critical", critical)

        window.export_failed("network unavailable")

        assert window.export_button.isEnabled()
        assert window.save_button.isEnabled()
        assert window.status.text() == "Export failed."
        critical.assert_called_once_with(
            window, "Export failed.", "network unavailable"
        )

    def test_shows_empty_export_error_message_without_adding_text(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that the export_failed method shows an empty export error message when no text is provided.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        critical = Mock()
        monkeypatch.setattr(desktop_module.QMessageBox, "critical", critical)

        window.export_failed("")

        assert window.status.text() == "Export failed."
        critical.assert_called_once_with(window, "Export failed.", "")

    def test_preserves_special_characters_in_export_error_message(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that the export_failed method preserves special characters in the error message.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        critical = Mock()
        monkeypatch.setattr(desktop_module.QMessageBox, "critical", critical)
        message = "Server <offline> & cannot write \noutput"

        window.export_failed(message)

        critical.assert_called_once_with(window, "Export failed.", message)


class TestMainWindowSetupMenuBar(NoSocketsTests):
    """
    Test cases for the setup of the menu bar in MainWindow.
    """

    def test_skips_language_menu_when_no_available_locales(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that the language menu and language button are skipped when no available locales exist.
        No language menu or language button should be created when no locales are available.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        monkeypatch.setattr(
            desktop_module.I18n, "available_languages", lambda _self: []
        )

        window = MainWindow()

        assert window.language_menu is None
        assert window.language_button is None


class TestMainWindowShowFullScreen(NoSocketsTests):
    """Test cases for MainWindowShowFullScreen."""

    def test_fullscreen_request_returns_window_to_normal_state(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that a fullscreen request returns the window to its normal state.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        window.show()
        window.showFullScreen()

        assert not window.isFullScreen()
        assert not window.isMaximized()

    def test_fullscreen_request_keeps_already_normal_window_normal(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that repeated fullscreen requests keep an already normal window in its normal state.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        window.show()

        window.showFullScreen()
        window.showFullScreen()

        assert not window.isFullScreen()
        assert not window.isMaximized()


class TestMainWindowSetWindowState(NoSocketsTests):
    """
    Test cases for MainWindowSetWindowState.
    """

    def test_maximized_request_returns_window_to_normal_state(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that a maximized-window request returns the window to its normal state.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        window.show()

        window.showMaximized()

        assert not window.isFullScreen()
        assert not window.isMaximized()

    def test_repeated_maximized_requests_keep_window_normal(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that repeated maximized-window requests keep an already normal window in its normal state.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        window.show()

        window.showMaximized()
        window.showMaximized()

        assert not window.isFullScreen()
        assert not window.isMaximized()

    def test_minimized_window_restores_to_normal_for_maximized_request(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that a minimized window restores to normal state when a maximized request is made.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        window.show()
        window.showMinimized()

        window.showMaximized()

        assert not window.isMinimized()
        assert not window.isFullScreen()
        assert not window.isMaximized()

    def test_window_state_request_ignores_fullscreen(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that a fullscreen state request does not change the fixed-size window.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        window.show()

        window.setWindowState(desktop_module.Qt.WindowState.WindowFullScreen)

        assert not window.isFullScreen()
        assert not window.isMaximized()

    def test_window_state_request_ignores_maximized(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that a maximized state request does not change the fixed-size window.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        window.show()

        window.setWindowState(desktop_module.Qt.WindowState.WindowMaximized)

        assert not window.isFullScreen()
        assert not window.isMaximized()

    def test_window_state_request_ignores_combined_fullscreen_and_maximized(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that combined fullscreen and maximized state requests remain in normal state.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        window.show()

        combined_state = (
            desktop_module.Qt.WindowState.WindowFullScreen
            | desktop_module.Qt.WindowState.WindowMaximized
        )
        window.setWindowState(combined_state)

        assert not window.isFullScreen()
        assert not window.isMaximized()

    def test_window_state_request_applies_normal_state(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that a normal state request restores the fixed-size window to normal state.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        window.show()
        window.showMinimized()

        window.setWindowState(desktop_module.Qt.WindowState.WindowNoState)

        assert not window.isMinimized()
        assert not window.isFullScreen()
        assert not window.isMaximized()

    def test_window_state_request_applies_minimized_state(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that a minimized state request is allowed for an otherwise fixed-size window.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        window.show()

        window.setWindowState(desktop_module.Qt.WindowState.WindowMinimized)

        assert window.isMinimized()
        assert not window.isFullScreen()
        assert not window.isMaximized()


class TestMainWindowMouseDoubleClickEvent(NoSocketsTests):
    """
    Test cases for handling mouse double-click events on the main window.
    """

    def test_double_click_event_is_ignored(self, monkeypatch, tmp_path, qapplication):
        """
        Test that a title-bar double-click event is ignored by the fixed-size window.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        event = Mock()
        window.mouseDoubleClickEvent(event)
        event.ignore.assert_called_once_with()
        event.accept.assert_not_called()

    def test_repeated_double_click_events_are_ignored(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that every title-bar double-click event is ignored without being accepted.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for testing.
        :param qapplication: pytest fixture for the QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        first_event = Mock()
        second_event = Mock()
        window.mouseDoubleClickEvent(first_event)
        window.mouseDoubleClickEvent(second_event)
        first_event.ignore.assert_called_once_with()
        first_event.accept.assert_not_called()
        second_event.ignore.assert_called_once_with()
        second_event.accept.assert_not_called()


class TestMain(NoSocketsTests):
    """
    Test cases for the main application startup and configuration.
    """

    def test_starts_application_with_configured_window(self, monkeypatch):
        """
        Test that the application starts with the configured window and resources.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :return: None
        """

        app = Mock()
        app.exec.return_value = 0
        window = Mock()
        icon = object()
        argv = ["nextcloud-contacts-to-gequdio", "--debug"]

        monkeypatch.setattr(sys, "argv", argv)
        monkeypatch.setattr(desktop_module, "QApplication", Mock(return_value=app))
        monkeypatch.setattr(
            desktop_module.DesktopResources, "application_icon", Mock(return_value=icon)
        )
        monkeypatch.setattr(desktop_module, "MainWindow", Mock(return_value=window))
        monkeypatch.setattr(desktop_module.sys, "exit", Mock())
        monkeypatch.setattr(
            desktop_module.DesktopConfig,
            "read_saved_language",
            Mock(return_value="en"),
        )
        monkeypatch.setattr(
            desktop_module.I18n,
            "install_language",
            Mock(
                return_value=Mock(
                    gettext=lambda message: message,
                    ngettext=lambda singular, plural, count: (
                        singular if count == 1 else plural
                    ),
                )
            ),
        )

        main()

        desktop_module.QApplication.assert_called_once_with(argv)
        app.setApplicationName.assert_called_once_with("Nextcloud Contacts to GEQUDIO")
        app.setApplicationDisplayName.assert_not_called()
        app.setDesktopFileName.assert_called_once_with("nextcloud-contacts-to-gequdio")

    @pytest.mark.parametrize("exit_code", [0, 1, 42])
    def test_passes_event_loop_exit_code_to_system_exit(self, monkeypatch, exit_code):
        """
        Test that the event loop exit code is correctly passed to the system exit function.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param exit_code: The exit code returned by the application's event loop.
        :return: None
        """

        app = Mock()
        app.exec.return_value = exit_code
        window = Mock()

        monkeypatch.setattr(desktop_module, "QApplication", Mock(return_value=app))
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            Mock(return_value=object()),
        )
        monkeypatch.setattr(desktop_module, "MainWindow", Mock(return_value=window))
        monkeypatch.setattr(desktop_module.sys, "exit", Mock())

        main()

        desktop_module.sys.exit.assert_called_once_with(exit_code)

    def test_reports_window_creation_failure(self, monkeypatch):
        """
        Test that a failure to create the main window raises an exception and prevents the event loop from starting.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :return: None
        """

        app = Mock()
        monkeypatch.setattr(desktop_module, "QApplication", Mock(return_value=app))
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            Mock(return_value=object()),
        )
        monkeypatch.setattr(
            desktop_module,
            "MainWindow",
            Mock(side_effect=RuntimeError("could not create window")),
        )
        monkeypatch.setattr(desktop_module.sys, "exit", Mock())

        with pytest.raises(RuntimeError, match="could not create window"):
            main()

        app.exec.assert_not_called()
        desktop_module.sys.exit.assert_not_called()


class TestMainWindowChangeEvent(NoSocketsTests):
    """
    Test cases for handling window state change events in the main window.
    """

    def test_window_state_change_restores_fullscreen_window_geometry(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that a fullscreen window-state change restores the window's fixed geometry.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path for configuration directory.
        :param qapplication: pytest fixture providing a QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        fixed_geometry = window.frameGeometry()
        window._fixed_geometry = fixed_geometry
        set_geometry = Mock()
        monkeypatch.setattr(window, "setGeometry", set_geometry)
        monkeypatch.setattr(window, "isFullScreen", lambda: True)
        monkeypatch.setattr(window, "isMaximized", lambda: False)

        window.changeEvent(QEvent(QEvent.Type.WindowStateChange))

        set_geometry.assert_called_once_with(fixed_geometry)

    def test_window_state_change_restores_maximized_window_geometry(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that a maximized window-state change restores normal state and fixed geometry.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path for configuration directory.
        :param qapplication: pytest fixture providing a QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        fixed_geometry = window.frameGeometry()
        window._fixed_geometry = fixed_geometry
        set_geometry = Mock()
        monkeypatch.setattr(window, "setGeometry", set_geometry)
        monkeypatch.setattr(window, "isFullScreen", lambda: False)
        monkeypatch.setattr(window, "isMaximized", lambda: True)

        window.changeEvent(QEvent(QEvent.Type.WindowStateChange))

        set_geometry.assert_called_once_with(fixed_geometry)

    def test_non_window_state_event_does_not_restore_geometry(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that a non-window-state event leaves geometry and window state unchanged.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path for configuration directory.
        :param qapplication: pytest fixture providing a QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        fixed_geometry = window.frameGeometry()
        window._fixed_geometry = fixed_geometry
        set_geometry = Mock()
        monkeypatch.setattr(window, "setGeometry", set_geometry)

        window.changeEvent(QEvent(QEvent.Type.ActivationChange))

        set_geometry.assert_not_called()

    def test_normal_window_state_change_does_not_restore_geometry(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that a normal window-state change does not redundantly restore cached geometry.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path for configuration directory.
        :param qapplication: pytest fixture providing a QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        window._fixed_geometry = window.frameGeometry()
        set_geometry = Mock()
        monkeypatch.setattr(window, "setGeometry", set_geometry)
        monkeypatch.setattr(window, "isFullScreen", lambda: False)
        monkeypatch.setattr(window, "isMaximized", lambda: False)

        window.changeEvent(QEvent(QEvent.Type.WindowStateChange))

        set_geometry.assert_not_called()

    def test_fullscreen_state_change_without_cached_geometry_does_not_restore_geometry(
        self, monkeypatch, tmp_path, qapplication
    ):
        """
        Test that a fullscreen state change is normalized even when cached geometry is missing.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path for configuration directory.
        :param qapplication: pytest fixture providing a QApplication instance.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopConfig, "config_dir", lambda: tmp_path
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            lambda: desktop_module.QIcon(),
        )
        window = MainWindow()
        if hasattr(window, "_fixed_geometry"):
            del window._fixed_geometry
        set_geometry = Mock()
        monkeypatch.setattr(window, "setGeometry", set_geometry)
        monkeypatch.setattr(window, "isFullScreen", lambda: True)
        monkeypatch.setattr(window, "isMaximized", lambda: False)

        window.changeEvent(QEvent(QEvent.Type.WindowStateChange))

        set_geometry.assert_not_called()


class TestDesktopResourcesLatestChangelog(NoSocketsTests):
    """
    Test cases for latest changelog discovery.
    """

    def test_returns_empty_release_when_changelog_is_missing(self, monkeypatch):
        """
        Test that no changelog path produces an empty release date and note list.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopResources, "changelog_path", lambda: None
        )

        assert DesktopResources.latest_changelog() == ("", [])

    def test_parses_current_version_when_changelog_exists(self, monkeypatch, tmp_path):
        """
        Test that an existing changelog is parsed with the package version.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path for configuration directory.
        :return: None
        """

        changelog = tmp_path / "CHANGELOG.md"
        changelog.write_text("# Changelog", encoding="utf-8")
        monkeypatch.setattr(
            desktop_module.DesktopResources, "changelog_path", lambda: changelog
        )
        monkeypatch.setattr(desktop_module, "__version__", "1.2.3")

        with patch.object(desktop_module, "ChangelogParser") as parser_class:
            parser = parser_class.return_value
            parser.latest_release.return_value = (
                "2026-12-18",
                [("Added", ["New feature"])],
            )
            result = DesktopResources.latest_changelog()

        assert result == ("2026-12-18", [("Added", ["New feature"])])
        parser.latest_release.assert_called_once_with(changelog, "1.2.3")

    def test_preserves_empty_release_date_when_sections_exist(
        self, monkeypatch, tmp_path
    ):
        """
        Test that a parsed result with sections and no date is returned unchanged.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path for configuration directory.
        :return: None
        """

        changelog = tmp_path / "CHANGELOG.md"
        changelog.write_text("# Changelog", encoding="utf-8")
        monkeypatch.setattr(
            desktop_module.DesktopResources, "changelog_path", lambda: changelog
        )

        with patch.object(desktop_module, "ChangelogParser") as parser_class:
            parser_class.return_value.latest_release.return_value = (
                "",
                [("Fixed", ["Resolved issue"])],
            )
            result = DesktopResources.latest_changelog()

        assert result == ("", [("Fixed", ["Resolved issue"])])

    def test_does_not_parse_when_changelog_path_is_missing(self, monkeypatch):
        """
        Test that the release parser is not invoked when no changelog path is available.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.DesktopResources, "changelog_path", lambda: None
        )

        with patch.object(desktop_module, "ChangelogParser") as parser_class:
            result = DesktopResources.latest_changelog()

        assert result == ("", [])
        parser_class.assert_not_called()


class TestDesktopDialogsShowAboutDialog(NoSocketsTests):
    """
    Test cases for the About dialog.
    """

    def test_builds_dialog_with_release_information(self, monkeypatch):
        """
        Test that the dialog includes application details and formatted release notes.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :return: None
        """

        parent = object()
        dialog = Mock()
        layout = Mock()
        header = Mock()
        logo = Mock()
        title = Mock()
        browser = Mock()
        close_button = Mock()
        icon = Mock()
        icon_pixmap = object()
        icon.pixmap.return_value = icon_pixmap

        monkeypatch.setattr(desktop_module, "__version__", "1.2.3")
        monkeypatch.setattr(
            desktop_module,
            "__github_repo__",
            "https://github.com/example/project",
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "application_icon",
            Mock(return_value=icon),
        )
        monkeypatch.setattr(desktop_module, "_", lambda message: message)
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "latest_changelog",
            Mock(
                return_value=(
                    "2026-12-18",
                    [
                        ("Added", ["New feature", "Another feature"]),
                        ("Fixed", ["Bug fix"]),
                    ],
                )
            ),
        )

        with (
            patch.object(
                desktop_module, "QDialog", return_value=dialog
            ) as dialog_class,
            patch.object(desktop_module, "QVBoxLayout", return_value=layout),
            patch.object(desktop_module, "QHBoxLayout", return_value=header),
            patch.object(desktop_module, "QLabel", side_effect=[logo, title]),
            patch.object(desktop_module, "QTextBrowser", return_value=browser),
            patch.object(desktop_module, "QPushButton", return_value=close_button),
        ):
            DesktopDialogs.show_about_dialog(parent)

        dialog_class.assert_called_once_with(parent)
        dialog.setWindowTitle.assert_called_once_with(
            "About Nextcloud Contacts to GEQUDIO"
        )
        dialog.setWindowIcon.assert_called_once_with(icon)
        logo.setPixmap.assert_called_once_with(icon_pixmap)
        desktop_module.DesktopResources.latest_changelog.assert_called_once_with()
        browser.setOpenExternalLinks.assert_called_once_with(True)
        close_button.clicked.connect.assert_called_once_with(dialog.accept)
        dialog.exec.assert_called_once_with()

        html = browser.setHtml.call_args.args[0]
        assert "What&apos;s New in Version 1.2.3 (2026-12-18)" in html
        assert "<b>Added</b>" in html
        assert "<li>New feature</li>" in html
        assert "<li>Another feature</li>" in html
        assert "<b>Fixed</b>" in html
        assert "<li>Bug fix</li>" in html

    def test_omits_release_details_when_no_sections_exist(self, monkeypatch):
        """
        Test that the changelog heading is omitted when the parser returns no sections.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :return: None
        """

        dialog = Mock()
        browser = Mock()
        icon = Mock()

        monkeypatch.setattr(
            desktop_module.DesktopResources, "application_icon", Mock(return_value=icon)
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "latest_changelog",
            Mock(return_value=("2026-12-18", [])),
        )

        with (
            patch.object(desktop_module, "QDialog", return_value=dialog),
            patch.object(desktop_module, "QVBoxLayout", return_value=Mock()),
            patch.object(desktop_module, "QHBoxLayout", return_value=Mock()),
            patch.object(desktop_module, "QLabel", side_effect=[Mock(), Mock()]),
            patch.object(desktop_module, "QTextBrowser", return_value=browser),
            patch.object(desktop_module, "QPushButton", return_value=Mock()),
        ):
            DesktopDialogs.show_about_dialog(object())

        html = browser.setHtml.call_args.args[0]
        assert "What&apos;s New in Version" not in html

    def test_omits_release_date_when_date_is_empty(self, monkeypatch):
        """
        Test that the release heading excludes parentheses when no date is available.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :return: None
        """

        dialog = Mock()
        browser = Mock()
        icon = Mock()

        monkeypatch.setattr(desktop_module, "__version__", "1.2.3")
        monkeypatch.setattr(
            desktop_module.DesktopResources, "application_icon", Mock(return_value=icon)
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "latest_changelog",
            Mock(return_value=("", [("Changed", ["Updated behavior"])])),
        )

        with (
            patch.object(desktop_module, "QDialog", return_value=dialog),
            patch.object(desktop_module, "QVBoxLayout", return_value=Mock()),
            patch.object(desktop_module, "QHBoxLayout", return_value=Mock()),
            patch.object(desktop_module, "QLabel", side_effect=[Mock(), Mock()]),
            patch.object(desktop_module, "QTextBrowser", return_value=browser),
            patch.object(desktop_module, "QPushButton", return_value=Mock()),
        ):
            DesktopDialogs.show_about_dialog(object())

        html = browser.setHtml.call_args.args[0]
        assert "What&apos;s New in Version 1.2.3</b>" in html
        assert "1.2.3 (" not in html

    def test_escapes_dynamic_content_in_browser_html(self, monkeypatch):
        """
        Test that version, date, section names, notes, and URLs are HTML-escaped.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :return: None
        """

        dialog = Mock()
        browser = Mock()
        icon = Mock()

        monkeypatch.setattr(desktop_module, "__version__", "<1.0>")
        monkeypatch.setattr(
            desktop_module,
            "__github_repo__",
            "https://github.com/example/<project>",
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources, "application_icon", Mock(return_value=icon)
        )
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "latest_changelog",
            Mock(return_value=("<date>", [("<Added>", ["<New feature>"])])),
        )

        with (
            patch.object(desktop_module, "QDialog", return_value=dialog),
            patch.object(desktop_module, "QVBoxLayout", return_value=Mock()),
            patch.object(desktop_module, "QHBoxLayout", return_value=Mock()),
            patch.object(desktop_module, "QLabel", side_effect=[Mock(), Mock()]),
            patch.object(desktop_module, "QTextBrowser", return_value=browser),
            patch.object(desktop_module, "QPushButton", return_value=Mock()),
        ):
            DesktopDialogs.show_about_dialog(object())

        html = browser.setHtml.call_args.args[0]
        assert "&lt;1.0&gt;" in html
        assert "&lt;date&gt;" in html
        assert "&lt;Added&gt;" in html
        assert "&lt;New feature&gt;" in html
        assert "&lt;project&gt;" in html
        assert "<1.0>" not in html
        assert "<date>" not in html


class TestDesktopConfigReadSavedLanguage(NoSocketsTests):
    """
    Test cases for reading the persisted desktop language.
    """

    def test_returns_english_when_settings_file_is_missing(self, tmp_path):
        """
        Test that the default language is English when the settings file is missing.

        :param tmp_path: Temporary path provided by pytest for creating test files.
        :return: None
        """

        assert DesktopConfig.read_saved_language(tmp_path / "settings.ini") == "en"

    def test_returns_persisted_locale(self, tmp_path):
        """
        Test that a configured desktop language is returned unchanged after trimming.

        :param tmp_path: Temporary path provided by pytest for creating test files.
        :return: None
        """

        settings_path = tmp_path / "settings.ini"
        settings_path.write_text("[desktop]\nlanguage=de-DE\n", encoding="utf-8")

        assert DesktopConfig.read_saved_language(settings_path) == "de-DE"

    def test_trims_persisted_locale_whitespace(self, tmp_path):
        """
        Test that surrounding whitespace is removed from the persisted locale.

        :param tmp_path: Temporary path provided by pytest for creating test files.
        :return: None
        """

        settings_path = tmp_path / "settings.ini"
        settings_path.write_text("[desktop]\nlanguage=  uk_UA  \n", encoding="utf-8")

        assert DesktopConfig.read_saved_language(settings_path) == "uk_UA"

    @pytest.mark.parametrize(
        "settings_contents",
        [
            "[other]\nlanguage=de-DE\n",
            "[desktop]\n",
            "[desktop]\nlanguage=\n",
            "[desktop]\nlanguage=   \n",
        ],
    )
    def test_returns_english_when_locale_is_missing_or_empty(
        self, tmp_path, settings_contents
    ):
        """
        Test that English is returned when the desktop locale is missing or empty.

        :param tmp_path: Temporary path provided by pytest for creating test files.
        :param settings_contents: Contents to write to the settings file for the test.
        :return: None
        """

        settings_path = tmp_path / "settings.ini"
        settings_path.write_text(settings_contents, encoding="utf-8")

        assert DesktopConfig.read_saved_language(settings_path) == "en"


class TestDesktopConfigSaveSavedLanguage(NoSocketsTests):
    """
    Test cases for persisting the desktop language.
    """

    def test_creates_settings_file_with_locale(self, tmp_path):
        """
        Test that a missing settings file is created with the desktop language section.

        :param tmp_path: Temporary path provided by pytest for creating test files.
        :return: None
        """

        settings_path = tmp_path / "nested" / "settings.ini"
        DesktopConfig.save_saved_language(settings_path, "de-DE")
        config = desktop_module.configparser.ConfigParser()
        config.read(settings_path, encoding="utf-8")
        assert config["desktop"]["language"] == "de-DE"

    def test_updates_existing_locale(self, tmp_path):
        """
        Test that an existing desktop locale is replaced by the selected locale.

        :param tmp_path: Temporary path provided by pytest for creating test files.
        :return: None
        """

        settings_path = tmp_path / "settings.ini"
        settings_path.write_text("[desktop]\nlanguage=de-DE\n", encoding="utf-8")
        DesktopConfig.save_saved_language(settings_path, "uk_UA")

        assert DesktopConfig.read_saved_language(settings_path) == "uk_UA"

    def test_preserves_existing_sections_and_options(self, tmp_path):
        """
        Test that existing sections and options are preserved when saving the desktop language.

        :param tmp_path: Temporary path provided by pytest for creating test files.
        :return: None
        """

        settings_path = tmp_path / "settings.ini"
        settings_path.write_text(
            "[nextcloud]\nurl=https://cloud.example.com\nuser=alice\n",
            encoding="utf-8",
        )
        DesktopConfig.save_saved_language(settings_path, "fr")
        config = desktop_module.configparser.ConfigParser()
        config.read(settings_path, encoding="utf-8")

        assert config["desktop"]["language"] == "fr"
        assert config["nextcloud"]["url"] == "https://cloud.example.com"
        assert config["nextcloud"]["user"] == "alice"

    def test_replaces_existing_desktop_options(self, tmp_path):
        """
        Test that saving a locale updates the language while preserving desktop options.

        :param tmp_path: Temporary path provided by pytest for creating test files.
        :return: None
        """

        settings_path = tmp_path / "settings.ini"
        settings_path.write_text(
            "[desktop]\nlanguage=en\nkey=value\n",
            encoding="utf-8",
        )
        DesktopConfig.save_saved_language(settings_path, "es")
        config = desktop_module.configparser.ConfigParser()
        config.read(settings_path, encoding="utf-8")

        assert config["desktop"]["language"] == "es"
        assert config["desktop"]["key"] == "value"

    def test_saves_empty_locale_name(self, tmp_path):
        """
        Test that an empty locale value is persisted as an empty desktop setting.

        :param tmp_path: Temporary path provided by pytest for creating test files.
        :return: None
        """

        settings_path = tmp_path / "settings.ini"
        DesktopConfig.save_saved_language(settings_path, "")
        config = desktop_module.configparser.ConfigParser()
        config.read(settings_path, encoding="utf-8")

        assert config["desktop"]["language"] == ""


class TestDesktopResourcesLocaleFlagPath(NoSocketsTests):
    """
    Test cases for locale flag icon discovery.
    """

    def test_returns_none_when_locale_has_no_territory(self, monkeypatch):
        """
        Test that locale identifiers without a mapped territory have no flag candidate.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :return: None
        """

        monkeypatch.setattr(desktop_module.L10n, "locale_territory", lambda locale: "")

        assert DesktopResources.locale_flag_path("xx") is None

    def test_returns_exact_source_flag_for_normalized_locale(
        self, monkeypatch, tmp_path
    ):
        """
        Test that a source flag matching the normalized locale identifier is returned.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for creating test files.
        :return: None
        """

        source_dir = tmp_path / "desktop_app"
        flag = source_dir / "resources" / "flags" / "de_DE.svg"
        flag.parent.mkdir(parents=True)
        flag.write_text("<svg />", encoding="utf-8")
        monkeypatch.setattr(desktop_module, "__file__", str(source_dir / "desktop.py"))
        monkeypatch.setattr(sys, "_MEIPASS", None, raising=False)
        monkeypatch.setattr(
            desktop_module.L10n, "locale_territory", lambda locale: "DE"
        )

        assert DesktopResources.locale_flag_path("de-DE") == flag

    def test_prefers_bundled_exact_flag_over_source_flag(self, monkeypatch, tmp_path):
        """
        Test that a bundled exact flag is preferred when source and bundled copies exist.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for creating test files.
        :return: None
        """

        bundled_dir = tmp_path / "bundle"
        bundled_flag = (
            bundled_dir
            / "nextcloud_contacts_to_gequdio"
            / "desktop_app"
            / "resources"
            / "flags"
            / "uk_UA.svg"
        )
        bundled_flag.parent.mkdir(parents=True)
        bundled_flag.write_text("<svg bundled />", encoding="utf-8")

        source_dir = tmp_path / "source" / "desktop_app"
        source_flag = source_dir / "resources" / "flags" / "uk_UA.svg"
        source_flag.parent.mkdir(parents=True)
        source_flag.write_text("<svg source />", encoding="utf-8")

        monkeypatch.setattr(sys, "_MEIPASS", str(bundled_dir), raising=False)
        monkeypatch.setattr(desktop_module, "__file__", str(source_dir / "desktop.py"))
        monkeypatch.setattr(
            desktop_module.L10n, "locale_territory", lambda locale: "UA"
        )

        assert DesktopResources.locale_flag_path("uk-UA") == bundled_flag

    def test_returns_source_territory_fallback_flag(self, monkeypatch, tmp_path):
        """
        Test that the territory code is used when no exact locale flag exists.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for creating test files.
        :return: None
        """

        source_dir = tmp_path / "desktop_app"
        flag = source_dir / "resources" / "flags" / "at.svg"
        flag.parent.mkdir(parents=True)
        flag.write_text("<svg />", encoding="utf-8")
        monkeypatch.setattr(desktop_module, "__file__", str(source_dir / "desktop.py"))
        monkeypatch.setattr(sys, "_MEIPASS", None, raising=False)
        monkeypatch.setattr(
            desktop_module.L10n, "locale_territory", lambda locale: "AT"
        )

        assert DesktopResources.locale_flag_path("de-AT") == flag

    def test_returns_source_base_language_fallback_flag(self, monkeypatch, tmp_path):
        """
        Test that the base language code is used after territory fallback fails.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for creating test files.
        :return: None
        """

        source_dir = tmp_path / "desktop_app"
        flag = source_dir / "resources" / "flags" / "de.svg"
        flag.parent.mkdir(parents=True)
        flag.write_text("<svg />", encoding="utf-8")
        monkeypatch.setattr(desktop_module, "__file__", str(source_dir / "desktop.py"))
        monkeypatch.setattr(sys, "_MEIPASS", None, raising=False)
        monkeypatch.setattr(
            desktop_module.L10n, "locale_territory", lambda locale: "CH"
        )

        assert DesktopResources.locale_flag_path("de-CH") == flag

    def test_ignores_directory_with_flag_name(self, monkeypatch, tmp_path):
        """
        Test that a directory named like a flag is not returned as an icon file.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for creating test files.
        :return: None
        """

        source_dir = tmp_path / "desktop_app"
        directory = source_dir / "resources" / "flags" / "fr_FR.svg"
        directory.mkdir(parents=True)
        monkeypatch.setattr(desktop_module, "__file__", str(source_dir / "desktop.py"))
        monkeypatch.setattr(sys, "_MEIPASS", None, raising=False)
        monkeypatch.setattr(
            desktop_module.L10n, "locale_territory", lambda locale: "FR"
        )

        assert DesktopResources.locale_flag_path("fr-FR") is None

    def test_returns_none_when_no_flag_candidate_exists(self, monkeypatch, tmp_path):
        """
        Test that missing exact and fallback flags produce no result.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for creating test files.
        :return: None
        """

        source_dir = tmp_path / "desktop_app"
        source_dir.mkdir(parents=True)
        monkeypatch.setattr(desktop_module, "__file__", str(source_dir / "desktop.py"))
        monkeypatch.setattr(sys, "_MEIPASS", None, raising=False)
        monkeypatch.setattr(
            desktop_module.L10n, "locale_territory", lambda locale: "ES"
        )

        assert DesktopResources.locale_flag_path("es-ES") is None

    def test_returns_bundled_territory_fallback_flag(self, monkeypatch, tmp_path):
        """
        Test that bundled fallback candidates are checked when no exact locale flag exists.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :param tmp_path: Temporary path provided by pytest for creating test files.
        :return: None
        """

        bundled_dir = tmp_path / "bundle"
        bundled_flag = (
            bundled_dir
            / "nextcloud_contacts_to_gequdio"
            / "desktop_app"
            / "resources"
            / "flags"
            / "at.svg"
        )
        bundled_flag.parent.mkdir(parents=True)
        bundled_flag.write_text("<svg />", encoding="utf-8")

        source_dir = tmp_path / "source" / "desktop_app"
        source_dir.mkdir(parents=True)
        monkeypatch.setattr(sys, "_MEIPASS", str(bundled_dir), raising=False)
        monkeypatch.setattr(desktop_module, "__file__", str(source_dir / "desktop.py"))
        monkeypatch.setattr(
            desktop_module.L10n, "locale_territory", lambda locale: "AT"
        )

        assert DesktopResources.locale_flag_path("de-AT") == bundled_flag


class TestMainWindowCreateLanguageAction(NoSocketsTests):
    """
    Test cases for creating checkable language menu actions.
    """

    def test_creates_checkable_action_with_locale_label(self, monkeypatch):
        """
        Test that a language action is checkable and displays the locale label.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :return: None
        """

        action = Mock()
        menu = Mock()
        menu.addAction.return_value = action
        window = SimpleNamespace(select_language=Mock())
        window.select_language = Mock()
        monkeypatch.setattr(
            desktop_module.DesktopResources, "locale_flag_path", lambda locale: None
        )

        result = MainWindow._create_language_action(window, menu, "de-DE", "Deutsch")

        assert result is action
        menu.addAction.assert_called_once_with("○ Deutsch")
        action.setCheckable.assert_called_once_with(True)
        action.triggered.connect.assert_called_once()
        callback = action.triggered.connect.call_args.args[0]
        assert callable(callback)

    def test_sets_locale_flag_icon_when_flag_exists(self, monkeypatch):
        """
        Test that an existing locale flag becomes the action icon.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :return: None
        """

        action = Mock()
        menu = Mock()
        menu.addAction.return_value = action
        window = SimpleNamespace(select_language=Mock())
        flag_path = Path("/tmp/de_DE.svg")
        icon = object()
        monkeypatch.setattr(
            desktop_module.DesktopResources,
            "locale_flag_path",
            lambda locale: flag_path,
        )
        monkeypatch.setattr(desktop_module, "QIcon", Mock(return_value=icon))

        MainWindow._create_language_action(window, menu, "de-DE", "Deutsch")

        desktop_module.QIcon.assert_called_once_with(str(flag_path))
        action.setIcon.assert_called_once_with(icon)
        action.setIconVisibleInMenu.assert_not_called()

    def test_hides_icon_when_no_locale_flag_exists(self, monkeypatch):
        """
        Test that a locale without a flag suppresses icon display in the menu.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :return: None
        """

        action = Mock()
        menu = Mock()
        menu.addAction.return_value = action
        window = SimpleNamespace(select_language=Mock())
        monkeypatch.setattr(
            desktop_module.DesktopResources, "locale_flag_path", lambda locale: None
        )

        MainWindow._create_language_action(window, menu, "xx-XX", "Unknown")

        action.setIcon.assert_not_called()
        action.setIconVisibleInMenu.assert_called_once_with(False)

    def test_triggered_action_selects_the_locale(self, monkeypatch):
        """
        Test that triggering the action switches to the locale passed during creation.

        :param monkeypatch: pytest monkeypatch fixture for modifying attributes.
        :return: None
        """

        action = Mock()
        menu = Mock()
        menu.addAction.return_value = action
        window = SimpleNamespace(select_language=Mock())
        window.select_language = Mock()
        monkeypatch.setattr(
            desktop_module.DesktopResources, "locale_flag_path", lambda locale: None
        )

        MainWindow._create_language_action(window, menu, "uk-UA", "Українська")
        callback = action.triggered.connect.call_args.args[0]
        callback()

        window.select_language.assert_called_once_with("uk-UA")


class TestMainWindowSetLanguageActionChecked(NoSocketsTests):
    """
    Test cases for synchronizing language menu action state.
    """

    def test_checks_only_the_selected_locale_action(self):
        """
        Test that the matching locale is checked and all other locale actions are unchecked.

        :return: None
        """

        english_action = Mock()
        german_action = Mock()
        window = SimpleNamespace(
            language_actions={"en": english_action, "de": german_action},
            language_action_labels={"en": "English", "de": "Deutsch"},
        )

        MainWindow.set_language_action_checked(window, "de")

        english_action.setChecked.assert_called_once_with(False)
        german_action.setChecked.assert_called_once_with(True)
        english_action.setText.assert_called_once_with("English")
        german_action.setText.assert_called_once_with("Deutsch")

    def test_uses_locale_identifier_when_display_label_is_missing(self):
        """
        Test that an action without a configured label falls back to its locale identifier.

        :return: None
        """

        action = Mock()
        window = SimpleNamespace(
            language_actions={"uk_UA": action},
            language_action_labels={},
        )

        MainWindow.set_language_action_checked(window, "en")

        action.setChecked.assert_called_once_with(False)
        action.setText.assert_called_once_with("uk_UA")

    def test_accepts_no_language_actions(self):
        """
        Test that a window without language actions performs no updates.

        :return: None
        """

        window = SimpleNamespace(
            language_actions={},
            language_action_labels={"de": "Deutsch"},
        )

        MainWindow.set_language_action_checked(window, "de")

    def test_accepts_missing_language_action_collections(self):
        """
        Test that missing action collections are treated as having no actions.

        :return: None
        """

        window = SimpleNamespace()

        MainWindow.set_language_action_checked(window, "en")

    def test_updates_all_actions_for_empty_locale_name(self):
        """
        Test that an empty locale selection leaves every action unchecked but updates text.

        :return: None
        """

        french_action = Mock()
        spanish_action = Mock()
        window = SimpleNamespace(
            language_actions={"fr": french_action, "es": spanish_action},
            language_action_labels={"fr": "Français", "es": "Español"},
        )

        MainWindow.set_language_action_checked(window, "")

        french_action.setChecked.assert_called_once_with(False)
        spanish_action.setChecked.assert_called_once_with(False)
        french_action.setText.assert_called_once_with("Français")
        spanish_action.setText.assert_called_once_with("Español")


class TestMainWindowShowClampedMenu(NoSocketsTests):
    """
    Test cases for displaying menus inside the main window.
    """

    def test_executes_menu_at_button_position_without_overflow(self):
        """
        Test that a menu already inside the window keeps the button position.

        :return: None
        """

        position = Mock()
        position.x.return_value = 250
        button = Mock()
        button.rect.return_value.bottomLeft.return_value = position
        button.mapToGlobal.return_value = position

        window_rect = Mock()
        window_rect.left.return_value = 100
        window_rect.right.return_value = 500
        window = SimpleNamespace(frameGeometry=Mock(return_value=window_rect))

        menu = Mock()
        menu.sizeHint.return_value.width.return_value = 150

        MainWindow._show_clamped_menu(window, menu, button)

        button.mapToGlobal.assert_called_once_with(position)
        position.setX.assert_called_once_with(250)
        menu.exec.assert_called_once_with(position)

    def test_clamps_menu_position_to_window_left_edge(self):
        """
        Test that a menu extending left of the window is moved to the left boundary.

        :return: None
        """

        position = Mock()
        position.x.return_value = 50
        button = Mock()
        button.rect.return_value.bottomLeft.return_value = position
        button.mapToGlobal.return_value = position

        window_rect = Mock()
        window_rect.left.return_value = 100
        window_rect.right.return_value = 500
        window = SimpleNamespace(frameGeometry=Mock(return_value=window_rect))

        menu = Mock()
        menu.sizeHint.return_value.width.return_value = 150

        MainWindow._show_clamped_menu(window, menu, button)

        position.setX.assert_called_once_with(100)
        menu.exec.assert_called_once_with(position)

    def test_clamps_menu_position_to_window_right_edge(self):
        """
        Test that a menu extending right of the window is moved inside the right boundary.

        :return: None
        """

        position = Mock()
        position.x.return_value = 480
        button = Mock()
        button.rect.return_value.bottomLeft.return_value = position
        button.mapToGlobal.return_value = position

        window_rect = Mock()
        window_rect.left.return_value = 100
        window_rect.right.return_value = 500
        window = SimpleNamespace(frameGeometry=Mock(return_value=window_rect))

        menu = Mock()
        menu.sizeHint.return_value.width.return_value = 150

        MainWindow._show_clamped_menu(window, menu, button)

        position.setX.assert_called_once_with(350)
        menu.exec.assert_called_once_with(position)


class TestDesktopDialogsConfigureFixedSizeWindow(NoSocketsTests):
    """
    Test cases for fixed-size window configuration.
    """

    def test_regular_window_rejects_resize_requests(self, qapplication):
        """
        Test that a regular window remains at its assigned size when resize is requested.

        :param qapplication: The QApplication instance required for the test.
        :return: None
        """

        window = desktop_module.QWidget()
        window.resize(640, 480)

        DesktopDialogs.configure_fixed_size_window(
            window, desktop_module.Qt.WindowType.Window
        )

        window.resize(800, 600)

        assert window.size().width() == 640
        assert window.size().height() == 480

    def test_dialog_rejects_resize_requests(self, qapplication):
        """
        Test that a dialog remains at its assigned size when resize is requested.

        :param qapplication: The QApplication instance required for the test.
        :return: None
        """

        dialog = desktop_module.QDialog()
        dialog.resize(620, 520)

        DesktopDialogs.configure_fixed_size_window(
            dialog, desktop_module.Qt.WindowType.Dialog
        )

        dialog.resize(900, 700)

        assert dialog.size().width() == 620
        assert dialog.size().height() == 520

    def test_minimum_and_maximum_sizes_match_the_current_size(self, qapplication):
        """
        Test that the window's minimum and maximum sizes match its current size after configuration.

        :param qapplication: The QApplication instance required for the test.
        :return: None
        """

        window = desktop_module.QWidget()
        window.resize(360, 240)

        DesktopDialogs.configure_fixed_size_window(
            window, desktop_module.Qt.WindowType.Window
        )

        assert window.minimumSize() == window.maximumSize()
        assert window.minimumSize() == window.size()

    def test_reconfiguration_keeps_the_fixed_size(self, qapplication):
        """
        Test that reconfiguring a window keeps its fixed size unchanged.

        :param qapplication: The QApplication instance required for the test.
        :return: None
        """

        window = desktop_module.QWidget()
        window.resize(320, 180)
        DesktopDialogs.configure_fixed_size_window(
            window, desktop_module.Qt.WindowType.Window
        )

        window.resize(450, 300)

        DesktopDialogs.configure_fixed_size_window(
            window, desktop_module.Qt.WindowType.Window
        )

        assert window.size().width() == 320
        assert window.size().height() == 180

    def test_small_window_keeps_a_fixed_single_pixel_size(self, qapplication):
        """
        Test that a very small window retains its exact size instead of expanding.

        :param qapplication: The QApplication instance required for the test.
        :return: None
        """

        window = desktop_module.QWidget()
        window.resize(1, 1)

        DesktopDialogs.configure_fixed_size_window(
            window, desktop_module.Qt.WindowType.Window
        )

        window.resize(100, 100)

        assert window.size().width() == 1
        assert window.size().height() == 1

    @pytest.mark.parametrize(
        "window_type",
        [
            desktop_module.Qt.WindowType.Window,
            desktop_module.Qt.WindowType.Dialog,
        ],
    )
    def test_fixed_window_types_keep_their_original_size(
        self, qapplication, window_type
    ):
        """
        Test that both regular and dialog window types remain fixed at their original size.

        :param qapplication: The QApplication instance required for the test.
        :param window_type: The type of the window (regular or dialog).
        :return: None
        """

        window = desktop_module.QWidget()
        window.resize(400, 225)

        DesktopDialogs.configure_fixed_size_window(window, window_type)

        window.resize(1200, 675)

        assert window.size().width() == 400
        assert window.size().height() == 225


class TestMainWindowRetranslateUI(NoSocketsTests):
    """
    Test cases for centralized UI retranslation.
    """

    def test_retranslate_ui_updates_title_and_controls(self, monkeypatch):
        """
        Test that retranslation updates title, controls, and menus from the active gettext.

        :param monkeypatch: The pytest monkeypatch fixture.
        :return: None
        """

        monkeypatch.setattr(desktop_module, "_", lambda message: f"T:{message}")
        window = SimpleNamespace(
            settings_path=Path("/tmp/settings.ini"),
            setWindowTitle=Mock(),
            verify_ssl=Mock(),
            save_button=Mock(),
            export_button=Mock(),
            nextcloud_url_label=Mock(),
            username_label=Mock(),
            password_label=Mock(),
            addressbook_label=Mock(),
            status=Mock(),
            settings_status=Mock(),
            language_button=Mock(),
            language_menu=Mock(),
            help_button=Mock(),
            help_menu=Mock(),
            about_action=Mock(),
        )
        monkeypatch.setattr(
            desktop_module.QApplication,
            "instance",
            Mock(return_value=Mock()),
        )

        MainWindow.retranslate_ui(window)

        window.setWindowTitle.assert_called_once_with("T:Nextcloud Contacts to GEQUDIO")

    def test_retranslate_ui_skips_missing_language_controls(self, monkeypatch):
        """
        Test that retranslation remains safe when language controls are unavailable.

        :param monkeypatch: The pytest monkeypatch fixture.
        :return: None
        """

        monkeypatch.setattr(desktop_module, "_", lambda message: f"T:{message}")
        window = SimpleNamespace(
            settings_path=Path("/tmp/settings.ini"),
            setWindowTitle=Mock(),
            verify_ssl=Mock(),
            save_button=Mock(),
            export_button=Mock(),
            nextcloud_url_label=Mock(),
            username_label=Mock(),
            password_label=Mock(),
            addressbook_label=Mock(),
            status=Mock(),
            settings_status=Mock(),
            language_button=None,
            language_menu=None,
            help_button=Mock(),
            help_menu=Mock(),
            about_action=Mock(),
        )
        monkeypatch.setattr(
            desktop_module.QApplication,
            "instance",
            Mock(return_value=Mock()),
        )

        MainWindow.retranslate_ui(window)

        window.setWindowTitle.assert_called_once_with("T:Nextcloud Contacts to GEQUDIO")


class TestMainWindowSelectLanguage(NoSocketsTests):
    """
    Test cases for switching the desktop application language.
    """

    def test_switches_locale_persists_selection_and_retranslates_ui(self, monkeypatch):
        """
        Test that selecting a locale installs its translation and updates the window.

        :param monkeypatch: The pytest monkeypatch fixture.
        :return: None
        """

        translation = Mock()
        translation.gettext = lambda message: f"translated:{message}"
        translation.ngettext = lambda singular, plural, count: (
            singular if count == 1 else plural
        )
        install_language = Mock(return_value=translation)
        save_saved_language = Mock()

        monkeypatch.setattr(desktop_module.I18n, "install_language", install_language)
        monkeypatch.setattr(
            desktop_module.DesktopConfig, "save_saved_language", save_saved_language
        )

        window = SimpleNamespace(
            settings_path=Path("/tmp/settings.ini"),
            set_language_action_checked=Mock(),
            retranslate_ui=Mock(),
        )

        MainWindow.select_language(window, "de-DE")

        install_language.assert_called_once_with("de-DE")
        save_saved_language.assert_called_once_with(window.settings_path, "de-DE")
        window.set_language_action_checked.assert_called_once_with("de-DE")
        window.retranslate_ui.assert_called_once_with()
        assert desktop_module._("Ready") == "translated:Ready"
        assert desktop_module._n("One", "Many", 2) == "Many"

    def test_accepts_empty_locale_selection(self, monkeypatch):
        """
        Test that an empty locale is handled correctly by the translation and settings.

        :param monkeypatch: The pytest monkeypatch fixture.
        :return: None
        """

        translation = Mock()
        translation.gettext = lambda message: message
        translation.ngettext = lambda singular, plural, count: singular

        install_language = Mock(return_value=translation)
        save_saved_language = Mock()
        monkeypatch.setattr(desktop_module.I18n, "install_language", install_language)
        monkeypatch.setattr(
            desktop_module.DesktopConfig, "save_saved_language", save_saved_language
        )

        window = SimpleNamespace(
            settings_path=Path("/tmp/settings.ini"),
            set_language_action_checked=Mock(),
            retranslate_ui=Mock(),
        )

        MainWindow.select_language(window, "")

        install_language.assert_called_once_with("")
        save_saved_language.assert_called_once_with(window.settings_path, "")
        window.set_language_action_checked.assert_called_once_with("")
        window.retranslate_ui.assert_called_once_with()

    def test_does_not_require_retranslation_callback(self, monkeypatch):
        """
        Test that locale selection succeeds in fixtures without a retranslate callback.

        :param monkeypatch: The pytest monkeypatch fixture.
        :return: None
        """

        translation = Mock()
        translation.gettext = lambda message: message
        translation.ngettext = lambda singular, plural, count: plural

        monkeypatch.setattr(
            desktop_module.I18n,
            "install_language",
            Mock(return_value=translation),
        )
        monkeypatch.setattr(desktop_module.DesktopConfig, "save_saved_language", Mock())

        window = SimpleNamespace(
            settings_path=Path("/tmp/settings.ini"),
            set_language_action_checked=Mock(),
        )

        MainWindow.select_language(window, "fr")

        window.set_language_action_checked.assert_called_once_with("fr")

    def test_does_not_call_disabled_retranslation_callback(self, monkeypatch):
        """
        Test that a None retranslation callback is ignored.

        :param monkeypatch: The pytest monkeypatch fixture.
        :return: None
        """

        translation = Mock()
        translation.gettext = lambda message: message
        translation.ngettext = lambda singular, plural, count: singular
        monkeypatch.setattr(
            desktop_module.I18n,
            "install_language",
            Mock(return_value=translation),
        )
        monkeypatch.setattr(desktop_module.DesktopConfig, "save_saved_language", Mock())
        window = SimpleNamespace(
            settings_path=Path("/tmp/settings.ini"),
            set_language_action_checked=Mock(),
            retranslate_ui=None,
        )
        MainWindow.select_language(window, "es")
        window.set_language_action_checked.assert_called_once_with("es")

    def test_locale_installation_failure_stops_selection(self, monkeypatch):
        """
        Test that a translation installation error prevents settings and UI updates.

        :param monkeypatch: The pytest monkeypatch fixture.
        :return: None
        """

        monkeypatch.setattr(
            desktop_module.I18n,
            "install_language",
            Mock(side_effect=RuntimeError("locale unavailable")),
        )
        save_saved_language = Mock()
        monkeypatch.setattr(
            desktop_module.DesktopConfig, "save_saved_language", save_saved_language
        )

        window = SimpleNamespace(
            settings_path=Path("/tmp/settings.ini"),
            set_language_action_checked=Mock(),
            retranslate_ui=Mock(),
        )

        with pytest.raises(RuntimeError, match="locale unavailable"):
            MainWindow.select_language(window, "xx")

        save_saved_language.assert_not_called()
        window.set_language_action_checked.assert_not_called()
        window.retranslate_ui.assert_not_called()


class TestDesktopResourcesChangelogPath(NoSocketsTests):
    """
    Test cases for changelog path discovery.
    """

    def test_bundled_changelog_is_preferred_over_source_changelog(
        self, monkeypatch, tmp_path
    ):
        """
        Test that the bundled changelog is preferred over the source changelog if both exist.

        :param monkeypatch: The pytest monkeypatch fixture.
        :param tmp_path: The pytest temporary path fixture.
        :return: None
        """

        bundled_dir = tmp_path / "bundle"
        bundled_changelog = bundled_dir / "CHANGELOG.md"
        bundled_changelog.parent.mkdir(parents=True)
        bundled_changelog.write_text("# Bundled", encoding="utf-8")

        source_dir = (
            tmp_path / "source" / "nextcloud_contacts_to_gequdio" / "desktop_app"
        )
        source_changelog = tmp_path / "source" / "CHANGELOG.md"
        source_changelog.parent.mkdir(parents=True)
        source_changelog.write_text("# Source", encoding="utf-8")

        monkeypatch.setattr(sys, "_MEIPASS", str(bundled_dir), raising=False)
        monkeypatch.setattr(desktop_module, "__file__", str(source_dir / "desktop.py"))

        assert DesktopResources.changelog_path() == bundled_changelog

    def test_source_changelog_is_used_when_bundled_changelog_is_missing(
        self, monkeypatch, tmp_path
    ):
        """
        Test that the source changelog is used when the bundled changelog is missing.

        :param monkeypatch: The pytest monkeypatch fixture.
        :param tmp_path: The pytest temporary path fixture.
        :return: None
        """

        bundled_dir = tmp_path / "bundle"
        bundled_dir.mkdir()

        source_dir = (
            tmp_path / "source" / "nextcloud_contacts_to_gequdio" / "desktop_app"
        )
        source_changelog = tmp_path / "source" / "CHANGELOG.md"
        source_changelog.parent.mkdir(parents=True)
        source_changelog.write_text("# Source", encoding="utf-8")

        monkeypatch.setattr(sys, "_MEIPASS", str(bundled_dir), raising=False)
        monkeypatch.setattr(desktop_module, "__file__", str(source_dir / "desktop.py"))

        assert DesktopResources.changelog_path() == source_changelog

    def test_empty_meipass_location_is_ignored(self, monkeypatch, tmp_path):
        """
        Test that an empty _MEIPASS location is ignored and the source changelog is used.

        :param monkeypatch: The pytest monkeypatch fixture.
        :param tmp_path: The pytest temporary path fixture.
        :return: None
        """

        source_dir = (
            tmp_path / "source" / "nextcloud_contacts_to_gequdio" / "desktop_app"
        )
        source_changelog = tmp_path / "source" / "CHANGELOG.md"
        source_changelog.parent.mkdir(parents=True)
        source_changelog.write_text("# Source", encoding="utf-8")

        monkeypatch.setattr(sys, "_MEIPASS", "", raising=False)
        monkeypatch.setattr(desktop_module, "__file__", str(source_dir / "desktop.py"))

        assert DesktopResources.changelog_path() == source_changelog

    def test_changelog_directory_is_not_treated_as_a_file(self, monkeypatch, tmp_path):
        """
        Test that a changelog directory is not treated as a file.

        :param monkeypatch: The pytest monkeypatch fixture.
        :param tmp_path: The pytest temporary path fixture.
        :return: None
        """

        bundled_dir = tmp_path / "bundle"
        (bundled_dir / "CHANGELOG.md").mkdir(parents=True)

        source_dir = (
            tmp_path / "source" / "nextcloud_contacts_to_gequdio" / "desktop_app"
        )
        source_dir.mkdir(parents=True)

        monkeypatch.setattr(sys, "_MEIPASS", str(bundled_dir), raising=False)
        monkeypatch.setattr(desktop_module, "__file__", str(source_dir / "desktop.py"))

        assert DesktopResources.changelog_path() is None

    def test_missing_bundled_and_source_changelogs_return_none(
        self, monkeypatch, tmp_path
    ):
        """
        Test that missing bundled and source changelogs return None.

        :param monkeypatch: The pytest monkeypatch fixture.
        :param tmp_path: The pytest temporary path fixture.
        :return: None
        """

        source_dir = (
            tmp_path / "source" / "nextcloud_contacts_to_gequdio" / "desktop_app"
        )
        source_dir.mkdir(parents=True)

        monkeypatch.setattr(sys, "_MEIPASS", None, raising=False)
        monkeypatch.setattr(desktop_module, "__file__", str(source_dir / "desktop.py"))

        assert DesktopResources.changelog_path() is None
