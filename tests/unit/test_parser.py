"""Tests du tokenizer qtex et de la lecture des fichiers (lib_qtex.readqtex)."""
from pathlib import Path

import pytest

from conftest import REPO
from qtex.common.qtex_parser import tokenize, ParseError
from qtex.common.lib_qtex import readqtex

EXEMPLES = sorted((REPO / "exemples" / "qtex").glob("*.qtex"))
INVALIDES = sorted(p for p in (REPO / "tests" / "invalid").iterdir() if p.suffix in (".qtex", ".tex"))
# fichiers dont le nom n'est pas le code d'erreur attendu
CODE_ATTENDU = {"errors": "mismatched_end", "python_coderunner": "stray_line"}


def test_tokenize_entrees_courtes_et_longues():
    texte = "#TYPE multichoice\n#Q_LONG\nligne 1\nligne 2\n#END Q_LONG\n#ANSW_TEXT a\n"
    entries, errors = tokenize(texte)
    assert errors == []
    assert [e.key for e in entries] == ["TYPE", "Q_LONG", "ANSW_TEXT"]
    q = entries[1]
    assert q.long and q.value == "ligne 1\nligne 2"
    assert (q.line_start, q.line_end) == (2, 5)
    assert not entries[0].long and entries[0].value == "multichoice"


@pytest.mark.parametrize("path", EXEMPLES, ids=lambda p: p.name)
def test_exemples_valides(path):
    with open(path) as f:
        info = readqtex(str(path.parent), f)
    assert info["TYPE"]


@pytest.mark.parametrize("path", INVALIDES, ids=lambda p: p.name)
def test_fichiers_invalides(path):
    with open(path) as f, pytest.raises(ParseError) as exc:
        readqtex(str(path.parent), f)
    assert exc.value.code == CODE_ATTENDU.get(path.stem, path.stem)
