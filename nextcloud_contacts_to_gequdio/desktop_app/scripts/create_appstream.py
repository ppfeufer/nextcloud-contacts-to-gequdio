"""
Generate AppStream metadata for the desktop application.
"""

# Standard Library
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

project_root = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(project_root))

# Nextcloud Contacts to GEQUDIO
from nextcloud_contacts_to_gequdio import __github_repo__, __version__  # noqa: E402
from nextcloud_contacts_to_gequdio.desktop_app.changelog import (  # noqa: E402
    ChangelogParser,
)

APPSTREAM_ID = "com.github.ppfeufer.nextcloudcontactstogequdio"
NAME = "Nextcloud Contacts to GEQUDIO"
SUMMARY = "Convert Nextcloud Contacts to GEQUDIO XML"
DESCRIPTION = (
    "Convert your Nextcloud Contacts to an XML file that your GEQUDIO "
    "phone can read."
)
DEVELOPER_NAME = "Peter Pfeufer"
DEVELOPER_EMAIL = "develop@ppfeufer.de"
LICENSE = "GPL-3.0-or-later"


def main() -> None:  # pylint: disable=too-many-locals
    """
    Generate AppStream metadata for the desktop application.

    :return:
    """

    output = project_root / "build" / "linux" / "AppDir" / "usr" / "share" / "metainfo"
    output.mkdir(parents=True, exist_ok=True)
    output_file = output / f"{APPSTREAM_ID.lower()}.metainfo.xml"

    ET.register_namespace("", "https://specifications.freedesktop.org/metainfo/1.0")

    component = ET.Element(
        "component",
        {"type": "desktop-application"},
    )

    ET.SubElement(component, "id").text = APPSTREAM_ID
    ET.SubElement(component, "name").text = NAME
    ET.SubElement(component, "summary").text = SUMMARY

    metadata_license = ET.SubElement(component, "metadata_license")
    metadata_license.text = "CC0-1.0"
    project_license = ET.SubElement(component, "project_license")
    project_license.text = LICENSE

    developer = ET.SubElement(component, "developer")
    developer.set("id", "com.github.ppfeufer")
    ET.SubElement(developer, "name").text = DEVELOPER_NAME
    ET.SubElement(component, "update_contact").text = DEVELOPER_EMAIL

    description = ET.SubElement(component, "description")
    ET.SubElement(description, "p").text = DESCRIPTION

    ET.SubElement(component, "url", {"type": "homepage"}).text = __github_repo__
    ET.SubElement(component, "url", {"type": "bugtracker"}).text = (
        __github_repo__.rstrip("/") + "/issues"
    )
    ET.SubElement(component, "url", {"type": "vcs-browser"}).text = __github_repo__
    ET.SubElement(component, "url", {"type": "donation"}).text = (
        "https://ko-fi.com/ppfeufer"
    )
    ET.SubElement(
        component,
        "launchable",
        {"type": "desktop-id"},
    ).text = "nextcloud-contacts-to-gequdio.desktop"
    ET.SubElement(component, "icon", {"type": "stock"}).text = (
        "nextcloud-contacts-to-gequdio"
    )

    categories = ET.SubElement(component, "categories")
    ET.SubElement(categories, "category").text = "Utility"

    provides = ET.SubElement(component, "provides")
    ET.SubElement(provides, "binary").text = "NextcloudContactsToGequdio"

    content_rating = ET.SubElement(component, "content_rating", {"type": "oars-1.1"})
    none_attributes = (
        "social-chat",
        "social-info",
        "social-location",
        "social-contacts",
        "money-purchasing",
        "money-gambling",
        "money-advertising",
    )

    for attribute in none_attributes:
        ET.SubElement(content_rating, "content_attribute", {"id": attribute}).text = (
            "none"
        )

    releases = ET.SubElement(component, "releases")
    release_attrs = {"version": __version__}
    date, notes = ChangelogParser().latest_release(
        project_root / "CHANGELOG.md", __version__
    )

    if date:
        release_attrs["date"] = date

    release = ET.SubElement(releases, "release", release_attrs)

    if notes:
        release_description = ET.SubElement(release, "description")

        for section_name, section_notes in notes:
            ET.SubElement(release_description, "p").text = section_name
            section_list = ET.SubElement(release_description, "ul")

            for note in section_notes:
                ET.SubElement(section_list, "li").text = note

    ET.indent(component, space="  ")

    xml_body = ET.tostring(
        component,
        encoding="utf-8",
        xml_declaration=True,
    )

    output_file.write_bytes(xml_body + b"\n")

    print(f"AppStream metadata created: {output_file}")


if __name__ == "__main__":
    main()
