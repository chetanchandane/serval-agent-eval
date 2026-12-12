"""M0 smoke test: the package imports and the toolchain is wired."""

import pytest


@pytest.mark.unit
def test_package_imports() -> None:
    import serval_eval

    assert serval_eval.__version__ == "0.1.0"

