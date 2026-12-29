---
name: testing
description: How to write tests for the NextcloudToGequdio project using pytest, including setup, test structure, and best practices.
---

## `NoSocketsTests` - Blocking Network Calls

`NoSocketsTests` is a base test class that disables socket creation during pytest
tests. Test classes should inherit from this class to prevent accidental network calls,
ensuring that tests do not make real network requests.

```python
class NoSocketsTests:
    """
    Base test case that disables socket creation during pytest tests.

    Test classes can inherit this class to prevent accidental network calls.
    """

    @pytest.fixture(autouse=True)
    def disable_sockets(self, monkeypatch):
        """
        Replace socket creation helpers with functions that fail immediately.

        :param monkeypatch: pytest monkeypatch fixture.
        """

        def deny_socket(*args, **kwargs):
            raise SocketAccessError("Network calls are disabled in tests")

        monkeypatch.setattr(socket, "socket", deny_socket)
        monkeypatch.setattr(socket, "create_connection", deny_socket)
        monkeypatch.setattr(socket, "socketpair", deny_socket)
```

Any code path that opens a real socket - requests, urllib - raises
`SocketAccessError` immediately instead of actually hitting the network. That turns
"test hangs for 30s then fails on a timeout, maybe, depending on CI network access"
into an instant, obvious failure at the exact call site. Use it for any test case.

```python
from nextcloud_contacts_to_gequdio.tests import NoSocketsTests


class TestMyCode(NoSocketsTests):
    """
    Test cases for my code that should not make network calls.

    Inherit from NoSocketsTests to automatically block socket creation.
    """

    def test_example(self):
        """
        Example test that will fail if any network calls are attempted.

        :return:
        """

        assert True
```

It guards the socket layer, not the request layer - it doesn't supply mock responses
itself. requests_mock/unittest.mock intercept before a request reaches a real socket,
so a properly mocked call still works fine under NoSocketsTests; only an unmocked
one trips the guard. That's the point: it's a tripwire for "you forgot to mock this,"
not a mocking library. Real test usage combines the two:

```python
from http import HTTPStatus
import requests
import pytest
from unittest.mock import patch

from nextcloud_contacts_to_gequdio.tests import NoSocketsTests


class TestMyNetworkCode(NoSocketsTests):
    def test_mocked_request(self):
        with patch("requests.get") as mock_get:
            mock_get.return_value.status_code = HTTPStatus.OK
            response = requests.get("https://example.com")

            assert response.status_code == HTTPStatus.OK
```

## HTTP Status Codes

Use `http.HTTPStatus` instead of numeric HTTP status codes in tests. Named members
make status code checks more readable and document what the expected response means.

```python
from http import HTTPStatus

assert response.status_code == HTTPStatus.OK
assert response.status_code == HTTPStatus.NOT_FOUND
```

For parametrized tests, compare status codes against `HTTPStatus` members:

```python
import pytest
from http import HTTPStatus


@pytest.mark.parametrize(
    ("status_code", "is_success"),
    [
        (HTTPStatus.OK, True),
        (HTTPStatus.CREATED, True),
        (HTTPStatus.BAD_REQUEST, False),
    ],
)
def test_status_handling(status_code, is_success):
    assert is_success == (status_code < HTTPStatus.BAD_REQUEST)
```

Mocked responses should use `HTTPStatus` too:

```python
mock_get.return_value.status_code = HTTPStatus.OK

response = requests.get("https://example.com")

assert response.status_code == HTTPStatus.OK
```

## Test File Names

Each Python code file must have a corresponding test file named `test__` plus
all Python file name and relative path components, flattened with double
underscores:

- `mycode.py` → `test__mycode.py`
- `my/code.py` → `test__my__code.py`
- `my/new_codet.py` → `test__my__new_codet.py`

Do not use single underscores between path components. For example, use
`test__modules__discord.py`, not `test_modules_discord.py`; the double underscores
prevent clashes between `foo_bar.py` and `foo/bar.py`.

Do not place tests for a code file in an unrelated test module. This convention
keeps the test path predictable from the source path while avoiding conflicts between
similarly named files and directories.

## Test Class Names

Keep tests for a function together in a class named after that function. Convert
snake_case function names to PascalCase and prefix the class name with `Test`:

- Tests for `foobar` belong in `TestFoobar`.
- Tests for `bar_foo` belong in `TestBarFoo`.
- Tests for `_helper` belong in `TestHelper`.

When the tested function is a method inside a class, include both the containing
class name and the method name: `Test<ClassName><MethodName>`. Convert both names
from snake_case to PascalCase.

```python
class Foo:
    def bar_foo(self): ...
```

Tests for `Foo.bar_foo` belong in `TestFooBarFoo`.

This convention applies consistently to directly tested functions and methods and
makes the relationship between production functions, classes, and their test
coverage explicit.

## Test Function Names

Name every test function with the `test_` prefix.

```python
def test_handles_false_announcement_channel(self) -> None: ...
```

Do not use names such as `handles_false_announcement_channel()` or another
custom prefix, because those methods may not be discovered.
No changes to `pyproject.toml` are needed to register or configure the
`test_` prefix. Keep the standard test discovery behavior and rely on
test modules and methods following the existing `test__*.py` and `test_` naming
conventions.

## Test Names

Use names from the Star Trek universe in tests. This includes usernames and any
other human-readable fixture names.
Prefer established characters and organizations, for example:

```python
username = "Jean Luc Picard"
```

Do not introduce unrelated superhero, fantasy, or general-purpose fictional
names for test fixtures. Keeping one consistent universe makes fixtures easy to
recognize across apps and test modules.

## Helper Functions and Fixtures

Keep reusable helper functions and pytest fixtures out of test modules. Place them
under `nextcloud_contacts_to_gequdio/tests/fixtures/`, in files named for the module
or feature they support.

Examples:

- `tests/fixtures/desktop_app.py` for desktop application fixtures
- `tests/fixtures/i18n.py` for internationalization catalog and locale helpers
- `tests/fixtures/nextcloud_to_gequdio.py` for Nextcloud WebDAV client fixtures

Test modules should import shared helpers and fixtures with full Python paths:

```python
from nextcloud_contacts_to_gequdio.tests import NoSocketsTests
from nextcloud_contacts_to_gequdio.tests.fixtures.i18n import (
    clears_locale_environment,
    create_catalog,
)


class TestI18nSystemLanguages(NoSocketsTests):
    def test_clears_locale_environment(self, monkeypatch):
        clears_locale_environment(monkeypatch)
```

Do not define module-level helper functions or `@pytest.fixture` functions in files
named `test__*.py`. Test modules should contain test classes and test methods only,
with imported shared setup kept in the appropriately named `fixtures` file.

## Flake8 and Pytest Fixtures

Pytest discovers fixtures by name. Re-exporting or importing a fixture directly into
many test modules can cause Flake8 false positives:

- `F401` reports fixture imports as unused even though pytest uses them through fixture
  parameters or `pytest.mark.usefixtures`.
- `F811` reports repeated fixture parameter names as redefinitions of the imported
  fixture.

Use `tests/conftest.py` to register shared fixtures from appropriately named files
under `tests/fixtures/`:

```python
# tests/conftest.py
from nextcloud_contacts_to_gequdio.tests.fixtures.desktop_app import (  # noqa: F401
    qapplication,
)
from nextcloud_contacts_to_gequdio.tests.fixtures.nextcloud_to_gequdio import (  # noqa: F401
    mock_client_settings,
)
```

Test modules can then use fixture names through their normal pytest signatures or
markers without importing or suppressing them:

```python
def test_window_with_qapplication(self, qapplication):
    assert qapplication is not None


@pytest.mark.usefixtures("mock_client_settings")
class TestNextcloudClient:
    pass
```

Do not work around these pytest-specific warnings by adding `# noqa: F401` or
`# noqa: F811` to every test module. Central fixture registration in `conftest.py`
keeps discovery explicit and avoids scattering lint suppressions throughout tests.

## Where Tests Live and How to Run Them

In the NextcloudToGequdio project, tests are typically located in the `tests`
directory. Each module or feature may have its own subdirectory containing test files.

To run the tests, use `make` from the project root:

```bash
make coverage
```

This will run all tests and generate a coverage report.

You can also run a specific test file:

```bash
coverage run -m pytest tests/test_my_module.py
```

Or a specific test function within a file:

```bash
coverage run -m pytest tests/test_my_module.py::test_my_function
```
