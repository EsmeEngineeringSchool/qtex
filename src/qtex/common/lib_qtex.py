import sys
from pathlib import Path

from .format_qtex import types_with_requirements, same_number, infos, entrees
from .qtex_parser import tokenize, ParseError

# --------------------------------------------------------------------
# indentation LaTeX/XML (déplacée depuis string_.py, utilisée par qtex2xml)
def tab(k):
    return k * "\t"

# --------------------------------------------------------------------
# (clé d'info, formes présentes dans le fichier) pour un élément de infos :
#   'Q'            -> ('Q', ['Q'])
#   ('Q','Q_LONG') -> ('Q', ['Q', 'Q_LONG'])
# NB : dans un tuple, cle[0] est la clé d'info ET une clé du fichier possible
# (l'ancienne quellecle testait grep(cle[0]) comme les autres).
def _variants(spec):
    if isinstance(spec, tuple):
        return spec[0], list(spec)
    return spec, [spec]


# --------------------------------------------------------------------
# Valeurs par défaut ; entries = sortie de tokenize(), pas le texte brut.
# Langages acceptés pour #CR_TYPE.
CR_LANGUAGES = ("python3", "bash")

def default_values_before(entries, filename=None):
    info = {}
    type_entries = [e for e in entries if e.key == "TYPE"]
    if not type_entries:
        raise ParseError(0, "missing_type", "entrée #TYPE absente", filename)
    info["TYPE"] = type_entries[0].value
    qtype = info["TYPE"]

    def values(*keys):
        return [e.value for e in entries if e.key in keys]

    # clé canonique -> toutes ses variantes (courte + longue(s))
    var = {}
    for spec in infos.get(qtype, []) + infos["question"]:
        ik, vs = _variants(spec)
        var.setdefault(ik, []).extend(vs)

    def has_key(g):
        return bool(values(*var.get(g, [g])))

    def count_key(g):
        return len(values(*var.get(g, [g])))

    info["Q_IMG"] = ""
    info["EXTRA_Q_LONG"] = ""
    # clés facultatives : vides si absentes du fichier (remplacées par _fill sinon)
    info["GFBACK"] = ""
    info["TAGS"] = ""
    if qtype in ("multichoice", "multichoicewiris", "shortanswer", "matching"):
        info["CFBACK"] = info["PFBACK"] = info["IFBACK"] = ""
    if qtype == "coderunner":
        info["CR_PRELOAD"] = ""
    if qtype == "stack":
        info["STACK_QVAR"] = info["STACK_SFBACK"] = ""

    m = 1
    if qtype in types_with_requirements:
        present = [g for g in same_number[qtype] if has_key(g)]
        if not present:
            raise ParseError(1, "missing_keys",
                             f"clés manquantes pour {qtype} : "
                             f"au moins une de {same_number[qtype]} est requise",
                             filename)
        m = count_key(present[0])
        # matching compris : autant de réponses (#ANSW_TEXT) que de sous-questions (#SUB_Q)
        counts = {g: count_key(g) for g in present}
        if len(set(counts.values())) > 1:
            detail = ", ".join(f"#{g} : {n}" for g, n in counts.items())
            raise ParseError(1, "mismatched_count",
                             f"nombre d'entrées différent pour {qtype} ({detail})",
                             filename)

    match qtype:
        case "truefalse":
            if not has_key("ANSW_FBACK"): info["ANSW_FBACK"] = [None] * 2
            if not has_key("ANSW_TEXT"):  info["ANSW_TEXT"]  = [""] * 2
            # une seule réponse donnée sans note : check_values_after la note 100 et
            # ajoute l'opposée à 0 ; il faut donc laisser ANSW_GRAD vide ici
            if not has_key("ANSW_GRAD"):
                info["ANSW_GRAD"] = [] if count_key("ANSW_TEXT") == 1 else ["0"] * 2
            if not has_key("ANSW_IMG"):  info["ANSW_IMG"]   = [""] * 2
        case "multichoice" | "numerical" | "multichoicewiris" | "shortanswerwiris" | "matching" | "shortanswer":
            if not has_key("ANSW_FBACK"): info["ANSW_FBACK"] = [None] * m
            if not has_key("ANSW_TEXT"):  info["ANSW_TEXT"]  = [""] * m
            if not has_key("ANSW_GRAD"): info["ANSW_GRAD"]  = ["0"] * m
            if not has_key("ANSW_IMG"):  info["ANSW_IMG"]   = [""] * m
        case "coderunner":
            if not has_key("CR_TYPE"):                 info["CR_TYPE"] = "python3"
            if not has_key("CR_TEMPLATE"):             info["CR_TEMPLATE"] = ""
            if not has_key("CR_ACELANG"):              info["CR_ACELANG"] = ""
            if not has_key("CR_TWIGALL"):              info["CR_TWIGALL"] = "0"
            if not has_key("CR_ISCOMBINATORTEMPLATE"): info["CR_ISCOMBINATORTEMPLATE"] = "1"
            if not has_key("CR_PENALTYREGIME"):        info["CR_PENALTYREGIME"] = "0,5,10,..."
            if not has_key("CR_CASE_ASEXAMPLE"):       info["CR_CASE_ASEXAMPLE"] = ["0"] * m
            if not has_key("CR_CASE_MARK"):            info["CR_CASE_MARK"] = ["1.0"] * m
            if not has_key("CR_CASE_EXPECTED"):        info["CR_CASE_EXPECTED"] = [""] * m
            if not has_key("CR_CASE_DISPLAY"):         info["CR_CASE_DISPLAY"] = ["SHOW"] * m
            if not has_key("CR_CASE_STDIN"):           info["CR_CASE_STDIN"] = [""] * m
            if not has_key("CR_CASE_EXTRA"):           info["CR_CASE_EXTRA"] = [""] * m
            cr_answer = values("CR_ANSWER")
            if not cr_answer:
                raise ParseError(1, "missing_key", "entrée #CR_ANSWER absente pour une question coderunner", filename)
            info["answerboxlines"] = str(int((cr_answer[0].count("\n") + 1) * 1.2))
    # NB : dans l'ancien code, le second 'case "matching":' (défaut SUB_Q) était
    # du code mort, jamais atteint. Déplacé ici, il s'applique réellement :
    if qtype == "matching" and not has_key("SUB_Q"):
        info["SUB_Q"] = [""] * m
    return info

# --------------------------------------------------------------------
# Range les entrées dans info, DANS L'ORDRE DU FICHIER.
def _fill(info, entries, specs):
    mapping = {}
    for spec in specs:
        ik, vs = _variants(spec)
        for v in vs:
            mapping[v] = ik
    for e in entries:
        ik = mapping.get(e.key)
        if ik is None:
            continue
        if entrees[e.key]["multiple"]:
            info.setdefault(ik, []).append(e.value)
        else:
            info[ik] = e.value      # dernier gagnant, en ordre du fichier (Q, Q_LONG…)

# ----------------------------------------------------------------------------------------------
# Vérifier quelques valeurs données à certaines clés
def check_values_after(info, entries=(), filename=None):
    ALLOWED_CR_CASE_DISPLAY = ["SHOW", "HIDE", "HIDE_IF_SUCCEED", "HIDE_IF_FAIL"]
    match info["TYPE"]:
        case "truefalse":
            # l'idée est de regarder si ANSW_TEXT est donné :
            # si oui :
            #   - compléter ANSW_TEXT par l'opposé
            #   - si ANSW_GRAD est donné, il faut compléter par un 0
            #   - si ANSW_GRAD n'est pas donnée, il faut compléter par un 100 et 0
            if len(info["ANSW_TEXT"]) == 1:
                if len(info["ANSW_GRAD"]) == 0:
                    info["ANSW_GRAD"].append("100")
                    info["ANSW_GRAD"].append("0")
                if len(info["ANSW_GRAD"]) == 1:
                    info["ANSW_GRAD"].append("0")
                info["ANSW_TEXT"].append("false" if info["ANSW_TEXT"][0] == "true" else "true")
        case "coderunner":
            for v in info["CR_CASE_DISPLAY"]:
                if v not in ALLOWED_CR_CASE_DISPLAY:
                    line = next((e.line_start for e in entries
                                 if e.key == "CR_CASE_DISPLAY" and e.value == v), 1)
                    raise ParseError(line, "bad_display",
                                     f"valeur de #CR_CASE_DISPLAY non supportée : {v} "
                                     f"(attendu : {', '.join(ALLOWED_CR_CASE_DISPLAY)})",
                                     filename)
        case _:
            return

# --------------------------------------------------------------------
# Avertit (sans bloquer) des clés qui seront ignorées : clé inconnue du
# format (faute de frappe, ex. #ANSWER_TEXT) ou clé connue mais inutilisée
# par ce type de question (ex. #SUB_Q dans un multichoice).
def warn_ignored_keys(entries, qtype, filename):
    if qtype != "category" and qtype not in infos:
        return                      # type inconnu : l'erreur est levée plus loin
    specs = infos["global"] if qtype == "category" else \
            infos["global"] + infos["question"] + infos.get(qtype, [])
    used = {v for spec in specs for v in _variants(spec)[1]}
    for e in entries:
        if e.key not in entrees:
            msg = f"clé #{e.key} inconnue, ignorée"
        elif e.key not in used:
            msg = f"clé #{e.key} inutilisée par le type {qtype}, ignorée"
        else:
            continue
        print(f"{filename}:{e.line_start}: avertissement : {msg}", file=sys.stderr)

# --------------------------------------------------------------------
# Lecture d'un fichier au format qtex : retourne le dictionnaire info.
def readqtex(path, file):
    data = file.read()
    filename = getattr(file, "name", "<qtex>")
    try:
        entries, _errors = tokenize(data, strict=True)
        info = default_values_before(entries, filename)
    except ParseError as err:
        if err.filename is None:
            raise ParseError(err.line, err.code, err.message, filename) from None 
        raise
    info["PATH"] = path
    info["ID"] = Path(filename).stem
    qtype = info["TYPE"]
    warn_ignored_keys(entries, qtype, filename)
    if qtype == "category":
        _fill(info, entries, infos["global"])
        return info
    _fill(info, entries, infos["global"] + infos["question"])
    if qtype == "description":
        return info
    if qtype not in infos:
        raise ParseError(1, "unknown_type", f"type de question inconnu : {qtype}", filename)
    _fill(info, entries, infos[qtype])
    if qtype == "coderunner" and info["CR_TYPE"] not in CR_LANGUAGES:
        line = next((e.line_start for e in entries if e.key == "CR_TYPE"), 1)
        raise ParseError(line, "unknown_language",
                         f"langage coderunner non supporté : {info['CR_TYPE']} "
                         f"(attendu : {', '.join(CR_LANGUAGES)})",
                         filename)
    check_values_after(info, entries, filename)
    return info
