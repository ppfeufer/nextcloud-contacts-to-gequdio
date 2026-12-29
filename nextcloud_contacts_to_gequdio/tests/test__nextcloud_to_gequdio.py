"""
Test cases for the Nextcloud Contacts to GEQUDIO XML generation and related functionality.
"""

# Standard Library
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from unittest.mock import ANY, MagicMock, Mock, patch

# Third Party
import pytest
import requests

# Nextcloud Contacts to GEQUDIO
from nextcloud_contacts_to_gequdio import __version__
from nextcloud_contacts_to_gequdio.nextcloud_to_gequdio import (
    NextcloudWebDAVClient,
    main,
)
from nextcloud_contacts_to_gequdio.tests import NoSocketsTests


class TestNextcloudWebDAVClientLoadSettings(NoSocketsTests):
    """
    Test cases for the load_settings function.
    """

    def test_loads_settings_returns_correct_values_for_valid_ini(self):
        """
        Test that load_settings returns correct values for a valid INI file.

        :return: None
        """

        valid_ini = Path("valid.ini")
        valid_ini.write_text(
            "[nextcloud]\nurl=https://example.com\nuser=test_user\npassword=test_pass\naddressbook=my_contacts\nverify_ssl=False"
        )

        result = NextcloudWebDAVClient.load_settings(str(valid_ini))

        assert result["url"] == "https://example.com"
        assert result["username"] == "test_user"
        assert result["password"] == "test_pass"
        assert result["addressbook"] == "my_contacts"
        assert result["verify_ssl"] is False

        valid_ini.unlink()

    def test_loads_settings_uses_default_addressbook_when_missing(self):
        """
        Test that load_settings uses default addressbook when missing.

        :return: None
        """

        default_ini = Path("default.ini")
        default_ini.write_text(
            "[nextcloud]\nurl=https://example.com\nuser=test_user\npassword=test_pass\nverify_ssl=True"
        )

        result = NextcloudWebDAVClient.load_settings(str(default_ini))

        assert result["addressbook"] == "contacts"

        default_ini.unlink()

    def test_loads_settings_raises_file_not_found_for_nonexistent_file(self):
        """
        Test that load_settings raises FileNotFoundError for nonexistent file.

        :return: None
        """

        with pytest.raises(FileNotFoundError):
            NextcloudWebDAVClient.load_settings("nonexistent.ini")

    def test_loads_settings_raises_key_error_for_missing_nextcloud_section(self):
        """
        Test that load_settings raises KeyError for missing nextcloud section.

        :return: None
        """

        invalid_ini = Path("invalid.ini")
        invalid_ini.write_text("[wrong_section]\nkey=value")

        with pytest.raises(KeyError):
            NextcloudWebDAVClient.load_settings(str(invalid_ini))

        invalid_ini.unlink()

    def test_loads_settings_sets_default_addressbook_when_omitted(self):
        """
        Test that load_settings uses the default addressbook when omitted.

        :return: None
        """

        empty_ini = Path("empty_addressbook.ini")
        empty_ini.write_text(
            "[nextcloud]\nurl=https://example.com\nuser=test_user\n"
            "password=test_pass\nverify_ssl=True"
        )

        result = NextcloudWebDAVClient.load_settings(str(empty_ini))

        assert result["addressbook"] == "contacts"  # Default is used when omitted

        empty_ini.unlink()

    def test_loads_settings_preserves_empty_addressbook(self):
        """
        Test that load_settings preserves an explicitly empty addressbook.

        :return: None
        """

        empty_ini = Path("empty_addressbook.ini")
        empty_ini.write_text(
            "[nextcloud]\nurl=https://example.com\nuser=test_user\npassword=test_pass\naddressbook=\nverify_ssl=True"
        )

        result = NextcloudWebDAVClient.load_settings(str(empty_ini))

        assert result["addressbook"] == "contacts"  # Default is used when empty

        empty_ini.unlink()

    def test_loads_settings_preserves_provided_addressbook(self):
        """
        Test that load_settings preserves provided addressbook.

        :return: None
        """

        custom_ini = Path("custom_addressbook.ini")
        custom_ini.write_text(
            "[nextcloud]\nurl=https://example.com\nuser=test_user\npassword=test_pass\naddressbook=my_contacts\nverify_ssl=True"
        )

        result = NextcloudWebDAVClient.load_settings(str(custom_ini))

        assert result["addressbook"] == "my_contacts"

        custom_ini.unlink()


class TestNextcloudWebDAVClientHelperGetUserAgent(NoSocketsTests):
    """
    Test cases for the NextcloudWebDAVClient._get_user_agent method.
    """

    def test_user_agent_contains_correct_app_version(self):
        """
        Test that the user agent contains the correct application version.

        :return: None
        """

        result = NextcloudWebDAVClient._get_user_agent()

        assert f"NextcloudContactsToGEQUDIO/{__version__}" in result

    def test_user_agent_contains_correct_requests_version(self):
        """
        Test that the user agent contains the correct requests library version.

        :return: None
        """

        result = NextcloudWebDAVClient._get_user_agent()

        assert f"requests/{requests.__version__}" in result

    def test_user_agent_contains_correct_repository_url(self):
        """
        Test that the user agent contains the correct repository URL.

        :return: None
        """

        result = NextcloudWebDAVClient._get_user_agent()

        assert "+https://github.com/ppfeufer/nextcloud-contacts-to-gequdio" in result


class TestNextcloudWebDAVClientInit(NoSocketsTests):
    """
    Test cases for the NextcloudWebDAVClient initialization.
    """

    def test_nextcloud_client_assumes_https_without_changing_settings(
        self, tmp_path, monkeypatch
    ):
        """
        Test that NextcloudWebDAVClient assumes HTTPS without changing settings.

        :param tmp_path: Temporary path provided by pytest for testing.
        :param monkeypatch: pytest monkeypatch fixture for modifying environment variables.
        :return: None
        """
        settings_file = tmp_path / "settings.ini"
        settings_file.write_text(
            "[nextcloud]\n"
            "url=example.com\n"
            "user=test_user\n"
            "password=test_pass\n"
            "addressbook=contacts\n"
            "verify_ssl=True"
        )

        monkeypatch.setattr(sys, "path", [str(tmp_path / "venv" / "bin")])
        client = NextcloudWebDAVClient(settings_path=settings_file)

        assert client.base_url == (
            "https://example.com/remote.php/dav/addressbooks/users/"
            "test_user/contacts/"
        )
        assert "url=example.com" in settings_file.read_text(encoding="utf-8")

    def test_nextcloud_client_initializes_from_settings_file(
        self, tmp_path, monkeypatch
    ):
        """
        Test that Nextcloud client initializes correctly from the settings file.

        :param tmp_path: Temporary path provided by pytest for testing.
        :param monkeypatch: pytest monkeypatch fixture for modifying environment variables.
        :return: None
        """

        settings_file = tmp_path / "settings.ini"
        settings_file.write_text(
            "[nextcloud]\n"
            "url=https://example.com\n"
            "user=test_user\n"
            "password=test_pass\n"
            "addressbook=contacts\n"
            "verify_ssl=False"
        )

        monkeypatch.setattr(sys, "path", [str(tmp_path / "venv" / "bin")])
        client = NextcloudWebDAVClient()

        assert client.base_url == (
            "https://example.com/remote.php/dav/addressbooks/users/"
            "test_user/contacts/"
        )
        assert client.session.auth.username == "test_user"
        assert client.verify_ssl is False

    @pytest.mark.parametrize("executable_path", ["/path/to/venv/bin", "/path/to/venv"])
    def test_nextcloud_client_uses_default_settings_path(
        self, monkeypatch, executable_path
    ):
        """
        Test that NextcloudWebDAVClient uses the default settings path when no path is provided.

        :param monkeypatch: pytest monkeypatch fixture for modifying environment variables.
        :param executable_path: Path to the executable for testing.
        :return: None
        """

        settings = {
            "url": "https://example.com",
            "username": "test_user",
            "password": "test_pass",
            "addressbook": "contacts",
            "verify_ssl": True,
        }
        monkeypatch.setattr(sys, "path", [executable_path])
        load_settings = Mock(return_value=settings)
        monkeypatch.setattr(NextcloudWebDAVClient, "load_settings", load_settings)

        client = NextcloudWebDAVClient()

        load_settings.assert_called_once_with("/path/to/settings.ini")
        assert client.output_path == Path("/path/to/gequdio.xml")


class TestNextcloudWebDAVClientHelperParseVCard(NoSocketsTests):
    """
    Test cases for the NextcloudWebDAVClient._parse_vcard method.
    """

    def test_parse_vcard_handles_vcard_with_no_properties(self):
        """
        Test that _parse_vcard handles a vCard with no properties.

        :return: None
        """

        vcard = "BEGIN:VCARD\nEND:VCARD"
        name, numbers = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "Unknown"
        assert numbers == []

    def test_parse_vcard_handles_vcard_with_only_whitespace(self):
        """
        Test that _parse_vcard handles a vCard with only whitespace.

        :return: None
        """

        vcard = "BEGIN:VCARD\n   \nEND:VCARD"
        name, numbers = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "Unknown"
        assert numbers == []

    def test_parse_vcard_handles_vcard_with_invalid_property_format(self):
        """
        Test that _parse_vcard handles a vCard with invalid property format.

        :return: None
        """

        vcard = "BEGIN:VCARD\nINVALID_PROPERTY\nFN:John Doe\nEND:VCARD"
        name, numbers = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "John Doe"
        assert numbers == []

    def test_parse_vcard_handles_vcard_with_multiple_folded_properties(self):
        """
        Test that _parse_vcard handles a vCard with multiple folded properties.

        :return: None
        """

        vcard = (
            "BEGIN:VCARD\nFN:John\n Doe\nTEL;TYPE=HOME:123\n 456789\n"
            "TEL;TYPE=CELL:987\n 654321\nEND:VCARD"
        )
        name, numbers = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "John Doe"
        assert numbers == [("123456789", ["home"]), ("987654321", ["cell"])]

    def test_parse_vcard_handles_vcard_with_empty_tel_property(self):
        """
        Test that _parse_vcard handles a vCard with an empty TEL property.

        :return: None
        """

        vcard = "BEGIN:VCARD\nFN:John Doe\nTEL:\nEND:VCARD"
        name, numbers = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "John Doe"
        assert numbers == []

    def test_parse_vcard_handles_vcard_with_tel_property_without_value(self):
        """
        Test that _parse_vcard handles a vCard with a TEL property without value.

        :return: None
        """

        vcard = "BEGIN:VCARD\nFN:John Doe\nTEL;TYPE=HOME:\nEND:VCARD"
        name, numbers = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "John Doe"
        assert numbers == []

    def test_parse_vcard_handles_vcard_with_duplicate_properties(self):
        """
        Test that _parse_vcard handles a vCard with duplicate properties.

        :return: None
        """

        vcard = (
            "BEGIN:VCARD\nFN:John Doe\nFN:Jane Doe\n"
            "TEL;TYPE=HOME:123456789\nTEL;TYPE=HOME:987654321\nEND:VCARD"
        )
        name, numbers = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "Jane Doe"
        assert numbers == [("123456789", ["home"]), ("987654321", ["home"])]

    def test_parse_vcard_ignores_empty_lines(self):
        """
        Test that _parse_vcard ignores empty lines.

        :return: None
        """

        vcard = "BEGIN:VCARD\n\nFN:John Doe\n\nTEL:123456789\n\nEND:VCARD"
        name, numbers = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "John Doe"
        assert numbers == [("123456789", [])]

    def test_parse_vcard_handles_vcard_with_only_empty_lines(self):
        """
        Test that _parse_vcard handles a vCard with only empty lines.

        :return: None
        """

        vcard = "BEGIN:VCARD\n\n\nEND:VCARD"
        name, numbers = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "Unknown"
        assert numbers == []

    def test_parse_vcard_handles_continuation_as_new_property(self):
        """
        Test that _parse_vcard handles continuation as a new property.

        :return: None
        """

        vcard = "BEGIN:VCARD\nFN:John Doe\n TEL;TYPE=HOME:123456789\nEND:VCARD"
        name, numbers = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "John Doe"
        assert numbers == [("123456789", ["home"])]

    def test_parse_vcard_handles_continuation_with_invalid_property(self):
        """
        Test that _parse_vcard handles continuation with an invalid property.

        :return: None
        """

        vcard = "BEGIN:VCARD\nFN:John Doe\n TELINVALID:123456789\nEND:VCARD"
        name, numbers = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "John Doe"
        assert numbers == []

    def test_parse_vcard_handles_continuation_with_mixed_properties(self):
        """
        Test that _parse_vcard handles continuation with mixed properties.

        :return: None
        """

        vcard = (
            "BEGIN:VCARD\nFN:John\n Doe\n TEL;TYPE=HOME:123\n 456789\n"
            "TEL;TYPE=CELL:987\n 654321\nEND:VCARD"
        )
        name, numbers = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "John Doe"
        assert numbers == [("123456789", ["home"]), ("987654321", ["cell"])]

    def test_parse_vcard_handles_single_type(self):
        """
        Test that _parse_vcard handles a single type.

        :return: None
        """

        vcard = "BEGIN:VCARD\nFN:John Doe\nTEL;TYPE=HOME:123456789\nEND:VCARD"
        name, numbers = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "John Doe"
        assert numbers == [("123456789", ["home"])]

    def test_parse_vcard_handles_multiple_types_with_whitespace_and_case(self):
        """
        Test that _parse_vcard handles multiple types with whitespace and case.

        :return: None
        """

        vcard = "BEGIN:VCARD\nFN:John Doe\nTEL;TYPE= HOME , Work :123456789\nEND:VCARD"
        name, numbers = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "John Doe"
        assert numbers == [("123456789", ["home", "work"])]

    def test_parse_vcard_handles_flag_style_type_parameter(self):
        """
        Test that _parse_vcard handles flag-style TYPE parameter.

        :return: None
        """

        vcard = "BEGIN:VCARD\nFN:John Doe\nTEL;HOME:123456789\nEND:VCARD"
        name, numbers = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "John Doe"
        assert numbers == [("123456789", ["home"])]

    def test_ignores_unrelated_parameters_and_extracts_type(self):
        """
        Test that _parse_vcard ignores unrelated parameters and extracts type.

        :return: None
        """

        vcard = "BEGIN:VCARD\nFN:John Doe\nTEL;PREF=1;TYPE=WORK:987654321\nEND:VCARD"
        name, numbers = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "John Doe"
        assert numbers == [("987654321", ["work"])]

    def test_handles_invalid_type_format_preserving_raw_value(self):
        """
        Test that _parse_vcard handles invalid TYPE format preserving raw value.

        :return: None
        """

        vcard = "BEGIN:VCARD\nFN:John Doe\nTEL;TYPE=HOME=WORK:123456789\nEND:VCARD"
        name, numbers = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "John Doe"
        assert numbers == [("123456789", ["home=work"])]

    def test_parses_prefix_when_n_property_contains_valid_prefix(self):
        """
        Test that _parse_vcard parses prefix when N property contains a valid prefix.

        :return: None
        """

        vcard = "BEGIN:VCARD\nFN:John Doe\nN:Doe;John;;Dr.;\nEND:VCARD"
        name, _ = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "Dr. John Doe"

    def test_ignores_prefix_when_n_property_is_empty(self):
        """
        Test that _parse_vcard ignores prefix when N property is empty.

        :return: None
        """

        vcard = "BEGIN:VCARD\nFN:Jane Smith\nN:Smith;Jane;;;\nEND:VCARD"
        name, _ = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "Jane Smith"

    def test_handles_missing_n_property_gracefully(self):
        """
        Test that _parse_vcard handles missing N property gracefully.

        :return: None
        """

        vcard = "BEGIN:VCARD\nFN:Emily Brown\nEND:VCARD"
        name, _ = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "Emily Brown"

    def test_trims_whitespace_around_prefix_in_n_property(self):
        """
        Test that _parse_vcard trims whitespace around prefix in N property.

        :return: None
        """

        vcard = "BEGIN:VCARD\nFN:John Doe\nN:Doe;John;;  Dr.  ;\nEND:VCARD"
        name, _ = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "Dr. John Doe"

    def test_ignores_n_property_with_insufficient_components(self):
        """
        Test that _parse_vcard ignores N property with insufficient components.

        :return: None
        """

        vcard = "BEGIN:VCARD\nFN:John Doe\nN:Doe;John;\nEND:VCARD"
        name, _ = NextcloudWebDAVClient._parse_vcard(vcard)

        assert name == "John Doe"


@pytest.mark.usefixtures("mock_client_settings")
class TestNextcloudWebDAVClientDownloadAllContacts(NoSocketsTests):
    """
    Test cases for the NextcloudWebDAVClient.download_all_contacts method.
    """

    def test_downloads_all_contacts_successfully(self, monkeypatch):
        """
        Test that download_all_contacts successfully retrieves and parses contacts.

        :param monkeypatch: The pytest monkeypatch fixture for modifying behavior during the test.
        :return: None
        """

        mock_session = Mock()
        mock_response = Mock()
        mock_response.text = """
        <multistatus xmlns="DAV:">
            <response>
                <href>/contact1.vcf</href>
                <propstat>
                    <prop>
                        <address-data xmlns="urn:ietf:params:xml:ns:carddav">BEGIN:VCARD\nFN:John Doe\nEND:VCARD</address-data>
                    </prop>
                </propstat>
            </response>
            <response>
                <href>/contact2.vcf</href>
                <propstat>
                    <prop>
                        <address-data xmlns="urn:ietf:params:xml:ns:carddav">BEGIN:VCARD\nFN:Jane Doe\nEND:VCARD</address-data>
                    </prop>
                </propstat>
            </response>
        </multistatus>
        """
        mock_response.raise_for_status = Mock()
        mock_session.request.return_value = mock_response

        client = NextcloudWebDAVClient()
        client.session = mock_session

        vcards = client.download_all_contacts()

        assert vcards == [
            "BEGIN:VCARD\nFN:John Doe\nEND:VCARD",
            "BEGIN:VCARD\nFN:Jane Doe\nEND:VCARD",
        ]
        mock_session.request.assert_called_once_with(
            method="REPORT",
            url=client.base_url,
            data=ANY,
            headers=ANY,
            verify=client.verify_ssl,
        )

    def test_handles_empty_addressbook_response(self, monkeypatch):
        """
        Test that download_all_contacts handles an empty address book response.

        :param monkeypatch: The pytest monkeypatch fixture for modifying behavior during the test.
        :return: None
        """

        mock_session = Mock()
        mock_response = Mock()
        mock_response.text = """
        <multistatus xmlns="DAV:"></multistatus>
        """
        mock_response.raise_for_status = Mock()
        mock_session.request.return_value = mock_response

        client = NextcloudWebDAVClient()
        client.session = mock_session

        vcards = client.download_all_contacts()

        assert vcards == []
        mock_session.request.assert_called_once_with(
            method="REPORT",
            url=client.base_url,
            data=ANY,
            headers=ANY,
            verify=client.verify_ssl,
        )

    def test_handles_non_multistatus_xml_returns_empty_list(self, monkeypatch):
        """
        Test that download_all_contacts handles non-multistatus XML and returns an empty list.

        :param monkeypatch: The pytest monkeypatch fixture for modifying behavior during the test.
        :return: None
        """

        mock_session = Mock()
        mock_response = Mock()
        mock_response.text = "<invalid>XML</invalid>"
        mock_response.raise_for_status = Mock()
        mock_session.request.return_value = mock_response

        client = NextcloudWebDAVClient()
        client.session = mock_session

        vcards = client.download_all_contacts()

        assert vcards == []

    def test_appends_vcard_text_when_address_data_is_present(self, monkeypatch):
        """
        Test that download_all_contacts appends vCard text when address-data is present.

        :param monkeypatch: The pytest monkeypatch fixture for modifying behavior during the test.
        :return: None
        """

        mock_session = Mock()
        mock_response = Mock()
        mock_response.text = """
        <multistatus xmlns="DAV:">
            <response>
                <propstat>
                    <prop>
                        <address-data xmlns="urn:ietf:params:xml:ns:carddav">BEGIN:VCARD\nFN:John Doe\nEND:VCARD</address-data>
                    </prop>
                </propstat>
            </response>
        </multistatus>
        """
        mock_response.raise_for_status = Mock()
        mock_session.request.return_value = mock_response

        client = NextcloudWebDAVClient()
        client.session = mock_session

        vcards = client.download_all_contacts()

        assert vcards == ["BEGIN:VCARD\nFN:John Doe\nEND:VCARD"]

    def test_skips_vcard_when_address_data_is_missing(self, monkeypatch):
        """
        Test that download_all_contacts skips vCard when address-data is missing.

        :param monkeypatch: The pytest monkeypatch fixture for modifying behavior during the test.
        :return: None
        """

        mock_session = Mock()
        mock_response = Mock()
        mock_response.text = """
        <multistatus xmlns="DAV:">
            <response>
                <propstat>
                    <prop>
                        <address-data xmlns="urn:ietf:params:xml:ns:carddav"></address-data>
                    </prop>
                </propstat>
            </response>
        </multistatus>
        """
        mock_response.raise_for_status = Mock()
        mock_session.request.return_value = mock_response

        client = NextcloudWebDAVClient()
        client.session = mock_session

        vcards = client.download_all_contacts()

        assert vcards == []

    def test_skips_vcard_when_address_data_tag_is_absent(self, monkeypatch):
        """
        Test that download_all_contacts skips vCard when address-data tag is absent.

        :param monkeypatch: The pytest monkeypatch fixture for modifying behavior during the test.
        :return: None
        """

        mock_session = Mock()
        mock_response = Mock()
        mock_response.text = """
        <multistatus xmlns="DAV:">
            <response>
                <propstat>
                    <prop>
                    </prop>
                </propstat>
            </response>
        </multistatus>
        """
        mock_response.raise_for_status = Mock()
        mock_session.request.return_value = mock_response

        client = NextcloudWebDAVClient()
        client.session = mock_session

        vcards = client.download_all_contacts()

        assert vcards == []


@pytest.mark.usefixtures("mock_client_settings")
class TestNextcloudWebDAVClientCreateGequdioContactXML(NoSocketsTests):
    """
    Test cases for the NextcloudWebDAVClient.create_gequdio_contact_xml method.
    """

    def test_generates_valid_xml_with_multiple_contacts(self, monkeypatch):
        """
        Test that create_gequdio_contact_xml generates valid XML with multiple contacts.

        :param monkeypatch: The pytest monkeypatch fixture for modifying behavior during the test.
        :return: None
        """

        client = NextcloudWebDAVClient()

        vcards = [
            "BEGIN:VCARD\nFN:John Doe\nTEL;TYPE=work:+123456789\nEND:VCARD",
            "BEGIN:VCARD\nFN:Jane Smith\nTEL;TYPE=mobile:+987654321\nEND:VCARD",
        ]

        xml_output = client.create_gequdio_contact_xml(vcards)

        assert "<Name>John Doe</Name>" in xml_output
        assert "<Telephone>00123456789</Telephone>" in xml_output
        assert "<Name>Jane Smith</Name>" in xml_output
        assert "<Mobile>00987654321</Mobile>" in xml_output

    def test_handles_empty_vcard_list(self, monkeypatch):
        """
        Test that create_gequdio_contact_xml handles an empty vCard list.

        :param monkeypatch: The pytest monkeypatch fixture for modifying behavior during the test.
        :return: None
        """

        client = NextcloudWebDAVClient()

        xml_output = client.create_gequdio_contact_xml([])
        root = ET.fromstring(xml_output)

        assert root.tag == "GEQUDIODirectory"
        assert len(list(root)) == 0

    def test_normalizes_phone_numbers_correctly(self, monkeypatch):
        """
        Test that create_gequdio_contact_xml normalizes phone numbers correctly.

        :param monkeypatch: The pytest monkeypatch fixture for modifying behavior during the test.
        :return: None
        """

        client = NextcloudWebDAVClient()

        vcards = [
            "BEGIN:VCARD\nFN:John Doe\nTEL;TYPE=work:+1 (234) 567-890\nEND:VCARD",
        ]

        xml_output = client.create_gequdio_contact_xml(vcards)

        assert "<Telephone>001234567890</Telephone>" in xml_output

    def test_assigns_other_tag_for_unknown_phone_types(self, monkeypatch):
        """
        Test that create_gequdio_contact_xml assigns Other tag for unknown phone types.

        :param monkeypatch: The pytest monkeypatch fixture for modifying behavior during the test.
        :return: None
        """

        client = NextcloudWebDAVClient()

        vcards = [
            "BEGIN:VCARD\nFN:John Doe\nTEL;TYPE=fax:+123456789\nEND:VCARD",
        ]

        xml_output = client.create_gequdio_contact_xml(vcards)

        assert "<Other>00123456789</Other>" in xml_output

    def test_writes_output_to_file_when_path_is_provided(self, tmp_path, monkeypatch):
        """
        Test that create_gequdio_contact_xml writes output to file when path is provided.

        :param tmp_path: The pytest tmp_path fixture for temporary file paths.
        :param monkeypatch: The pytest monkeypatch fixture for modifying behavior during the test.
        :return: None
        """

        client = NextcloudWebDAVClient()

        vcards = [
            "BEGIN:VCARD\nFN:John Doe\nTEL;TYPE=work:+123456789\nEND:VCARD",
        ]

        output_path = tmp_path / "output.xml"
        client.create_gequdio_contact_xml(vcards, write_path=str(output_path))

        assert output_path.read_text(encoding="utf-8").startswith('<?xml version="1.0"')

    def test_creates_multiple_tag_elements_for_multiple_numbers_of_same_type(self):
        """
        Test that multiple TEL entries of the same type create multiple tag elements
        and that both normalized numbers appear in the output XML.

        :return: None
        """

        client = NextcloudWebDAVClient()

        vcards = [
            "BEGIN:VCARD\nFN:John Doe\nTEL;TYPE=WORK:+123456789\nTEL;TYPE=WORK:+987654321\nEND:VCARD",
        ]

        xml_output = client.create_gequdio_contact_xml(vcards)
        root = ET.fromstring(xml_output)

        telephones = root.findall(".//DirectoryEntry/Telephone")
        values = [el.text for el in telephones]

        assert values.count("00123456789") == 1
        assert values.count("00987654321") == 1
        assert len(telephones) == 2

    def test_populates_existing_empty_tag_without_creating_duplicate_for_single_number(
        self,
    ):
        """
        Test that when there is a single TEL entry of a given type the client
        populates the existing tag (no duplicates are created).

        :return: None
        """

        client = NextcloudWebDAVClient()

        vcards = [
            "BEGIN:VCARD\nFN:John Doe\nTEL;TYPE=WORK:+1 (234) 567-890\nEND:VCARD",
        ]

        xml_output = client.create_gequdio_contact_xml(vcards)
        root = ET.fromstring(xml_output)

        telephones = root.findall(".//DirectoryEntry/Telephone")

        assert len(telephones) == 1
        assert telephones[0].text == "001234567890"

    def test_preserves_asterisk_in_phone_numbers(self):
        """
        Test that '*' characters in phone numbers are preserved while other
        non-numeric characters are removed and international '+' is normalized.

        :return: None
        """

        client = NextcloudWebDAVClient()

        vcards = [
            "BEGIN:VCARD\nFN:John Doe\nTEL;TYPE=WORK:+44 123*456-78\nEND:VCARD",
        ]

        xml_output = client.create_gequdio_contact_xml(vcards)

        assert "<Telephone>0044123*45678</Telephone>" in xml_output


class TestNextcloudWebDAVClientHelperExtractTelTypes(NoSocketsTests):
    """
    Test cases for the NextcloudWebDAVClient._extract_tel_types method.
    """

    def test_extracts_single_type_correctly(self):
        """
        Test that _extract_tel_types extracts a single type correctly.

        :return: None
        """

        key = "TEL;TYPE=work:123456789"

        types = NextcloudWebDAVClient._extract_tel_types(key)

        assert types == ["work"]

    def test_extracts_multiple_types_correctly(self):
        """
        Test that _extract_tel_types extracts multiple types correctly.

        :return: None
        """

        key = "TEL;TYPE=work,cell:123456789"

        types = NextcloudWebDAVClient._extract_tel_types(key)

        assert types == ["work", "cell"]

    def test_handles_key_without_type_parameter(self):
        """
        Test that _extract_tel_types handles a key without a TYPE parameter.

        :return: None
        """

        key = "TEL:123456789"

        types = NextcloudWebDAVClient._extract_tel_types(key)

        assert types == []

    def test_ignores_empty_type_values(self):
        """
        Test that _extract_tel_types ignores empty type values.

        :return: None
        """

        key = "TEL;TYPE=,:123456789"

        types = NextcloudWebDAVClient._extract_tel_types(key)

        assert types == []

    def test_extracts_types_with_extra_parameters(self):
        """
        Test that _extract_tel_types extracts types with extra parameters.

        :return: None
        """

        key = "TEL;TYPE=work;PREF=1:123456789"

        types = NextcloudWebDAVClient._extract_tel_types(key)

        assert types == ["work"]

    def test_handles_whitespace_in_type_values(self):
        """
        Test that _extract_tel_types handles whitespace in type values.

        :return: None
        """

        key = "TEL;TYPE= work , cell :123456789"

        types = NextcloudWebDAVClient._extract_tel_types(key)

        assert types == ["work", "cell"]

    def test_handles_flag_style_parameters(self):
        """
        Test that _extract_tel_types handles flag-style parameters.

        :return: None
        """

        key = "TEL;HOME:123456789"

        types = NextcloudWebDAVClient._extract_tel_types(key)

        assert types == ["home"]

    def test_preserves_malformed_type_values(self):
        """
        Test that _extract_tel_types preserves malformed type values.

        :return: None
        """

        key = "TEL;TYPE=home=work:123456789"

        types = NextcloudWebDAVClient._extract_tel_types(key)

        assert types == ["home=work"]

    def test_returns_empty_list_for_invalid_key(self):
        """
        Test that _extract_tel_types returns an empty list for an invalid key.

        :return: None
        """

        key = "INVALID_KEY"

        types = NextcloudWebDAVClient._extract_tel_types(key)

        assert types == []

    def test_handles_key_with_no_parameters(self):
        """
        Test that _extract_tel_types handles a key with no parameters.

        :return: None
        """

        key = "TEL:123456789"

        types = NextcloudWebDAVClient._extract_tel_types(key)

        assert types == []

    def test_returns_empty_list_when_key_is_none(self):
        """
        Test that _extract_tel_types returns an empty list when key is None.

        :return: None
        """

        key = None

        types = NextcloudWebDAVClient._extract_tel_types(key)

        assert types == []

    def test_returns_empty_list_when_key_is_empty_string(self):
        """
        Test that _extract_tel_types returns an empty list when key is an empty string.

        :return: None
        """

        key = ""

        types = NextcloudWebDAVClient._extract_tel_types(key)

        assert types == []

    def test_skips_processing_when_parameter_is_empty(self):
        """
        Test that _extract_tel_types skips processing when a parameter is empty.

        :return: None
        """

        key = "TEL;TYPE=work;:123456789"

        types = NextcloudWebDAVClient._extract_tel_types(key)

        assert types == ["work"]

    def test_skips_processing_when_parameter_is_whitespace(self):
        """
        Test that _extract_tel_types skips processing when a parameter is whitespace.

        :return: None
        """

        key = "TEL;TYPE=work; ;:123456789"

        types = NextcloudWebDAVClient._extract_tel_types(key)

        assert types == ["work"]


class TestNextcloudWebDAVClientHelperUnfoldLines(NoSocketsTests):
    """
    Test cases for the NextcloudWebDAVClient._unfold_lines method.
    """

    def test_unfolds_lines_with_continuation(self):
        """
        Test that _unfold_lines unfolds lines with continuation.

        :return: None
        """

        lines = ["TEL;TYPE=work:123456789", " 456"]
        pattern = re.compile(r"^[A-Za-z0-9\-]+(?:;.*)?:")

        unfolded = NextcloudWebDAVClient._unfold_lines(lines, pattern)

        assert unfolded == ["TEL;TYPE=work:123456789456"]

    def test_unfolds_lines_with_multiple_continuations(self):
        """
        Test that _unfold_lines unfolds lines with multiple continuations.

        :return: None
        """

        lines = ["TEL;TYPE=work:123", " 456", " 789"]
        pattern = re.compile(r"^[A-Za-z0-9\-]+(?:;.*)?:")

        unfolded = NextcloudWebDAVClient._unfold_lines(lines, pattern)

        assert unfolded == ["TEL;TYPE=work:123456789"]

    def test_skips_empty_lines(self):
        """
        Test that _unfold_lines skips empty lines.

        :return: None
        """

        lines = ["TEL;TYPE=work:123456789", "", " 456"]
        pattern = re.compile(r"^[A-Za-z0-9\-]+(?:;.*)?:")

        unfolded = NextcloudWebDAVClient._unfold_lines(lines, pattern)

        assert unfolded == ["TEL;TYPE=work:123456789456"]

    def test_handles_lines_without_continuation(self):
        """
        Test that _unfold_lines handles lines without continuation.

        :return: None
        """

        lines = ["TEL;TYPE=work:123456789"]
        pattern = re.compile(r"^[A-Za-z0-9\-]+(?:;.*)?:")

        unfolded = NextcloudWebDAVClient._unfold_lines(lines, pattern)

        assert unfolded == ["TEL;TYPE=work:123456789"]

    def test_unfolds_lines_with_non_tel_properties(self):
        """
        Test that _unfold_lines unfolds lines with non-TEL properties.

        :return: None
        """

        lines = ["FN:John Doe", " TEL;TYPE=work:123456789"]
        pattern = re.compile(r"^[A-Za-z0-9\-]+(?:;.*)?:")

        unfolded = NextcloudWebDAVClient._unfold_lines(lines, pattern)

        assert unfolded == ["FN:John Doe", "TEL;TYPE=work:123456789"]

    def test_preserves_whitespace_in_non_tel_properties(self):
        """
        Test that _unfold_lines preserves whitespace in non-TEL properties.

        :return: None
        """

        lines = ["FN:John", " Doe"]
        pattern = re.compile(r"^[A-Za-z0-9\-]+(?:;.*)?:")

        unfolded = NextcloudWebDAVClient._unfold_lines(lines, pattern)

        assert unfolded == ["FN:John Doe"]

    def test_handles_lines_with_tabs_as_continuation(self):
        """
        Test that _unfold_lines handles lines with tabs as continuation.

        :return: None
        """

        lines = ["TEL;TYPE=work:123", "\t456"]
        pattern = re.compile(r"^[A-Za-z0-9\-]+(?:;.*)?:")

        unfolded = NextcloudWebDAVClient._unfold_lines(lines, pattern)

        assert unfolded == ["TEL;TYPE=work:123456"]


class TestMain(NoSocketsTests):
    """Test cases for the main function."""

    def test_help_lists_cli_options(self, monkeypatch, capsys):
        """
        Test that the help output lists the CLI options.

        :param monkeypatch: The pytest monkeypatch fixture for modifying sys.argv.
        :param capsys: The pytest capsys fixture for capturing stdout and stderr.
        :return: None
        """

        monkeypatch.setattr(
            sys,
            "argv",
            ["nextcloud-contacts-to-gequdio", "--help"],
        )

        with pytest.raises(SystemExit) as exc_info:
            main()

        assert exc_info.value.code == 0
        help_output = capsys.readouterr().out
        assert "--help" in help_output
        assert "-s" in help_output
        assert "--settings-path" in help_output
        assert "SETTINGS_PATH" in help_output
        assert "Path to the settings INI file." in help_output
        assert "-o" in help_output
        assert "--output-path" in help_output
        assert "OUTPUT_PATH" in help_output
        assert "Path for the generated GEQUDIO XML file." in help_output

    @patch("nextcloud_contacts_to_gequdio.nextcloud_to_gequdio.NextcloudWebDAVClient")
    def test_accepts_settings_and_output_cli_paths(
        self, mock_client_class, monkeypatch
    ):
        """
        Test that the CLI paths for settings and output are correctly passed to the client.

        :param mock_client_class: The mocked NextcloudWebDAVClient class.
        :param monkeypatch: The pytest monkeypatch fixture for modifying sys.argv.
        :return: None
        """

        monkeypatch.setattr(
            sys,
            "argv",
            [
                "nextcloud-contacts-to-gequdio",
                "--settings-path",
                "/tmp/custom.ini",
                "--output-path",
                "/tmp/custom.xml",
            ],
        )
        mock_client_class.return_value.download_all_contacts.return_value = []
        mock_client_class.return_value.output_path = Path("/tmp/custom.xml")

        main()

        mock_client_class.assert_called_once_with(
            settings_path="/tmp/custom.ini",
            output_path="/tmp/custom.xml",
        )

    @patch("nextcloud_contacts_to_gequdio.nextcloud_to_gequdio.NextcloudWebDAVClient")
    def test_omits_unprovided_cli_path(self, mock_client_class, monkeypatch):
        """
        Test that a missing CLI path remains None and is omitted from client arguments.

        :param mock_client_class: The mocked NextcloudWebDAVClient class.
        :param monkeypatch: The pytest monkeypatch fixture for modifying sys.argv.
        :return: None
        """

        monkeypatch.setattr(
            sys,
            "argv",
            [
                "nextcloud-contacts-to-gequdio",
                "--settings-path",
                "/tmp/custom.ini",
            ],
        )
        mock_client_class.return_value.download_all_contacts.return_value = []
        mock_client_class.return_value.output_path = Path("/tmp/gequdio.xml")

        main()

        mock_client_class.assert_called_once_with(
            settings_path="/tmp/custom.ini",
        )

    @patch("nextcloud_contacts_to_gequdio.nextcloud_to_gequdio.NextcloudWebDAVClient")
    @patch(
        "nextcloud_contacts_to_gequdio.nextcloud_to_gequdio.sys.path",
        ["/path/to/venv/bin"],
    )
    def test_executes_successfully_with_valid_settings_and_contacts(
        self, mock_client_class
    ):
        """
        Test that main executes successfully with valid settings and contacts.

        :param mock_client_class: The mocked NextcloudWebDAVClient class.
        :return: None
        """

        mock_client = MagicMock()
        mock_client.download_all_contacts.return_value = ["vCard1", "vCard2"]
        mock_client.output_path = Path("/path/to/gequdio.xml")
        mock_client_class.return_value = mock_client

        main()

        mock_client_class.assert_called_once_with()
        mock_client.download_all_contacts.assert_called_once()
        mock_client.create_gequdio_contact_xml.assert_called_once_with(
            ["vCard1", "vCard2"], write_path="/path/to/gequdio.xml"
        )

    @patch("nextcloud_contacts_to_gequdio.nextcloud_to_gequdio.NextcloudWebDAVClient")
    @patch(
        "nextcloud_contacts_to_gequdio.nextcloud_to_gequdio.sys.path",
        ["/path/to/venv/bin"],
    )
    def test_initializes_client_with_settings_path(self, mock_client_class):
        """
        Test that main initializes the NextcloudWebDAVClient with the correct settings path.

        :param mock_client_class: The mocked NextcloudWebDAVClient class.
        :return: None
        """

        mock_client_class.return_value.download_all_contacts.return_value = []

        main()

        mock_client_class.assert_called_once_with()

    @pytest.mark.parametrize(
        ("error", "message"),
        [
            (FileNotFoundError("Settings file not found"), "Settings file not found"),
            (KeyError("Missing 'nextcloud' section"), "Missing 'nextcloud' section"),
        ],
    )
    @patch("nextcloud_contacts_to_gequdio.nextcloud_to_gequdio.NextcloudWebDAVClient")
    @patch(
        "nextcloud_contacts_to_gequdio.nextcloud_to_gequdio.sys.path",
        ["/path/to/venv/bin"],
    )
    def test_propagates_invalid_settings_errors(
        self, mock_client_class, error, message
    ):
        """
        Test that client initialization errors are propagated.

        :param mock_client_class: The mocked NextcloudWebDAVClient class.
        :param error: The error to be raised by the client.
        :param message: The expected error message.
        :return: None
        """

        mock_client_class.side_effect = error

        with pytest.raises(type(error), match=message):
            main()

        mock_client_class.assert_called_once_with()

    @patch("nextcloud_contacts_to_gequdio.nextcloud_to_gequdio.NextcloudWebDAVClient")
    @patch(
        "nextcloud_contacts_to_gequdio.nextcloud_to_gequdio.sys.path",
        ["/path/to/venv/bin"],
    )
    def test_handles_no_contacts_fetched_gracefully(self, mock_client_class):
        """
        Test that an empty contact list is still written.

        :param mock_client_class: The mocked NextcloudWebDAVClient class.
        :return: None
        """

        mock_client = MagicMock()
        mock_client.download_all_contacts.return_value = []
        mock_client.output_path = Path("/path/to/gequdio.xml")
        mock_client_class.return_value = mock_client

        main()

        mock_client_class.assert_called_once_with()
        mock_client.create_gequdio_contact_xml.assert_called_once_with(
            [], write_path="/path/to/gequdio.xml"
        )

    @patch("nextcloud_contacts_to_gequdio.nextcloud_to_gequdio.NextcloudWebDAVClient")
    def test_resolves_output_path(self, mock_client_class):
        """
        Test that the output path comes from the initialized client.

        :param mock_client_class: The mocked NextcloudWebDAVClient class.
        :return: None
        """

        mock_client_class.return_value.download_all_contacts.return_value = []
        mock_client_class.return_value.output_path = Path("/custom/gequdio.xml")
        main()

        mock_client_class.return_value.create_gequdio_contact_xml.assert_called_once_with(
            [], write_path="/custom/gequdio.xml"
        )


class TestNextcloudWebDAVClientEnsureHttpsScheme(NoSocketsTests):
    """
    Test cases for NextcloudWebDAVClient.ensure_https_scheme.
    """

    @pytest.mark.parametrize("url", [None, ""])
    def test_returns_empty_when_url_is_falsey(self, url):
        """
        Test that ensure_https_scheme returns an empty string when the URL is None or empty.

        :param url: The URL to be checked.
        :return: None
        """

        assert NextcloudWebDAVClient.ensure_https_scheme(url) == ""

    @pytest.mark.parametrize(
        ("url", "expected"),
        [
            ("example.com", "https://example.com"),
            ("example.com/cloud", "https://example.com/cloud"),
            ("  example.com  ", "https://example.com"),
        ],
    )
    def test_assumes_https_for_urls_without_a_scheme(self, url, expected):
        """
        Test that ensure_https_scheme assumes https for URLs without a scheme.

        :param url: The URL to be checked.
        :param expected: The expected result after ensuring the HTTPS scheme.
        :return: None
        """

        assert NextcloudWebDAVClient.ensure_https_scheme(url) == expected

    @pytest.mark.parametrize(
        "url",
        [
            "http://example.com",
            "https://example.com",
            "HTTPS://example.com",
            "ftp://example.com",
        ],
    )
    def test_preserves_urls_with_existing_schemes(self, url):
        """
        Test that ensure_https_scheme preserves URLs with existing schemes.

        :param url: The URL to be checked.
        :return: None
        """

        assert NextcloudWebDAVClient.ensure_https_scheme(url) == url

    def test_trims_whitespace_from_an_existing_scheme(self):
        """
        Test that ensure_https_scheme trims whitespace from an existing scheme.

        :return: None
        """

        assert (
            NextcloudWebDAVClient.ensure_https_scheme("  https://example.com  ")
            == "https://example.com"
        )

    @pytest.mark.parametrize(
        ("url", "expected"),
        [
            ("//example.com", "https:////example.com"),
            ("://example.com", "https://://example.com"),
            ("1http://example.com", "https://1http://example.com"),
        ],
    )
    def test_prefixes_malformed_or_scheme_less_urls_with_https(self, url, expected):
        """
        Test that ensure_https_scheme prefixes malformed or scheme-less URLs with https.

        :param url: The URL to be checked.
        :param expected: The expected result after ensuring the HTTPS scheme.
        :return: None
        """

        assert NextcloudWebDAVClient.ensure_https_scheme(url) == expected
