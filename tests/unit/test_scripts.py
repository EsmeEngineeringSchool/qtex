"""Tests des scripts bash qtex2exam et qtex2beamer.

pdflatex et mupdf sont remplacés par de faux programmes : on vérifie le .tex
produit et les appels, pas la compilation LaTeX elle-même.
"""
import os
import time
import subprocess

import pytest

from conftest import REPO

FAUX_PDFLATEX = """#!/bin/bash
# crée <dossier de sortie>/<nom>.pdf et note l'appel
out=.; prev=""
for a in "$@"; do
    case $a in -output-directory=*) out=${a#*=};; esac
    [ "$prev" = "-output-directory" ] && out=$a
    prev=$a
done
echo "pdflatex $*" >> "$FAUX_LOG"
touch "$out/$(basename "${@: -1}" .tex).pdf"
"""
FAUX_MUPDF = """#!/bin/bash
echo "mupdf $*" >> "$FAUX_LOG"
"""


@pytest.fixture
def env(tmp_path):
    """Environnement isolé : faux pdflatex/mupdf, QTEX_ROOT temporaire (src -> dépôt)."""
    stubs = tmp_path / "stubs"
    stubs.mkdir()
    for nom, code in (("pdflatex", FAUX_PDFLATEX), ("mupdf", FAUX_MUPDF)):
        (stubs / nom).write_text(code)
        (stubs / nom).chmod(0o755)
    root = tmp_path / "root"
    (root / "tests").mkdir(parents=True)
    (root / "src").symlink_to(REPO / "src")
    build = tmp_path / "build"
    build.mkdir()
    return {
        **os.environ,
        "PATH": f"{stubs}:{REPO / 'bin'}:{os.environ['PATH']}",
        "PYTHONPATH": str(REPO / "src"),
        "QTEX_ROOT": str(root),
        "QTEX_BUILD": str(build),
        "FAUX_LOG": str(tmp_path / "appels.log"),
    }


def lancer(env, *args, cwd):
    return subprocess.run(args, env=env, cwd=cwd, capture_output=True, text=True, timeout=120)


def appels(env):
    try:
        with open(env["FAUX_LOG"]) as f:
            return f.read().splitlines()
    except FileNotFoundError:
        return []


EXAM = REPO / "tests" / "qtex2exam"
OPTIONS_EXAM = ["-e", "Examen test", "-m", "TEST", "-t", "Titre", "-p", "P1",
                "-d", "2026-01-01", "-l", "french", "-a", "2026-2027", "-s", "42"]


def ordre_des_questions(tex):
    return [nom for pos, nom in sorted((tex.find(f"({n})"), n) for n in ("alpha", "beta", "gamma"))
            if pos >= 0]


def test_qtex2exam_ordre_impose(env, tmp_path):
    r = lancer(env, "qtex2exam", "-q", str(EXAM / "questions"), "-o", str(EXAM / "ordre.txt"),
               *OPTIONS_EXAM, cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    build = tmp_path / "build"
    for doc in ("enonce", "corrige"):
        tex = (build / f"TEST_P1_2026-2027_examen_test_{doc}.tex").read_text()
        assert ordre_des_questions(tex) == ["gamma", "alpha", "beta"]
        assert (build / f"TEST_P1_2026-2027_examen_test_{doc}.pdf").exists()
        assert not (tmp_path / "root" / "tests" / f"TEST_P1_2026-2027_examen_test_{doc}.pdf").exists()
    assert sum(a.startswith("pdflatex") for a in appels(env)) == 4   # 2 runs x 2 documents


def test_qtex2exam_toutes_les_questions(env, tmp_path):
    r = lancer(env, "qtex2exam", "-q", str(EXAM / "questions"), *OPTIONS_EXAM, cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    tex = (tmp_path / "build" / "TEST_P1_2026-2027_examen_test_enonce.tex").read_text()
    assert sorted(ordre_des_questions(tex)) == ["alpha", "beta", "gamma"]


@pytest.mark.parametrize("corrige", [False, True])
def test_qtex2beamer(env, tmp_path, corrige):
    args = ["qtex2beamer", "-i", str(REPO / "tests" / "qtex2beamer" / "question.qtex")]
    if corrige:
        args.insert(1, "-c")
    r = lancer(env, *args, cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    tex = (tmp_path / "build" / "tmp_simple.tex").read_text()
    assert tex.rstrip().endswith(r"\end{document}")
    assert tex.count(r"\begin{frame}") == (2 if corrige else 1)
    assert any(a.startswith("pdflatex") for a in appels(env))


@pytest.mark.parametrize("option_n", [False, True])
def test_qtex2beamer_option_n(env, tmp_path, option_n):
    # -n : compile sans ouvrir mupdf ; sans -n, mupdf est lancé
    args = ["qtex2beamer", "-i", str(REPO / "tests" / "qtex2beamer" / "question.qtex")]
    if option_n:
        args.insert(1, "-n")
    r = lancer(env, *args, cwd=tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert any(a.startswith("pdflatex") for a in appels(env))
    time.sleep(0.5)   # mupdf est lancé en arrière-plan
    assert any(a.startswith("mupdf") for a in appels(env)) == (not option_n)


def test_qtex2exam_ordre_sans_erreur_ni_fichier_temporaire(env, tmp_path):
    # avec -o, nb_qtex doit être défini (sinon bc affiche une erreur de syntaxe)
    # et aucun fichier temporaire ne doit rester dans le dossier courant
    r = lancer(env, "qtex2exam", "-q", str(EXAM / "questions"), "-o", str(EXAM / "ordre.txt"),
               *OPTIONS_EXAM, cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert "syntax error" not in r.stderr
    assert "100 %" in r.stdout
    assert not (tmp_path / "tmp_qtex").exists()
