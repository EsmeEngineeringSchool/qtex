# Exemples QTeX

Ce dossier contient des exemples **à lire pour comprendre le format** : un fichier
par type de question, court et réaliste. Les fichiers destinés aux tests intensifs
(cas limites, erreurs) sont dans [`tests/`](../tests/README.md).

- `qtex/` : questions au format qtex (et leurs images dans `qtex/assets/`) ;
- `xml/`  : fichiers XML Moodle d'exemple pour `xml2xml` et `merge_xml` ;
- `tex_/` : un exemple de l'ancien format `tex_`, à convertir avec `tex_2qtex`.

## Essayer

Depuis la racine du dépôt :

```bash
export PYTHONPATH=$PWD/src PATH=$PWD/bin:$PATH
qtex2xml   -i exemples/qtex/*.qtex -o tous_les_exemples.xml   # import Moodle
qtex2latex -i exemples/qtex/multichoice.qtex                   # LaTeX sur la sortie standard
qtex2pdf   exemples/qtex/matching.qtex                         # aperçu PDF
```

`qtex2xml` ajoute automatiquement la catégorie décrite par `category.qtex` si ce
fichier se trouve dans le même dossier que le premier fichier converti.

## Le format en cinq règles

1. Chaque ligne utile commence, **en colonne 0**, par une clé en majuscules : `#TYPE`, `#Q`…
2. Une clé **courte** prend le reste de la ligne : `#Q Combien font deux et deux ?`
3. Une clé **longue** (suffixe `_LONG`, et `CR_TEMPLATE`, `CR_PRELOAD`, `CR_ANSWER`)
   ouvre un bloc fermé par une ligne `#END <CLÉ>` ; à l'intérieur, tout est du texte
   brut, même une ligne qui commence par `#`.
4. Les clés répétables (`ANSW_*`, `SUB_Q`, `CR_CASE_*`) sont associées **dans l'ordre** :
   le 2e `#ANSW_GRAD` va avec le 2e `#ANSW_TEXT`, et elles doivent être aussi nombreuses.
5. Les lignes vides sont ignorées. Il n'existe **pas de commentaire** : une ligne qui
   ne commence pas par une clé est une erreur.

La liste complète des clés est dans [`docs/entrees.md`](../docs/entrees.md) et
[`src/qtex/common/format_qtex.py`](../src/qtex/common/format_qtex.py).

## Les exemples, du plus simple au plus complet

| Fichier | Type | Ce qu'il montre |
|---|---|---|
| `category.qtex` | category | catégorie Moodle dans laquelle importer les questions |
| `description.qtex` | description | texte seul, sans réponse (`Q_LONG`, `GFBACK`) |
| `truefalse.qtex` | truefalse | `ANSW_GRAD 100` + `ANSW_TEXT true` : la réponse `false` (0 %) est ajoutée |
| `truefalse_faux.qtex` | truefalse | bonne réponse « faux » et un retour par réponse (`ANSW_FBACK`) |
| `shortanswer.qtex` | shortanswer | plusieurs réponses acceptées (`quatre` ou `4`) |
| `numerical.qtex` | numerical | réponse numérique, formules LaTeX `$$…$$` |
| `multichoice.qtex` | multichoice | plusieurs bonnes réponses (notes en %), retours `CFBACK`/`PFBACK`/`IFBACK` |
| `multichoice_feedback.qtex` | multichoice | `GFBACK_LONG`, `ANSW_TEXT_LONG`, un `ANSW_FBACK` par réponse |
| `multichoice_img.qtex` | multichoice | images en réponse : `ANSW_IMG chemin largeur hauteur` |
| `multichoice_qimg.qtex` | multichoice | image dans l'énoncé : `Q_IMG` + balise `<img>` dans `EXTRA_Q_LONG` |
| `matching.qtex` | matching | paires `SUB_Q` / `ANSW_TEXT` à associer |
| `shortanswerwiris.qtex` | shortanswerwiris | réponse formelle évaluée par Wiris |
| `stack.qtex` | stack | question STACK (`STACK_QVAR`, `STACK_SFBACK`) |
| `python_coderunner.qtex` | coderunner | code Python : `CR_PRELOAD`, `CR_ANSWER`, cas de test |
| `bash_coderunner.qtex` | coderunner | script bash : `CR_TEMPLATE`, `CR_CASE_STDIN`, `CR_CASE_EXPECTED_LONG`, `CR_CASE_DISPLAY` |

## Lecture commentée : `multichoice_feedback.qtex`

```text
#TYPE multichoice                     ← type de question Moodle (obligatoire)
#NAME Exemple de question …           ← nom affiché dans la banque de questions
#Q_LONG                               ← énoncé sur plusieurs lignes, HTML autorisé
<p>Quelle commande affiche …</p>
#END Q_LONG                           ← fin du bloc : exactement « #END » + le nom de la clé
#GFBACK_LONG                          ← retour général, montré après la réponse
…
#END GFBACK_LONG
#CFBACK / #PFBACK / #IFBACK           ← retours si la réponse est correcte / partielle / fausse
#ANSW_GRAD 100                        ← note de la 1re réponse (en %)
#ANSW_GRAD 0                          ← note de la 2e réponse
#ANSW_GRAD 0                          ← note de la 3e réponse
#ANSW_TEXT <tt>cat fichier.txt</tt>   ← 1re réponse (<tt> : police à chasse fixe)
#ANSW_TEXT <tt>ls fichier.txt</tt>    ← 2e réponse
#ANSW_TEXT_LONG                       ← 3e réponse, sur plusieurs lignes :
…                                        les formes courte et longue se mélangent
#END ANSW_TEXT_LONG
#ANSW_FBACK …                         ← retour propre à chaque réponse, dans le même ordre
#TAGS qtex2xml exemple …              ← étiquettes Moodle, séparées par des espaces
```

Les annotations `←` ne font pas partie du format : le fichier lui-même n'en contient pas.
