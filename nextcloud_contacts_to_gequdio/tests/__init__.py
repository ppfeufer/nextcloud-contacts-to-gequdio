"""
Init file for the tests package of the nextcloud-contacts-to-gequdio project.
"""

# Standard Library
import socket

# Third Party
import pytest


class SocketAccessError(RuntimeError):
    """
    Exception raised when a network call is attempted during tests that disable sockets.
    """


class NoSocketsTests:
    """
    Base test case that disables socket creation during pytest tests.

    Test classes can inherit this class to prevent accidental network calls.
    """

    @pytest.fixture(autouse=True)
    def disable_sockets(self, monkeypatch: pytest.MonkeyPatch) -> None:
        """
        Replace socket creation helpers with functions that fail immediately.

        :param monkeypatch: pytest monkeypatch fixture.
        """

        def deny_socket(*args: object, **kwargs: object) -> None:
            raise SocketAccessError("Network calls are disabled in tests")

        monkeypatch.setattr(socket, "socket", deny_socket)
        monkeypatch.setattr(socket, "create_connection", deny_socket)
        monkeypatch.setattr(socket, "socketpair", deny_socket)
        monkeypatch.setattr(socket, "getaddrinfo", deny_socket)
        monkeypatch.setattr(socket, "gethostbyname", deny_socket)
        monkeypatch.setattr(socket, "gethostbyname_ex", deny_socket)
        monkeypatch.setattr(socket, "gethostbyaddr", deny_socket)
