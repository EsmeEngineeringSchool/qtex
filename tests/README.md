# Tests QTeX

Fichiers destinés à **éprouver les convertisseurs**, pas à apprendre le format
(pour cela, voir [`exemples/`](../exemples/README.md)).

| Dossier / fichier | Contenu |
|---|---|
| `run_tests.py` | lance tous les tests (bibliothèque standard Python uniquement) |
| `qtex/` | fichiers **valides** : chaque clé, chaque type et des cas limites (BOM, CRLF, caractères spéciaux, blocs vides, ordre des clés…) |
| `invalid/` | fichiers **invalides** que les convertisseurs doivent refuser |
| `*.xml`, `*.conf`, `merging_xml/` | entrées et sorties de référence de `xml2xml` et `merge_xml` |
| `tex2html.data` | données de test de `tex2html` |
| `unit/` | tests pytest : tokenizer, code d'erreur de chaque fichier invalide, scripts `qtex2exam` et `qtex2beamer` |
| `qtex2exam/`, `qtex2beamer/` | fichiers d'entrée des tests de ces deux scripts |
| `build/` | dossier de compilation LaTeX (ignoré par git) |

## Lancer les tests

```bash
python3 tests/run_tests.py       # résumé
python3 tests/run_tests.py -v    # détail fichier par fichier
```

Tests pytest (`pip install pytest`), sans LaTeX : `pdflatex` et `mupdf` y sont remplacés par de faux programmes :

```bash
python3 -m pytest tests/unit
```

Pour chaque fichier valide de `exemples/qtex/` et `tests/qtex/`, le script vérifie
que `qtex2xml` réussit et produit un XML bien formé, puis que `qtex2latex` réussit.
Chaque dossier est aussi converti d'un bloc (`qtex2xml -i dossier/*.qtex`).
Chaque fichier de `invalid/` doit être refusé (code de retour non nul).

Les fichiers qui échouent à cause d'un bug connu sont listés dans `KNOWN_FAILURES`
en tête du script : ils apparaissent en `XFAIL` sans faire échouer la suite.

## Ajouter un cas

- un cas valide : `tests/qtex/<sujet>_<cas>.qtex`, avec un `#NAME` qui décrit ce qui est testé ;
- un cas invalide : `tests/invalid/<erreur>.qtex`, un seul défaut par fichier si possible,
  et son code d'erreur attendu dans `CODE_ATTENDU` de `tests/unit/test_parser.py`.

Les fichiers de `tests/qtex/` peuvent désigner les images de `exemples/qtex/assets/`
par un chemin relatif (`../../exemples/qtex/assets/…`).
