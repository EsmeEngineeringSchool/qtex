"""Tests du tokenizer qtex et des codes d'erreur (lib_qtex.readqtex).

La conversion des fichiers valides est vérifiée par tests/run_tests.py.
"""
import pytest

from conftest import REPO
from qtex.common.qtex_parser import tokenize, ParseError
from qtex.common.lib_qtex import readqtex

INVALIDES = sorted(p for p in (REPO / "tests" / "invalid").iterdir() if p.suffix == ".qtex")
# code d'erreur attendu pour chaque fichier de tests/invalid (un nouveau fichier doit y être ajouté)
CODE_ATTENDU = {
    "coderunner_bad_display.qtex": "bad_display",
    "coderunner_missing_answer.qtex": "missing_key",
    "double_end.qtex": "orphan_end",
    "errors.qtex": "mismatched_end",
    "indented_key.qtex": "stray_line",
    "lowercase_key.qtex": "stray_line",
    "mismatched_count.qtex": "mismatched_count",
    "mismatched_count_matching.qtex": "mismatched_count",
    "mismatched_end.qtex": "mismatched_end",
    "missing_key.qtex": "missing_key",
    "missing_keys.qtex": "missing_keys",
    "missing_type.qtex": "missing_type",
    "multichoice_no_answer.qtex": "missing_keys",
    "orphan_end.qtex": "orphan_end",
    "python_coderunner.qtex": "stray_line",
    "stray_line.qtex": "stray_line",
    "unclosed_block.qtex": "unclosed_block",
    "unknown_type.qtex": "unknown_type",
    "unknown_language.qtex": "unknown_language",   # ajouté par #24
}
# bugs connus : le fichier est refusé, mais pas avec une ParseError
BUGS_CONNUS = {
    "coderunner_bad_display.qtex": "check_values_after lève une AssertionError au lieu d'une ParseError",
}


def test_tokenize_entrees_courtes_et_longues():
    texte = "#TYPE multichoice\n#Q_LONG\nligne 1\nligne 2\n#END Q_LONG\n#ANSW_TEXT a\n"
    entries, errors = tokenize(texte)
    assert errors == []
    assert [e.key for e in entries] == ["TYPE", "Q_LONG", "ANSW_TEXT"]
    q = entries[1]
    assert q.long and q.value == "ligne 1\nligne 2"
    assert (q.line_start, q.line_end) == (2, 5)
    assert not entries[0].long and entries[0].value == "multichoice"


@pytest.mark.parametrize("path", INVALIDES, ids=lambda p: p.name)
def test_fichiers_invalides(path, request):
    assert path.name in CODE_ATTENDU, f"ajouter {path.name} à CODE_ATTENDU"
    if path.name in BUGS_CONNUS:
        request.applymarker(pytest.mark.xfail(reason=BUGS_CONNUS[path.name], strict=True))
    with open(path) as f, pytest.raises(ParseError) as exc:
        readqtex(str(path.parent), f)
    assert exc.value.code == CODE_ATTENDU[path.name]
