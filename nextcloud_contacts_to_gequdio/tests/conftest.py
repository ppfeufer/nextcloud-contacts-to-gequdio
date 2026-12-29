"""
Shared pytest fixture registration for the test package.
"""

# Nextcloud Contacts to GEQUDIO
from nextcloud_contacts_to_gequdio.tests.fixtures.desktop_app import (  # noqa: F401
    qapplication,
)
from nextcloud_contacts_to_gequdio.tests.fixtures.nextcloud_to_gequdio import (  # noqa: F401
    mock_client_settings,
)
