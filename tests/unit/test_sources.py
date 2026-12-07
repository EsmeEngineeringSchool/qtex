"""Les sources Python se compilent sans avertissement (ex. séquences d'échappement invalides)."""
import warnings

import pytest

from conftest import REPO

SOURCES = sorted((REPO / "src").rglob("*.py"))


@pytest.mark.parametrize("path", SOURCES, ids=lambda p: str(p.relative_to(REPO / "src")))
def test_compile_sans_syntaxwarning(path):
    with warnings.catch_warnings():
        warnings.simplefilter("error", SyntaxWarning)
        compile(path.read_text(), str(path), "exec")
