"""
Shared type definitions for Nextcloud Contacts to GEQUDIO.
"""

# Standard Library
from typing import TypedDict


class NextcloudSettings(TypedDict):
    """
    Connection settings loaded from the Nextcloud configuration file.
    """

    url: str | None
    username: str | None
    password: str | None
    addressbook: str
    verify_ssl: bool
