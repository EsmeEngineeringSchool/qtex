"""Options de qtex2frame : --wooclap, --reveler, --couleurs."""
import os
import subprocess
import sys

from conftest import REPO

ENV = dict(os.environ, PYTHONPATH=str(REPO / "src"))


def frame(*args):
    r = subprocess.run([sys.executable, str(REPO / "bin" / "qtex2frame"), *args],
                       env=ENV, capture_output=True, text=True, check=True)
    return r.stdout


def test_defaut_inchange():
    out = frame("-i", str(REPO / "exemples/qtex/multichoice.qtex"), "-c", "-s", "0", "1", "2", "3")
    assert "\\begin{blockQues}" in out
    assert "\\item \\color{OliveGreen}{SciPy}{~\\cmark}" in out
    assert "<2->" not in out


def test_wooclap_reveler_couleurs():
    out = frame("-i", str(REPO / "exemples/qtex/multichoice.qtex"), "-s", "0", "1", "2", "3",
                "-w", "Cours03 -- code ABCDEF", "-r", "--couleurs", "vertesme", "rougeesme")
    assert "\\begin{blockWooclap}[Cours03 -- code ABCDEF]" in out
    assert "\\item \\color<2->{vertesme}{SciPy}\\only<2->{~\\cmark}" in out
    assert "\\item \\color<2->{rougeesme}{Theano}\\only<2->{~\\xmark}" in out


def test_matching_reveler():
    out = frame("-i", str(REPO / "exemples/qtex/matching.qtex"), "-s", "0", "1", "2", "3", "-r")
    sans, avec = out.split("\\only<2->{%")
    assert "\\only<1>{%" in sans and "\\draw[very thick]" not in sans
    assert avec.count("\\draw[very thick]") == 4
