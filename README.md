# QTeX

Monodépôt[^1] contenant les trois sous-modules QTeX :

- `qtex2xml`   : conversion QTeX → XML
- `qtex2latex` : conversion QTeX → LaTeX
- `qtex2amc`   : utilise `qtex2latex` pour générer une version AMC (auto-multiple-choice) de la question
                 (multichoice, numerical via `\AMCnumericChoices`, matching : une question AMC par
                 sous-question, à écrire dans un seul `\element`)
- `xml2xml`    : transformations XML → XML (traduction)

D'autres scripts utiles:

- `qtex2pdf`  : utilise `qtex2latex` pour générer un aperçu de la question au format pdf.
- `merge_xml` : qui permet de **fusionner plusieurs fichiers XML Moodle** (traduit ou non) en un seul 
                fichier global prêt à être importé dans Moodle.
- `qtex2exam` : utilise `qtex2latex` pour générer un examen LaTeX en utilisant le template examen 
                  du dépôt [templatesLaTex](https://github.com/EsmeEngineeringSchool/templatesLaTeX)
- `qtex2wooclap` : génère le fichier CSV d'import **Wooclap** (questions `multichoice`, `truefalse`
                 et `matching`) ; le code `<tt>` devient `$\texttt{...}$` (KaTeX), ou reste en texte
                 brut avec `--texte`. Ex. : `qtex2wooclap -i *.qtex -o seance03.csv`
- `tex_2qtex` : script de conversion du vieux format `tex_`[^2] vers qtex

### Emplacement du dépôt dans les scripts shell

`qtex2pdf`, `qtex2beamer` et `qtex2exam` trouvent seuls le dépôt : c'est le dossier parent
de `bin/` où se trouve le script, même appelé via un lien symbolique (`~/bin/qtex2pdf`).
Deux variables d'environnement permettent de changer ce comportement :

- `QTEX_ROOT`  : racine du dépôt (templates LaTeX dans `src/qtex/qtex2latex/templates/`) ;
- `QTEX_BUILD` : dossier de compilation LaTeX (défaut : `tests/build` du dépôt).

### Exemples et tests

- [`exemples/`](exemples/README.md) : un exemple lisible par type de question, pour
  **comprendre le format** (point de départ conseillé) ;
- [`tests/`](tests/README.md) : fichiers de **test intensif** (cas limites, fichiers invalides)
  et le script `python3 tests/run_tests.py` qui vérifie les convertisseurs.

### Visualisation rapide d’un XML Moodle

Ouvrir `tools/moodle_xml_viewer.html` dans un navigateur  
et charger un fichier depuis `exemples/xml/`.

### Tests

    python3 -m pytest tests/unit

- `tests/unit/test_parser.py` : tokenizer, lecture des exemples et refus des fichiers de `tests/invalid/`.
- `tests/unit/test_scripts.py` : `qtex2exam` (banque `tests/qtex2exam/`) et `qtex2beamer` (`tests/qtex2beamer/`),
  avec de faux `pdflatex` et `mupdf` : LaTeX n'est pas nécessaire.

## TODO
Un script de filtre du type `html2tex` est manquant et pourrait aller dans `qtex/common/`

[^1]: Ce dépôt est le résultat de la fusion de trois précédents dépôts maintenant disparus de https://github.com/EsmeEngineeringSchool/ 
[^2]: Ce format ne prenait en compte que deux types de questions multichoice (CM) et matching (A). [(exemple de fichier tex_)](exemples/tex_/gnu_2_en.tex_)
