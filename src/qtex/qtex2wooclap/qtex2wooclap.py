#!/usr/bin/env python3
"""
qtex2wooclap : conversion de fichiers qtex vers le CSV d'import de Wooclap.

Format produit (celui des anciens CSV du module Unix) :
    Type,Title,Correct,Choice,Choice,...
    MCQ,"<question>",1 3,"<choix 1>","<choix 2>",...
    Matching,"<question>",,"<gauche> --- <droite>",...

- multichoice et truefalse -> MCQ (Correct = numéros des choix dont #ANSW_GRAD > 0)
- matching                  -> Matching (paires #SUB_Q --- #ANSW_TEXT)
- les autres types (numerical, shortanswer, coderunner, ...) sont ignorés,
  avec un message sur la sortie d'erreur.

Le texte qtex est en HTML ; Wooclap affiche du texte brut et des formules KaTeX
entre $...$. Le contenu de <tt>...</tt> devient $\\texttt{...}$ (caractères
spéciaux échappés pour KaTeX) ; avec --texte, il reste en texte brut.
"""
import argparse
import csv
import html
import re
import sys

from qtex.common.lib_qtex import readqtex
from qtex.common.qtex_parser import ParseError

SEP_MATCHING = " --- "

# caractères spéciaux dans \texttt{...} (mode texte KaTeX)
_KATEX_TT = {
    "\\": r"\textbackslash{}",
    "{": r"\{",
    "}": r"\}",
    "$": r"\$",
    "#": r"\#",
    "%": r"\%",
    "&": r"\&",
    "_": r"\_",
    "~": r"\textasciitilde{}",
    "^": r"\textasciicircum{}",
}

_TT = re.compile(r"<tt>(.*?)</tt>", re.DOTALL)
# balises HTML connues retirées (le reste, ex. <nom_fichier>, est du texte)
_TAGS = re.compile(r"</?(?:p|b|strong|i|em|u|code|span|div|sub|sup|pre|ul|ol)\b[^>]*>", re.IGNORECASE)
_BR = re.compile(r"<br\s*/?>", re.IGNORECASE)
_LI = re.compile(r"<li\b[^>]*>", re.IGNORECASE)


def tt_katex(code: str) -> str:
    """Contenu d'une balise <tt> (HTML) -> $\\texttt{...}$ pour Wooclap."""
    code = html.unescape(code)
    if not code.strip():
        return code
    return "$\\texttt{" + "".join(_KATEX_TT.get(c, c) for c in code) + "}$"


def html_to_wooclap(text: str, katex: bool = True) -> str:
    """Texte HTML d'un champ qtex -> texte d'une cellule Wooclap (une ligne)."""
    if text is None:
        return ""
    text = _BR.sub(" ", text)
    text = _LI.sub(" - ", text)
    text = re.sub(r"</li>", " ", text, flags=re.IGNORECASE)
    # on traite <tt> avant d'enlever les autres balises et de décoder les entités
    parts = []
    last = 0
    for m in _TT.finditer(text):
        parts.append(html.unescape(_TAGS.sub("", text[last:m.start()])))
        code = _TAGS.sub("", m.group(1))
        parts.append(tt_katex(code) if katex else html.unescape(code))
        last = m.end()
    parts.append(html.unescape(_TAGS.sub("", text[last:])))
    out = "".join(parts)
    # formules MathJax \( ... \) et \[ ... \] -> délimiteurs KaTeX de Wooclap
    out = re.sub(r"\\\((.*?)\\\)", r"$\1$", out, flags=re.DOTALL)
    out = re.sub(r"\\\[(.*?)\\\]", r"$\1$", out, flags=re.DOTALL)
    return re.sub(r"\s+", " ", out).strip()


def _grad(value) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return 0.0


VRAI_FAUX = {"fr": ("Vrai", "Faux"), "en": ("True", "False")}


def qtex_to_row(info: dict, katex: bool = True, langue: str = "fr"):
    """Dictionnaire info (readqtex) -> ligne CSV Wooclap, ou None si type non géré."""
    conv = lambda t: html_to_wooclap(t, katex)
    title = conv(info.get("Q", ""))
    qtype = info["TYPE"]
    if qtype in ("multichoice", "truefalse"):
        texts = info["ANSW_TEXT"]
        if qtype == "truefalse":
            vrai, faux = VRAI_FAUX[langue]
            texts = [vrai if t == "true" else faux if t == "false" else t for t in texts]
        correct = [str(k + 1) for k, g in enumerate(info["ANSW_GRAD"]) if _grad(g) > 0]
        return ["MCQ", title, " ".join(correct)] + [conv(t) for t in texts]
    if qtype == "matching":
        pairs = zip(info["SUB_Q"], info["ANSW_TEXT"])
        return ["Matching", title, ""] + [conv(q) + SEP_MATCHING + conv(a) for q, a in pairs]
    return None


def parsing():
    parser = argparse.ArgumentParser(
        prog="qtex2wooclap",
        description="Conversion de fichiers qtex vers le CSV d'import Wooclap")
    parser.add_argument("-i", "--input", nargs="+", required=True, metavar="FILE",
                        help="fichier(s) qtex")
    parser.add_argument("-o", "--output", default=None, metavar="FILE",
                        help="fichier CSV de sortie (défaut : sortie standard)")
    parser.add_argument("-p", "--path", default="", help="chemin des fichiers qtex (images)")
    parser.add_argument("-l", "--langue", choices=["fr", "en"], default="fr",
                        help="langue des libellés Vrai/Faux des questions truefalse (défaut : fr)")
    parser.add_argument("--texte", action="store_true",
                        help="ne pas utiliser KaTeX : le code <tt> reste en texte brut")
    return parser.parse_args()


def main_qtex_to_wooclap():
    args = parsing()
    rows = []
    for name in args.input:
        if name.endswith("category.qtex"):
            continue
        try:
            with open(name, encoding="utf-8") as f:
                info = readqtex(args.path, f)
        except ParseError as err:
            print(err, file=sys.stderr)
            sys.exit(1)
        if info["TYPE"] in ("category", "description"):
            continue
        if info.get("Q_IMG") or any(info.get("ANSW_IMG") or []):
            print(f"{name} : images non exportées vers Wooclap, à ajouter à la main",
                  file=sys.stderr)
        row = qtex_to_row(info, katex=not args.texte, langue=args.langue)
        if row is None:
            print(f"{name} : type {info['TYPE']} non géré par Wooclap, question ignorée",
                  file=sys.stderr)
            continue
        rows.append(row)
    nchoices = max((len(r) - 3 for r in rows), default=4)
    header = ["Type", "Title", "Correct"] + ["Choice"] * nchoices
    out = open(args.output, "w", encoding="utf-8", newline="") if args.output else sys.stdout
    try:
        writer = csv.writer(out, quoting=csv.QUOTE_MINIMAL, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)
    finally:
        if args.output:
            out.close()
    print(f"{len(rows)} question(s) écrite(s)", file=sys.stderr)


if __name__ == "__main__":
    main_qtex_to_wooclap()
