"""
Qt desktop entry point for Nextcloud Contacts to GEQUDIO.
"""

# Standard Library
import configparser
import ctypes
import ctypes.wintypes
import html
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import TYPE_CHECKING

# Nextcloud Contacts to GEQUDIO
from nextcloud_contacts_to_gequdio.desktop_app.i18n import I18n
from nextcloud_contacts_to_gequdio.desktop_app.scripts.l10n import L10n

TRANSLATION = I18n().install_translation()
_ = TRANSLATION.gettext  # Single string translation function
_n = TRANSLATION.ngettext  # Plural string translation function

try:
    # Third Party
    from PySide6.QtCore import Qt, QThread, Signal
    from PySide6.QtGui import QIcon
    from PySide6.QtWidgets import (
        QApplication,
        QCheckBox,
        QDialog,
        QFileDialog,
        QFormLayout,
        QHBoxLayout,
        QLabel,
        QLineEdit,
        QMainWindow,
        QMenu,
        QMessageBox,
        QPushButton,
        QTextBrowser,
        QToolButton,
        QVBoxLayout,
        QWidget,
    )
except ImportError as import_error:
    raise SystemExit(
        _(
            "Qt desktop dependencies are not installed. "
            "Install development dependencies with: "
            "pip install 'nextcloud-contacts-to-gequdio[development]'"
        )
    ) from import_error

# Nextcloud Contacts to GEQUDIO
from nextcloud_contacts_to_gequdio import __github_repo__, __version__  # noqa: E402
from nextcloud_contacts_to_gequdio.desktop_app import __weblate_url__  # noqa: E402
from nextcloud_contacts_to_gequdio.desktop_app.changelog import (  # noqa: E402
    ChangelogParser,
)
from nextcloud_contacts_to_gequdio.nextcloud_to_gequdio import (  # noqa: E402
    NextcloudWebDAVClient,
)

if TYPE_CHECKING:  # pragma: no cover
    # Third Party
    from PySide6.QtCore import QEvent
    from PySide6.QtGui import QAction, QMouseEvent


class DesktopConfig:
    """
    Manage desktop configuration paths and settings.
    """

    @staticmethod
    def config_dir() -> Path:
        """
        Get the path to the desktop configuration directory.

        :return: The path to the desktop configuration directory.
        """

        if sys.platform == "win32":
            base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
        elif sys.platform == "darwin":
            base = Path.home() / "Library" / "Application Support"
        else:
            base = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))

        return base / "nextcloud-contacts-to-gequdio"

    @staticmethod
    def read_saved_language(settings_path: Path) -> str:
        """
        Read the persisted desktop language from the settings INI.

        :param settings_path: Settings INI path.
        :return: Locale identifier or "en".
        """

        if not settings_path.is_file():
            return "en"

        config = configparser.ConfigParser()
        config.read(settings_path, encoding="utf-8")

        if "desktop" in config:
            locale_name = config["desktop"].get("language", "").strip()

            if locale_name:
                return locale_name

        return "en"

    @staticmethod
    def save_saved_language(settings_path: Path, locale_name: str) -> None:
        """
        Persist the selected desktop language in the settings INI.

        :param settings_path: Settings INI path.
        :param locale_name: Locale identifier.
        :return: None
        """

        config = configparser.ConfigParser()

        if settings_path.is_file():
            config.read(settings_path, encoding="utf-8")

        if "desktop" not in config:
            config["desktop"] = {}

        config["desktop"]["language"] = locale_name
        settings_path.parent.mkdir(parents=True, exist_ok=True)

        with settings_path.open("w", encoding="utf-8") as settings_file:
            config.write(settings_file)


class DesktopResources:
    """
    Manage desktop resources such as icons, flags, and changelog.
    """

    @staticmethod
    def locale_flag_path(locale_name: str) -> Path | None:
        """
        Locate a local SVG or PNG flag icon for a locale.

        :param locale_name: Locale identifier.
        :return: Flag path or None.
        """

        territory = L10n.locale_territory(locale_name)

        if not territory:
            return None

        bundled_dir = getattr(sys, "_MEIPASS", None)
        normalized_locale = locale_name.replace("-", "_")
        candidates: list[Path] = []

        if bundled_dir:
            candidates.append(
                Path(bundled_dir)
                / "nextcloud_contacts_to_gequdio"
                / "desktop_app"
                / "resources"
                / "flags"
                / f"{normalized_locale}.svg"
            )

        candidates.append(
            Path(__file__).resolve().parent
            / "resources"
            / "flags"
            / f"{normalized_locale}.svg"
        )

        for candidate in candidates:
            if candidate.is_file():
                return candidate

        base_locale = normalized_locale.split("_")[0].lower()
        fallback_names = (territory.lower(), base_locale)

        for flag_name in fallback_names:
            fallback_candidates = []

            if bundled_dir:
                fallback_candidates.append(
                    Path(bundled_dir)
                    / "nextcloud_contacts_to_gequdio"
                    / "desktop_app"
                    / "resources"
                    / "flags"
                    / f"{flag_name}.svg"
                )

            fallback_candidates.append(
                Path(__file__).resolve().parent
                / "resources"
                / "flags"
                / f"{flag_name}.svg"
            )

            for candidate in fallback_candidates:
                if candidate.is_file():
                    return candidate

        return None

    @staticmethod
    def application_icon() -> QIcon:
        """
        Get the application icon as a QIcon.

        :return: The application icon as a QIcon.
        """

        candidates = []
        bundled_dir = getattr(sys, "_MEIPASS", None)

        if bundled_dir:
            candidates.append(
                Path(bundled_dir)
                / "nextcloud_contacts_to_gequdio"
                / "desktop_app"
                / "resources"
                / "appicon.png"
            )

        candidates.append(Path(__file__).resolve().parent / "resources" / "appicon.png")

        for candidate in candidates:
            if candidate.is_file():
                return QIcon(str(candidate))

        return QIcon()

    @staticmethod
    def changelog_path() -> Path | None:
        """
        Locate CHANGELOG.md in source or frozen desktop builds.

        :return: Path to CHANGELOG.md or None.
        """

        candidates = []
        bundled_dir = getattr(sys, "_MEIPASS", None)

        if bundled_dir:
            candidates.append(Path(bundled_dir) / "CHANGELOG.md")

        candidates.append(Path(__file__).resolve().parents[2] / "CHANGELOG.md")

        for candidate in candidates:
            if candidate.is_file():
                return candidate

        return None

    @staticmethod
    def latest_changelog() -> tuple[str, list[tuple[str, list[str]]]]:
        """
        Read the latest version section from CHANGELOG.md.

        :return: Tuple of release date and categorized release notes.
        """

        path = DesktopResources.changelog_path()

        if path is None:
            return ("", [])

        return ChangelogParser().latest_release(path, __version__)


class DesktopDialogs:
    """
    Manage desktop dialogs and windows.
    """

    @staticmethod
    def select_output_file(  # pylint: disable=too-many-return-statements
        parent: QMainWindow,
    ) -> str | None:
        """
        Open a file dialog to select the output file.

        :param parent: The parent QMainWindow for the file dialog.
        :return: The selected file path or None if canceled.
        """

        default_path = str(Path.home() / "gequdio.xml")

        if sys.platform == "win32":

            class OPENFILENAMEW(  # pylint: disable=too-many-instance-attributes
                ctypes.Structure
            ):
                """
                Structure for the Windows OPENFILENAMEW dialog.
                """

                _fields_ = [
                    ("lStructSize", ctypes.wintypes.DWORD),
                    ("hwndOwner", ctypes.wintypes.HWND),
                    ("hInstance", ctypes.wintypes.HANDLE),
                    ("lpstrFilter", ctypes.wintypes.LPCWSTR),
                    ("lpstrCustomFilter", ctypes.wintypes.LPWSTR),
                    ("nMaxCustFilter", ctypes.wintypes.DWORD),
                    ("nFilterIndex", ctypes.wintypes.DWORD),
                    ("lpstrFile", ctypes.wintypes.LPWSTR),
                    ("nMaxFile", ctypes.wintypes.DWORD),
                    ("lpstrFileTitle", ctypes.wintypes.LPWSTR),
                    ("nMaxFileTitle", ctypes.wintypes.DWORD),
                    ("lpstrInitialDir", ctypes.wintypes.LPCWSTR),
                    ("lpstrTitle", ctypes.wintypes.LPCWSTR),
                    ("Flags", ctypes.wintypes.DWORD),
                    ("nFileOffset", ctypes.wintypes.WORD),
                    ("nFileExtension", ctypes.wintypes.WORD),
                    ("lpstrDefExt", ctypes.wintypes.LPCWSTR),
                    ("lCustData", ctypes.wintypes.LPARAM),
                    ("lpfnHook", ctypes.c_void_p),
                    ("lpTemplateName", ctypes.wintypes.LPCWSTR),
                    ("pvReserved", ctypes.c_void_p),
                    ("dwReserved", ctypes.wintypes.DWORD),
                    ("FlagsEx", ctypes.wintypes.DWORD),
                ]

            buffer = ctypes.create_unicode_buffer(default_path, 32768)

            filter_text = (
                _("XML files (*.xml)")
                + "\x00*.xml\x00"
                + _("All files (*.*)")
                + "\x00*.*\x00"
            )

            dialog = OPENFILENAMEW()
            dialog.lStructSize = ctypes.sizeof(  # pylint: disable=invalid-name
                OPENFILENAMEW
            )
            dialog.hwndOwner = 0  # pylint: disable=invalid-name
            dialog.lpstrFilter = filter_text  # pylint: disable=invalid-name
            dialog.nFilterIndex = 1  # pylint: disable=invalid-name
            dialog.lpstrFile = ctypes.cast(  # pylint: disable=invalid-name
                buffer, ctypes.wintypes.LPWSTR
            )
            dialog.nMaxFile = ctypes.sizeof(  # pylint: disable=invalid-name
                buffer
            ) // ctypes.sizeof(ctypes.c_wchar)
            dialog.lpstrInitialDir = str(Path.home())  # pylint: disable=invalid-name
            dialog.lpstrTitle = _("Save GEQUDIO XML")  # pylint: disable=invalid-name
            dialog.Flags = 2 | 2048 | 4 | 524288  # pylint: disable=invalid-name
            dialog.lpstrDefExt = "xml"  # pylint: disable=invalid-name

            commdlg = ctypes.windll.comdlg32
            commdlg.GetSaveFileNameW.argtypes = [ctypes.POINTER(OPENFILENAMEW)]
            commdlg.GetSaveFileNameW.restype = ctypes.wintypes.BOOL

            if commdlg.GetSaveFileNameW(ctypes.byref(dialog)):
                return buffer.value

            return None

        if sys.platform.startswith("linux"):
            zenity = shutil.which("zenity")

            if zenity:
                result = subprocess.run(
                    [
                        zenity,
                        "--file-selection",
                        "--save",
                        "--confirm-overwrite",
                        "--title=" + _("Save GEQUDIO XML"),
                        "--filename=" + default_path,
                        "--file-filter=" + _("XML files") + " | *.xml",
                        "--file-filter=" + _("All files") + " | *.*",
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )

                if result.returncode == 0:
                    return result.stdout.strip() or None

                return None

            kdialog = shutil.which("kdialog")

            if kdialog:
                result = subprocess.run(
                    [
                        kdialog,
                        "--getsavefilename",
                        default_path,
                        "*.xml|XML files",
                        "*.*|All files",
                        "--title",
                        _("Save GEQUDIO XML"),
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )

                if result.returncode == 0:
                    return result.stdout.strip() or None

                return None

        output_path, _selected_filter = QFileDialog.getSaveFileName(
            parent,
            _("Save GEQUDIO XML"),
            default_path,
            _("XML files (*.xml)") + ";;" + _("All files (*.*)"),
            options=QFileDialog.Option(0),
        )

        return output_path or None

    @staticmethod
    def configure_fixed_size_window(
        window: QWidget, window_type: Qt.WindowType
    ) -> None:
        """
        Configure a window with a fixed title-bar style and static size.

        :param window: Window or dialog to configure.
        :param window_type: Base Qt window type.
        :return: None
        """

        window.setWindowFlags(
            window_type
            | Qt.WindowType.WindowTitleHint
            | Qt.WindowType.WindowCloseButtonHint
            | Qt.WindowType.WindowSystemMenuHint
            | Qt.WindowType.MSWindowsFixedSizeDialogHint
        )
        window.setMinimumSize(window.size())
        window.setMaximumSize(window.size())

    @staticmethod
    def show_about_dialog(  # pylint: disable=too-many-locals
        parent: QMainWindow,
    ) -> None:
        """
        Show the application About dialog.

        :param parent: Parent main window.
        :return: None
        """

        dialog = QDialog(parent)
        dialog.setWindowTitle(_("About Nextcloud Contacts to GEQUDIO"))
        dialog.setWindowIcon(DesktopResources.application_icon())
        dialog.setMinimumWidth(620)
        dialog.setMinimumHeight(520)

        layout = QVBoxLayout(dialog)

        header = QHBoxLayout()

        logo = QLabel()
        logo.setPixmap(DesktopResources.application_icon().pixmap(96, 96))

        header.addWidget(logo)

        title = QLabel(
            f"<b>{_('Nextcloud Contacts to GEQUDIO')}</b><br>{_('Version')} {html.escape(__version__)}"
        )
        title.setTextFormat(Qt.TextFormat.RichText)
        title.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)

        header.addWidget(title)
        header.addStretch()

        layout.addLayout(header)

        release_date, sections = DesktopResources.latest_changelog()

        changelog_url = f"{__github_repo__.rstrip('/')}/blob/master/CHANGELOG.md"
        changelog_html = ""

        if sections:
            heading = "<b>"
            heading += _("What's New in Version {version}").format(
                version=html.escape(__version__)
            )

            if release_date:
                heading += f" ({html.escape(release_date)})"

            heading += "</b>"
            changelog_html = f"<p>{heading}</p>"

            for section_name, notes in sections:
                changelog_html += f"<p><b>{html.escape(section_name)}</b></p><ul>"

                for note in notes:
                    changelog_html += (
                        f"<li>{ChangelogParser().markdown_to_html(note)}</li>"
                    )

                changelog_html += "</ul>"

        browser = QTextBrowser()
        browser.setOpenExternalLinks(True)
        browser.setHtml(
            "<p>"
            + _(
                "Convert your Nextcloud Contacts to an XML file that your GEQUDIO phone can read."
            )
            + "</p>"
            + f"<p><b>{_('Author')}:</b> Peter Pfeufer<br>"
            + f"<b>{_('License')}:</b> GPL-3.0-or-later<br>"
            + f"""<a href="{html.escape(__github_repo__, quote=True)}">{_('GitHub Repository')}</a> """
            + f"""| <a href="{html.escape(changelog_url, quote=True)}">{_('Full Changelog')}</a> """
            + f"""| <a href="{html.escape(__weblate_url__, quote=True)}">{_('Translation')}</a> """
            + f"""| <a href="https://ko-fi.com/ppfeufer">{_('Buy Me a Coffee!')}</a></p>"""
            + changelog_html
        )

        layout.addWidget(browser)

        close_button = QPushButton(_("Close"))
        close_button.clicked.connect(dialog.accept)

        layout.addWidget(close_button)

        dialog.adjustSize()

        DesktopDialogs.configure_fixed_size_window(dialog, Qt.WindowType.Dialog)

        dialog.exec()


class ExportWorker(QThread):
    """
    Worker thread to export contacts from Nextcloud to GEQUDIO XML.
    """

    finished = Signal(int, str)
    failed = Signal(str)

    def __init__(self, settings_path: Path, output_path: Path) -> None:
        """
        Initialize the ExportWorker with the settings and output paths.

        :param settings_path: The path to the settings file.
        :param output_path: The path to the output file.
        """

        super().__init__()

        self.settings_path = settings_path
        self.output_path = output_path

    def run(self) -> None:
        """
        Run the export process in a separate thread.

        :return: None
        """

        try:
            client = NextcloudWebDAVClient(
                settings_path=self.settings_path,
                output_path=self.output_path,
            )
            contacts = client.download_all_contacts()

            client.create_gequdio_contact_xml(
                contacts,
                write_path=str(self.output_path),
            )

            self.finished.emit(len(contacts), str(self.output_path))
        except Exception as export_error:  # pylint: disable=broad-exception-caught
            self.failed.emit(str(export_error))


class MainWindow(QMainWindow):  # pylint: disable=too-many-instance-attributes
    """
    Main window for the Nextcloud Contacts to GEQUDIO desktop application.
    """

    def __init__(self) -> None:
        """
        Initialize the main window and its components.
        """

        super().__init__()

        self.setWindowTitle(_("Nextcloud Contacts to GEQUDIO"))
        self.setWindowIcon(DesktopResources.application_icon())

        self.config_dir = DesktopConfig.config_dir()
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.settings_path = self.config_dir / "settings.ini"
        self.worker = None

        content = self._setup_content()
        self.setCentralWidget(content)

        self._setup_menu_bar()
        self.retranslate_ui()

        self.save_button.clicked.connect(self.save_settings)
        self.export_button.clicked.connect(self.export_contacts)
        self.url.textChanged.connect(self._update_nextcloud_url_notice)
        self.load_settings()
        self.adjustSize()  # Adjusting the size of the application window to fit the content

        fixed_geometry = self.frameGeometry()
        fixed_geometry.setWidth(round(fixed_geometry.height() * 16 / 9))

        self.setGeometry(fixed_geometry)
        self._fixed_geometry = self.frameGeometry()

        DesktopDialogs.configure_fixed_size_window(self, Qt.WindowType.Window)

    def showFullScreen(self) -> None:  # pylint: disable=invalid-name
        """
        Prevent fullscreen mode for this fixed-size application window.

        :return: None
        """

        self.showNormal()

    def showMaximized(self) -> None:  # pylint: disable=invalid-name
        """
        Prevent maximized mode for this fixed-size application window.

        :return: None
        """

        self.showNormal()

    def setWindowState(  # pylint: disable=invalid-name
        self, state: "Qt.WindowState"
    ) -> None:
        """
        Ignore fullscreen and maximized state requests.

        :param state: Requested Qt window state.
        :return: None
        """

        if state & (Qt.WindowState.WindowFullScreen | Qt.WindowState.WindowMaximized):
            super().setWindowState(Qt.WindowState.WindowNoState)

            return

        super().setWindowState(state)

    def changeEvent(self, event: "QEvent") -> None:  # pylint: disable=invalid-name
        """
        Restore fixed window geometry after window-state changes.

        :param event: Qt window state/event.
        :return: None
        """

        super().changeEvent(event)

        if event.type() == event.Type.WindowStateChange:
            if self.isFullScreen() or self.isMaximized():
                super().setWindowState(Qt.WindowState.WindowNoState)

                if hasattr(self, "_fixed_geometry"):
                    self.setGeometry(self._fixed_geometry)

    def mouseDoubleClickEvent(  # pylint: disable=invalid-name
        self, event: "QMouseEvent"
    ) -> None:
        """
        Ignore title-bar double-click maximize requests.

        :param event: Mouse event.
        :return: None
        """

        event.ignore()

    def _setup_content(self) -> QWidget:
        """
        Set up the main content layout of the application.

        :return: The central widget containing the main content layout.
        """

        spacer_height = 12
        central = QWidget()
        layout = QVBoxLayout(central)
        layout.setContentsMargins(25, 25, 25, 25)
        form = QFormLayout()
        form.setVerticalSpacing(spacer_height)

        self.url = QLineEdit()
        self.user = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.addressbook = QLineEdit("contacts")
        self.verify_ssl = QCheckBox(_("Verify SSL Certificate"))
        self.verify_ssl.setChecked(True)

        self.nextcloud_url_label = QLabel(_("Nextcloud URL") + ":")
        self.nextcloud_url_notice = QLabel()
        self.nextcloud_url_notice.setWordWrap(True)
        self.nextcloud_url_notice.setFixedHeight(
            self.nextcloud_url_notice.fontMetrics().height()
        )
        self.url_scheme_notice = self.nextcloud_url_notice
        self.username_label = QLabel(_("Username") + ":")
        self.password_label = QLabel(_("Password") + ":")
        self.addressbook_label = QLabel(_("Addressbook") + ":")

        form.addRow(self.nextcloud_url_label, self.url)
        form.addRow("", self.nextcloud_url_notice)
        form.addRow(self.username_label, self.user)
        form.addRow(self.password_label, self.password)
        form.addRow(self.addressbook_label, self.addressbook)
        form.addRow("", self.verify_ssl)

        layout.addLayout(form)
        layout.addSpacing(spacer_height)

        buttons = QHBoxLayout()

        self.save_button = QPushButton(_("Save settings"))
        self.export_button = QPushButton(_("Create GEQUDIO XML"))

        buttons.addWidget(self.save_button)
        buttons.addWidget(self.export_button)

        layout.addLayout(buttons)
        layout.addSpacing(spacer_height)

        self.settings_status = QLabel(_("Settings") + f": {self.settings_path}")
        self.settings_status.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )

        layout.addWidget(self.settings_status)

        self.status = QLabel(_("Ready"))
        self.status.setWordWrap(True)
        self.status.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.status.setFixedHeight(self.status.fontMetrics().height() * 3)

        layout.addWidget(self.status)

        return central

    def _update_nextcloud_url_notice(self, url: str | None = None) -> None:
        """
        Update the notice label for the Nextcloud URL field based on the presence of a scheme.

        :param url: The URL to check for a scheme.
        :return: None
        """

        raw_url = self.url.text().strip() if url is None else url.strip()
        has_scheme = re.match(
            r"^[A-Za-z][A-Za-z0-9+.-]*://",
            raw_url,
            flags=re.IGNORECASE,
        )
        missing_scheme = bool(raw_url) and has_scheme is None

        self.nextcloud_url_notice.setText(
            _("Scheme missing (http or https). HTTPS will be assumed.")
            if missing_scheme
            else ""
        )
        self.nextcloud_url_notice.setStyleSheet(
            "color: palette(link);" if missing_scheme else ""
        )

    def _setup_menu_bar(self) -> None:
        """
        Create the Language and Help menus in the menu bar.

        :return: None
        """

        menu_bar = self.menuBar()
        available_locales = I18n().available_languages()
        language_menu = None
        language_button = None

        if available_locales:
            language_menu = QMenu("&" + _("Language"), menu_bar)
            language_menu.setStyleSheet(
                "QMenu::item:checked {"
                " background-color: palette(highlight);"
                " color: palette(highlighted-text);"
                " }"
            )

            self.language_actions = {}
            self.language_action_labels = {}

            english_action = self._create_language_action(
                language_menu,
                "en",
                "English",
            )

            self.language_actions["en"] = english_action
            self.language_action_labels["en"] = "English"

            for locale_name in available_locales:
                action = self._create_language_action(
                    language_menu,
                    locale_name,
                    I18n.language_name(locale_name),
                )

                self.language_actions[locale_name] = action
                self.language_action_labels[locale_name] = I18n.language_name(
                    locale_name
                )

        help_menu = QMenu("&" + _("Help"), menu_bar)
        about_action = help_menu.addAction(_("About…"))
        about_action.triggered.connect(
            lambda: (help_menu.close(), DesktopDialogs.show_about_dialog(self))
        )

        self.about_action = about_action

        help_button = QToolButton(menu_bar)
        help_button.setText("&" + _("Help"))
        help_button.setAutoRaise(True)
        help_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
        help_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
        help_button.clicked.connect(
            lambda: self._show_clamped_menu(help_menu, help_button)
        )
        menu_bar.setCornerWidget(help_button, Qt.Corner.TopRightCorner)

        if language_menu is not None:
            language_button = QToolButton(menu_bar)
            language_button.setText("&" + _("Language"))
            language_button.setAutoRaise(True)
            language_button.setPopupMode(QToolButton.ToolButtonPopupMode.InstantPopup)
            language_button.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextOnly)
            language_button.clicked.connect(
                lambda: self._show_clamped_menu(language_menu, language_button)
            )
            menu_bar.setCornerWidget(language_button, Qt.Corner.TopLeftCorner)
        else:
            language_button = None

        self.language_menu = language_menu
        self.language_button = language_button
        self.help_menu = help_menu
        self.help_button = help_button
        self.set_language_action_checked(
            DesktopConfig.read_saved_language(self.settings_path)
        )

    def _create_language_action(
        self, menu: QMenu, locale_name: str, label: str
    ) -> "QAction":
        """
        Create a native checkable language menu action.

        :param menu: Parent language menu.
        :param locale_name: Locale identifier.
        :param label: Display label.
        :return: QAction.
        """

        action = menu.addAction("○ " + label)
        action.setCheckable(True)
        action.triggered.connect(
            lambda checked=False, locale=locale_name: (
                menu.close(),
                self.select_language(locale),
            )
        )

        flag_path = DesktopResources.locale_flag_path(locale_name)

        if flag_path is not None:
            action.setIcon(QIcon(str(flag_path)))
        else:
            action.setIconVisibleInMenu(False)

        return action

    def _show_clamped_menu(self, menu: QMenu, button: QToolButton) -> None:
        """
        Show a corner menu fully inside the main window.

        :param menu: Menu to show.
        :param button: Corner tool button.
        :return: None
        """

        position = button.mapToGlobal(button.rect().bottomLeft())
        window_rect = self.frameGeometry()
        menu_width = menu.sizeHint().width()

        position.setX(
            max(window_rect.left(), min(position.x(), window_rect.right() - menu_width))
        )
        menu.exec(position)

    def set_language_action_checked(self, locale_name: str) -> None:
        """
        Mark the selected locale action in the Language menu.

        :param locale_name: Locale identifier.
        :return: None
        """

        for locale, action in getattr(self, "language_actions", {}).items():
            label = getattr(self, "language_action_labels", {}).get(locale, locale)

            action.setChecked(locale == locale_name)
            action.setText(label)

    def select_language(self, locale_name: str) -> None:
        """
        Switch the desktop application language immediately.

        :param locale_name: Locale identifier or "en".
        :return: None
        """

        global _, _n  # pylint: disable=global-statement

        translation = I18n().install_language(locale_name)
        _ = translation.gettext
        _n = translation.ngettext

        DesktopConfig.save_saved_language(self.settings_path, locale_name)

        self.set_language_action_checked(locale_name)

        retranslate_ui = getattr(self, "retranslate_ui", None)

        if retranslate_ui is not None:
            retranslate_ui()

    def retranslate_ui(self) -> None:
        """
        Update all translatable UI strings for the active language.

        :return: None
        """

        app_name = _("Nextcloud Contacts to GEQUDIO")

        self.setWindowTitle(app_name)
        self.verify_ssl.setText(_("Verify SSL Certificate"))
        self.save_button.setText(_("Save settings"))
        self.export_button.setText(_("Create GEQUDIO XML"))
        self.nextcloud_url_label.setText(_("Nextcloud URL") + ":")
        self.username_label.setText(_("Username") + ":")
        self.password_label.setText(_("Password") + ":")
        self.addressbook_label.setText(_("Addressbook") + ":")
        self.status.setText(_("Ready"))
        self.settings_status.setText(_("Settings") + f": {self.settings_path}")

        if hasattr(self, "_update_nextcloud_url_notice"):
            self._update_nextcloud_url_notice()

        if getattr(self, "language_button", None) is not None:
            self.language_button.setText("&" + _("Language"))

        if getattr(self, "language_menu", None) is not None:
            self.language_menu.setTitle("&" + _("Language"))

        self.help_button.setText("&" + _("Help"))
        self.help_menu.setTitle("&" + _("Help"))
        self.about_action.setText(_("About…"))

    def load_settings(self) -> None:
        """
        Load settings from the configuration file and populate the UI fields.

        :return: None
        """

        if not self.settings_path.exists():
            return

        config = configparser.ConfigParser()
        config.read(self.settings_path)

        if "nextcloud" not in config:
            return

        section = config["nextcloud"]

        self.url.setText(section.get("url", ""))
        self.user.setText(section.get("user", ""))
        self.password.setText(section.get("password", ""))
        self.addressbook.setText(section.get("addressbook", "contacts"))
        self.verify_ssl.setChecked(section.getboolean("verify_ssl", True))

    def save_settings(self) -> bool:
        """
        Save the current settings to the configuration file.

        :return: True if the settings were saved successfully, False otherwise.
        """

        config = configparser.ConfigParser()

        if self.settings_path.is_file():
            config.read(self.settings_path, encoding="utf-8")

        config["nextcloud"] = {
            "url": self.url.text().strip(),
            "user": self.user.text().strip(),
            "password": self.password.text(),
            "addressbook": self.addressbook.text().strip() or "contacts",
            "verify_ssl": "True" if self.verify_ssl.isChecked() else "False",
        }

        try:
            with self.settings_path.open("w", encoding="utf-8") as settings_file:
                config.write(settings_file)

            self.status.setText(_("Settings saved."))

            return True
        except OSError as save_error:
            QMessageBox.critical(self, _("Could not save settings"), str(save_error))

            return False

    def export_contacts(self) -> None:
        """
        Export contacts to an XML file.

        :return: None
        """

        if not self.save_settings():
            return

        output_path = DesktopDialogs.select_output_file(self)

        if not output_path:
            self.status.setText(_("XML export cancelled."))

            return

        if not output_path.lower().endswith(".xml"):
            output_path += ".xml"

        self.export_button.setEnabled(False)
        self.save_button.setEnabled(False)
        self.status.setText(_("Fetching contacts…"))
        self.worker = ExportWorker(self.settings_path, Path(output_path))
        self.worker.finished.connect(self.export_finished)
        self.worker.failed.connect(self.export_failed)
        self.worker.start()

    def export_finished(self, count: int, output: str) -> None:
        """
        Handle the completion of the export process.

        :param count: The number of contacts exported.
        :param output: The path to the output XML file.
        :return: None
        """

        self.export_button.setEnabled(True)
        self.save_button.setEnabled(True)
        self.status.setText(
            _n(
                "Created {count} contact in:\n{output}",
                "Created {count} contacts in:\n{output}",
                count,
            ).format(
                count=count,
                output=output,
            )
        )

    def export_failed(self, message: str) -> None:
        """
        Handle a failed export process.

        :param message: The error message describing the failure.
        :return: None
        """

        self.export_button.setEnabled(True)
        self.save_button.setEnabled(True)
        self.status.setText(_("Export failed."))

        QMessageBox.critical(self, _("Export failed."), message)


def main() -> None:
    """
    Main entry point for the desktop application.

    :return: None
    """

    app = QApplication(sys.argv)
    startup_settings_path = DesktopConfig.config_dir() / "settings.ini"
    saved_language = DesktopConfig.read_saved_language(startup_settings_path)

    global TRANSLATION, _, _n  # pylint: disable=global-statement

    TRANSLATION = I18n().install_language(saved_language)
    _ = TRANSLATION.gettext
    _n = TRANSLATION.ngettext

    app.setApplicationName("Nextcloud Contacts to GEQUDIO")
    app.setDesktopFileName("nextcloud-contacts-to-gequdio")
    app.setWindowIcon(DesktopResources.application_icon())

    window = MainWindow()
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
