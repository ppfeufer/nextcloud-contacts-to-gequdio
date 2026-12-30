---
name: code-quality
description: How to maintain and improve code quality in the NextcloudToGequdio project, including best practices, code reviews, and automated tools.
---

## Type Hints Everywhere, Imported Lazily

Hint every function and method - parameters and return type, including `-> None`. Hints
are what give the IDE autocomplete through your own code, and what lets a type checker
catch a wrong field name before a user does.

Names needed only for annotations are imported under TYPE_CHECKING, so they cost
nothing at runtime, and listed in `__lazy_modules__`:

```python
__lazy_modules__ = ["my_module", "another_module.models"]

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Iterator
    from my_module import MyClass
    from another_module.models import MyModel


def chunks[T](items: list[T], size: int) -> "Iterator[list[T]]":
    for i in range(0, len(items), size):
        yield items[i : i + size]


def my_function(param: "MyClass") -> "MyModel | None":
    pass
```

Quote annotations that use TYPE_CHECKING-only names. Python 3.14 defers annotation
evaluation ([PEP 649](https://peps.python.org/pep-0649/)), but on Python 3.12 and
Python 3.13 an unquoted name that isn't imported at runtime raises NameError when the
def executes. Quoting works on every Python version. Prefer quoting over `from __future__ import annotations`.

Modern syntax following the projects minimal Python version should be used for type
hints and annotations, ensuring compatibility with the runtime environment and avoiding
unnecessary imports.

```python
from typing import Self, TypedDict, override

from my_app.db import models

type CharacterId = int  # PEP 695 alias
type Payload = dict[str, str | int | None]


class Member(TypedDict):  # typed dicts for non-defined JSON
    """
    Represents a member with character ID, ship type ID, and solar system ID.
    """

    character_id: CharacterId
    ship_type_id: int
    solar_system_id: int


class Tracker[T]:  # PEP 695 generic class
    """
    A generic tracker class that holds a list of items of type T and allows adding new items.
    """

    def __init__(self) -> None:
        """
        Initializes the tracker with an empty list of items.
        """

        self.items: list[T] = []

    def add(self, item: T) -> Self:
        """
        Adds an item to the tracker's list of items and returns the tracker itself.
        """

        self.items.append(item)

        return self


class Thing(models.Model):
    """
    Represents a Thing model with a name field.
    """

    name = models.CharField(max_length=100)

    @override  # checker errors if save() isn't an override
    def save(self, *args, **kwargs) -> None:
        """
        Saves the Thing instance to the database.
        """

        super().save(*args, **kwargs)
```

- `X | None` over `Optional[X]`
- built-in `list[int]` / `dict[str, int]` over `typing.List` / `typing.Dict`
- `collections.abc` for `Iterable`, `Iterator`, `Callable`, `Sequence`

## IDE Support

What makes autocomplete work end to end:

- Properly quoted type hints for TYPE_CHECKING-only names.
- Developement extras in `pyproject.toml`
- Docstrings on public functions and tasks - they're what the IDE shows on hover.

## Readability

- Use clear and descriptive names for variables, functions, and classes (e.g., avoid
  single-letter names except for counters or iterators).
- Constants should be defined in uppercase with underscores (e.g., `MAX_LENGTH = 100`).
- Keep functions and methods short and focused on a single responsibility.
- Prefer explicit over implicit code constructs.
- Maintain consistent code formatting and style throughout the project.
- Use type hints and docstrings to improve code comprehension and maintainability.
- Early returns and guard clauses over nested `if` blocks.
- `match` when branching on the shape or type of a value; `if`/`elif` for plain comparisons.
- f-strings for building strings, but `%s` arguments in logger calls
  (`logger.info("Updated %s", pk)`) so formatting only happens when the record is emitted.
- `noqa` comments always name the code: `# noqa: F401`.

## Named Format Placeholders

Every placeholder in a formatted string must have an explicit, descriptive name.
Never use empty placeholders or positional placeholders, including `{}`, `{0}`, and
`{1}`. Named placeholders remain understandable for translators and reduce mistakes
when strings are reordered.

```python
# Preferred
message = "Created {count} contacts in {directory}".format(
    count=contact_count,
    directory=output_directory,
)

# Avoid
message = "Created {} contacts in {}".format(contact_count, output_directory)
message = "Created {0} contacts in {1}".format(contact_count, output_directory)
```

For f-strings and gettext strings, use named variables in the formatted expression:

```python
message = f"Created {contact_count} contacts in {output_directory}"
message = _("Created {count} contacts").format(count=contact_count)
```

## Positional Keywords

Prefer positional keywords throughout Python code. Where a function or method
has named parameters, pass values by keyword whenever possible, including in
production code, test code, function calls, and method calls.

```python
AppRecord.objects.create(
    title=record_title,
    content=record_content,
    created_by=request.user,
)

record.groups.set(form.cleaned_data["groups"])
logger.debug("Record created: %s", record_title)
```

Do not use positional arguments for named parameters when keywords are available
and clear:

```python
# Preferred
response = self.client.get(path="/app/dashboard/")

# Avoid
response = self.client.get("/app/dashboard/")
```

### Exceptions

Use positional arguments only where keywords are unavailable or would reduce
clarity, such as:

- APIs that use `*args` or explicitly positional-only parameters.
- Operators and established Python idioms.
- Calls in which keyword names provide no meaningful information.
- Third-party APIs with no stable or documented keyword parameter names.
- Decorators or framework APIs that require positional arguments.

When an exception is necessary, preserve the surrounding module's established
style and do not mix keyword and positional forms unnecessarily.

## Imports

Always use imports with their full Python path. Do not use relative imports,
including single-dot, double-dot, or package-relative forms.

```python
# Preferred
from my_app.helper.string import string_cleanup

# Avoid
from ..helper.string import string_cleanup
from .helper.string import string_cleanup
```

Always remove unused imports from Python files. Before finishing a code change,
review the changed modules and remove imports that are not referenced by the
code or required by lazy/type-checking blocks.

Do not leave unused imports as placeholders for future work or compatibility.
Keep only imports that are active, documented as type-only dependencies, or
needed by framework/plugin discovery.

## Code Formatting

### Python Formatting With Black

Format Python code with [Black](https://black.readthedocs.io/) and keep the
formatted output unchanged. Use the repository's Black configuration when one
is present; otherwise, use Black's default 88-character line length.

Run Black before linting or committing:

```shell
black .
```

For a changed-file-only check:

```shell
black --check my_app/tests/test__my_views.py
```

Do not manually reformat code that Black would change, and do not add
formatting exceptions to avoid Black's standard layout. Apply Black formatting
after edits, then run the repository's lint and test commands.
