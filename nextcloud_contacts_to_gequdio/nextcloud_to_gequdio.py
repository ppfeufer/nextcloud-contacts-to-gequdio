"""
Nextcloud Contacts to GEQUDIO Contact XML Converter

This script connects to a Nextcloud instance via WebDAV, retrieves contacts from a
specified addressbook, and converts them into GEQUDIO-compatible contact XML format.

Requirements:
- requests
"""

# Lazy modules
__lazy_modules__ = ["nextcloud_contacts_to_gequdio.types"]

# Standard Library
import argparse
import configparser
import os
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import urljoin

# Third Party
import requests
from requests.auth import HTTPBasicAuth

# Nextcloud Contacts to GEQUDIO
from nextcloud_contacts_to_gequdio import __github_repo__, __version__

if TYPE_CHECKING:  # pragma: no cover
    # Third Party
    from requests import Response, Session

    # Nextcloud Contacts to GEQUDIO
    from nextcloud_contacts_to_gequdio.types import NextcloudSettings


class NextcloudWebDAVClient:
    """
    Minimal WebDAV client for Nextcloud Contacts.
    """

    def __init__(
        self,
        settings_path: str | os.PathLike[str] | None = None,
        output_path: str | os.PathLike[str] | None = None,
    ) -> None:
        """
        Initializes the Nextcloud WebDAV client.
        """

        self.settings_path = (
            Path(settings_path)
            if settings_path is not None
            else Path(self._get_venv_path()).parent / "settings.ini"
        )
        self.output_path = (
            Path(output_path)
            if output_path is not None
            else self.settings_path.parent / "gequdio.xml"
        )

        settings = self.load_settings(str(self.settings_path))
        url = self.ensure_https_scheme(settings["url"])
        username = settings["username"]
        password = settings["password"]
        addressbook = settings["addressbook"]
        verify_ssl = settings["verify_ssl"]

        self.base_url = urljoin(
            url.rstrip("/") + "/",  # Ensure trailing slash for proper URL joining
            f"remote.php/dav/addressbooks/users/{username}/{addressbook}/",
        )
        self.session: "Session" = requests.Session()
        self.session.auth = HTTPBasicAuth(username=username, password=password)
        self.verify_ssl = verify_ssl

    @staticmethod
    def ensure_https_scheme(url: str | None) -> str:
        """
        Ensures that the provided URL has an HTTP or HTTPS scheme. If no scheme is present,
        it defaults to HTTPS.

        :param url: The URL to normalize.
        :return: The normalized URL with an HTTP or HTTPS scheme.
        """

        if not url:
            return ""

        normalized_url = url.strip()

        if not re.match(r"^[A-Za-z][A-Za-z0-9+.-]*://", normalized_url):
            normalized_url = f"https://{normalized_url}"

        return normalized_url

    @staticmethod
    def _get_venv_path() -> str:
        """
        Returns the Python virtual environment path.

        :return: Python virtual environment path
        :rtype: str
        """

        # The first entry in sys.path is usually the python executable directory in the venv.
        venv_path = sys.path[0]

        if venv_path.endswith(os.path.sep + "bin"):
            venv_path = str(Path(venv_path).parent)

        return venv_path

    @staticmethod
    def load_settings(path: str | os.PathLike[str]) -> "NextcloudSettings":
        """
        Loads Nextcloud connection settings from an INI file.

        :param path: Path to the INI file.
        :type path: str
        :return: Dictionary with settings: url, username, password, addressbook, verify_ssl
        :rtype: dict
        """

        config = configparser.ConfigParser()
        settings_file = Path(path)

        if not settings_file.exists():
            raise FileNotFoundError(f"Settings file not found: {settings_file}")

        config.read(settings_file)

        if "nextcloud" not in config:
            raise KeyError(f"Missing 'nextcloud' section in {settings_file}")

        section = config["nextcloud"]
        addressbook = (
            section.get("addressbook", fallback="contacts").strip() or "contacts"
        )

        # print(f"Loaded settings from {settings_file}:")
        # print(f"  URL: {section.get('url')}")
        # print(f"  Username: {section.get('user')}")
        # print(f"  Addressbook: {addressbook}")

        return {
            "url": section.get("url"),
            "username": section.get("user"),
            "password": section.get("password"),
            "addressbook": addressbook,
            "verify_ssl": section.getboolean("verify_ssl", True),
        }

    @staticmethod
    def _get_user_agent() -> str:
        """
        Returns a default User-Agent string for HTTP requests.

        :return: User-Agent string
        :rtype: str
        """

        return (
            f"NextcloudContactsToGEQUDIO/{__version__} "
            f"(+{__github_repo__}) requests/{requests.__version__}"
        )

    @staticmethod
    def _extract_tel_types(key: str) -> list[str]:
        """
        Extracts telephone types from a TEL property key.

        This implementation considers only the portion before the first ':' to avoid
        including the telephone value in the parsed types. It supports:
            - TYPE=comma,separated values
            - flag-style parameters (e.g. TEL;HOME:...)
            - preserving raw values for malformed TYPE values (e.g. TYPE=HOME=WORK)

        :param key: TEL property key
        :type key: str
        :return: List of telephone types
        :rtype: list[str]
        """

        if not key:
            return []

        # Consider only the portion before the first colon
        params_part = key.split(":", 1)[0]

        # Split off the property name (e.g. "TEL") and keep parameters
        tokens = params_part.split(";")
        if len(tokens) <= 1:
            return []

        params = tokens[1:]
        types: list[str] = []

        for p in params:
            p = p.strip()

            if not p:
                continue

            if "=" in p:
                param_name, param_value = p.split("=", 1)

                if param_name.strip().upper() == "TYPE":
                    for t in param_value.split(","):
                        t_clean = t.strip().lower()

                        if t_clean:
                            types.append(t_clean)
            else:
                # flag-style parameter (e.g. HOME, WORK)
                types.append(p.lower())

        return types

    @staticmethod
    def _unfold_lines(
        lines_list: list[str], prop_pattern: re.Pattern[str]
    ) -> list[str]:
        """
        Unfolds folded lines in a vCard according to RFC 6350.

        :param lines_list: List of vCard lines
        :type lines_list: list[str]
        :param prop_pattern: Compiled regex pattern to identify property lines
        :type prop_pattern: re.Pattern[str]
        :return: List of unfolded vCard lines
        :rtype: list[str]
        """

        unfolded_local: list[str] = []

        for ln in lines_list:
            if not ln:
                continue

            if ln[0] in (" ", "\t") and unfolded_local:
                cont = ln[1:]

                if prop_pattern.match(cont):
                    unfolded_local.append(cont)
                    continue

                prev = unfolded_local[-1]
                prev_key = prev.split(":", 1)[0]
                prev_prop = prev_key.split(";", 1)[0].upper().strip()

                if prev_prop == "TEL":
                    unfolded_local[-1] += cont
                else:
                    if not prev.endswith(" ") and not cont.startswith(" "):
                        unfolded_local[-1] += " " + cont
                    else:
                        unfolded_local[-1] += cont
            else:
                unfolded_local.append(ln)

        return unfolded_local

    @staticmethod
    def _parse_vcard(vcard: str) -> tuple[str, list[tuple[str, list[str]]]]:
        """
        Parses a vCard string to extract the full name and telephone numbers with types.

        :param vcard: vCard string
        :type vcard: str
        :return: Tuple of full name and list of (number, [types])
        :rtype: tuple[str, list[tuple[str, list[str]]]]
        """

        # Normalize line endings and split
        lines = vcard.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        prop_pattern = re.compile(r"^[A-Za-z0-9\-]+(?:;.*)?:")  # matches "PROP[:|;...]"

        unfolded = NextcloudWebDAVClient._unfold_lines(lines, prop_pattern)

        name = "Unknown"
        numbers: list[tuple[str, list[str]]] = []
        prefix = None
        fn_value = None

        for line in unfolded:
            if ":" not in line:
                continue

            key, value = line.split(":", 1)
            prop = key.split(";", 1)[0].upper().strip()

            if prop == "FN":
                fn_value = value.strip() or "Unknown"

                continue

            if prop == "N":
                parts = value.split(";")

                if len(parts) >= 4 and parts[3].strip():
                    prefix = parts[3].strip()

                continue

            if prop == "TEL":
                val = value.strip()

                if not val:
                    continue

                types = NextcloudWebDAVClient._extract_tel_types(key)
                numbers.append((val, types))

        if fn_value:
            name = fn_value

            if prefix:
                name = f"{prefix} {name}"

        return name, numbers

    def download_all_contacts(self) -> list[str]:
        """
        Downloads all contacts as vCard strings.

        :return: List of vCard strings
        :rtype: list[str]
        """

        # Perform a single CardDAV REPORT to fetch all vCards in one request
        body = """<?xml version="1.0"?>
        <C:addressbook-query xmlns:D="DAV:" xmlns:C="urn:ietf:params:xml:ns:carddav">
            <D:prop>
                <D:getetag/>
                <C:address-data/>
            </D:prop>
            <C:filter/>
        </C:addressbook-query>
        """

        self.session.headers.update({"User-Agent": self._get_user_agent()})

        headers = {
            "Content-Type": 'application/xml; charset="utf-8"',
            "Depth": "1",
        }
        resp: "Response" = self.session.request(
            method="REPORT",
            url=self.base_url,
            data=body.encode("utf-8"),
            headers=headers,
            verify=self.verify_ssl,
        )

        resp.raise_for_status()

        root = ET.fromstring(resp.text)
        vcards: list[str] = []

        for response in root.findall(".//{DAV:}response"):
            addrdata = response.find(".//{urn:ietf:params:xml:ns:carddav}address-data")

            if addrdata is not None and addrdata.text:
                vcards.append(addrdata.text)

        return vcards

    def create_gequdio_contact_xml(
        self,
        vcard_list: list[str],
        write_path: str | os.PathLike[str] | None = None,
    ) -> str:
        """
        Creates GEQUDIO contact XML from a list of vCard strings.

        :param vcard_list: List of vCard strings
        :type vcard_list: list[str]
        :param write_path: Optional path to write the XML file
        :type write_path: str | os.PathLike[str] | None
        :return: GEQUDIO contact XML string
        :rtype: str
        """

        root_node = ET.Element("GEQUDIODirectory")

        # Sort contacts by full name (case-insensitive) before processing
        for vcard in sorted(vcard_list, key=lambda v: self._parse_vcard(v)[0].lower()):
            contact_name, tels = self._parse_vcard(vcard)

            contact_node = ET.SubElement(root_node, "DirectoryEntry")
            ET.SubElement(contact_node, "Name").text = contact_name

            print(
                f"Processing contact: {contact_name} with {len(tels)} telephone entries."
            )

            for number, types in tels:
                tag = next(
                    (
                        group
                        for group, keywords in (
                            # GEQUDIO sees "Telephone" as "Office", so map accordingly here
                            ("Telephone", {"work", "desk", "office"}),
                            ("Mobile", {"cell", "mobile"}),
                        )
                        if {t.strip().lower() for t in types} & keywords
                    ),
                    "Other",
                )

                # Ensure all possible nodes exist (create empty ones if missing)
                for _tag in ("Telephone", "Mobile", "Other"):
                    if contact_node.find(_tag) is None:
                        ET.SubElement(contact_node, _tag)

                el = contact_node.find(tag)
                if el is None or el.text:
                    el = ET.SubElement(contact_node, tag)

                # Normalize international prefix and remove non-numeric characters except '*'
                number = re.sub(r"^\+", "00", number)
                number = re.sub(r"[^0-9*]+", "", number)

                el.text = number

        xml_body = ET.tostring(root_node, encoding="utf-8").decode("utf-8")
        xml_str = (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            + xml_body
            + "\n"
        )

        if write_path:
            Path(write_path).write_text(xml_str, encoding="utf-8")

        return xml_str


def main() -> None:
    """
    Main function to execute the Nextcloud to GEQUDIO conversion process.

    :return: None
    :rtype: None
    """

    parser = argparse.ArgumentParser(
        prog="nextcloud-contacts-to-gequdio",
        description="Convert Nextcloud contacts to GEQUDIO XML.",
    )
    parser.add_argument(
        "-s",
        "--settings-path",
        default=None,
        help="Path to the settings INI file.",
    )
    parser.add_argument(
        "-o",
        "--output-path",
        default=None,
        help="Path for the generated GEQUDIO XML file.",
    )
    args, _unknown = parser.parse_known_args()

    client_args: dict[str, str] = {}

    if args.settings_path is not None:
        client_args["settings_path"] = args.settings_path

    if args.output_path is not None:
        client_args["output_path"] = args.output_path

    client = NextcloudWebDAVClient(**client_args)
    contacts = client.download_all_contacts()

    print(f"Fetched {len(contacts)} contacts from Nextcloud.\n")

    client.create_gequdio_contact_xml(contacts, write_path=str(client.output_path))


if __name__ == "__main__":
    main()
