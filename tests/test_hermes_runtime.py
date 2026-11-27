"""Tests for the Hermes runtime resolver in `scripts/hermes_runtime.py`.

Unmarked tests use a fake launcher and run in CI. Tests marked hermes use the installed Hermes.
"""

from __future__ import annotations

import pytest
from hermes_runtime import installed


@pytest.mark.hermes
def test_installed_hermes_gives_the_python_the_checkout_and_the_packages() -> None:
    runtime = installed()

    assert runtime is not None
    assert runtime.python.is_absolute()
    assert runtime.python.is_file()
    assert (runtime.checkout / "hermes_constants.py").is_file()
    assert list(runtime.site_packages.glob("fastapi-*.dist-info"))
