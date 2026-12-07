#!/usr/bin/env python3
"""
Tests de non-régression des convertisseurs qtex (bibliothèque standard uniquement).

    python3 tests/run_tests.py          # depuis la racine du dépôt
    python3 tests/run_tests.py -v       # affiche chaque fichier testé

Ce qui est vérifié :
  - exemples/qtex/*.qtex et tests/qtex/*.qtex (fichiers valides) :
      qtex2xml réussit et produit un XML bien formé ;
      qtex2latex réussit (pour tous les types, même ceux qu'il ignore) ;
      la conversion groupée de chaque dossier (qtex2xml -i dossier/*.qtex) réussit ;
  - tests/invalid/* (fichiers invalides) : qtex2xml échoue (code de retour non nul).

KNOWN_FAILURES liste les fichiers valides qui échouent à cause d'un bug connu :
ils sont signalés XFAIL sans faire échouer la suite, et XPASS (simple
avertissement) une fois le bug corrigé : il faut alors les retirer de la liste.
"""
import os
import subprocess
import sys
import xml.dom.minidom
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BIN = ROOT / "bin"
VALID_DIRS = [ROOT / "exemples" / "qtex", ROOT / "tests" / "qtex"]
INVALID_DIR = ROOT / "tests" / "invalid"

# fichier (relatif à la racine) -> raison
KNOWN_FAILURES = {
    "tests/qtex/multichoicewiris.qtex":
        "format_qtex : multichoicewirisinfo est vide, ANSW_GRAD/ANSW_TEXT jamais lus (KeyError)",
}

ENV = dict(os.environ, PYTHONPATH=str(ROOT / "src"))


def run(tool, files):
    return subprocess.run([sys.executable, str(BIN / tool), "-i", *map(str, files)],
                          cwd=ROOT, env=ENV, capture_output=True, text=True)


def last_line(text):
    lines = text.strip().splitlines()
    return lines[-1] if lines else ""


def check_valid(path):
    """Retourne None si tout va bien, sinon le message d'erreur."""
    res = run("qtex2xml", [path])
    if res.returncode != 0:
        return f"qtex2xml : {last_line(res.stderr)}"
    try:
        xml.dom.minidom.parseString(res.stdout)
    except Exception as err:
        return f"qtex2xml : XML mal formé ({err})"
    res = run("qtex2latex", [path])
    if res.returncode != 0:
        return f"qtex2latex : {last_line(res.stderr)}"
    return None


def main():
    verbose = "-v" in sys.argv[1:]
    failures, xfail, xpass, count = [], [], [], 0

    for folder in VALID_DIRS:
        files = sorted(folder.glob("*.qtex"))
        for path in files:
            if path.name == "category.qtex":
                continue
            count += 1
            rel = str(path.relative_to(ROOT))
            err = check_valid(path)
            if rel in KNOWN_FAILURES:
                (xfail if err else xpass).append(rel)
                status = "XFAIL" if err else "XPASS"
            elif err:
                failures.append(f"{rel} : {err}")
                status = "FAIL"
            else:
                status = "ok"
            if verbose or status != "ok":
                print(f"{status:5} {rel}" + (f"  ({err})" if err and verbose else ""))
        # conversion groupée, comme un utilisateur le ferait
        batch = [p for p in files if str(p.relative_to(ROOT)) not in KNOWN_FAILURES]
        count += 1
        res = run("qtex2xml", batch)
        rel = str(folder.relative_to(ROOT))
        if res.returncode != 0:
            failures.append(f"{rel}/*.qtex (groupé) : {last_line(res.stderr)}")
        elif verbose:
            print(f"ok    {rel}/*.qtex (groupé)")

    for path in sorted(INVALID_DIR.iterdir()):
        if not path.is_file():
            continue
        count += 1
        rel = str(path.relative_to(ROOT))
        res = run("qtex2xml", [path])
        if res.returncode == 0:
            failures.append(f"{rel} : accepté alors qu'il est invalide")
            print(f"FAIL  {rel}")
        elif verbose:
            print(f"ok    {rel}  ({last_line(res.stderr)})")

    print()
    for f in failures:
        print("ÉCHEC :", f)
    for f in xpass:
        print(f"XPASS : {f} fonctionne désormais, le retirer de KNOWN_FAILURES")
    print(f"{count} tests, {len(failures)} échec(s), {len(xfail)} échec(s) attendu(s), "
          f"{len(xpass)} réussite(s) inattendue(s)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
