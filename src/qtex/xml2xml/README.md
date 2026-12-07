# xml2xml

`xml2xml` est un outil en ligne de commande en Python permettant de **traduire automatiquement des fichiers XML Moodle** (banques de questions, quiz, etc.)  
en ciblant des balises spécifiques selon le type de question.

Il s'appuie sur le module [`lxml`](https://lxml.de/) pour la manipulation des fichiers XML et offre deux moteurs de traduction :

- **Google Translate gratuit** (par défaut, `-e google_trans`, module [`googletrans`](https://pypi.org/project/googletrans/), sans clé d'API)
- **[LibreTranslate](https://libretranslate.com/)** (`-e libretranslate`, serveur attendu sur `http://localhost:5000/translate`)

Ce dépôt inclut également un utilitaire complémentaire [`merge_xml`](#merge_xml) permettant de **fusionner plusieurs fichiers XML** traduits ou non.

---

## Utilisation

### help :
```bash
xml2xml -h
usage: xml2xml [-h] [-o OUTPUT] [-t TARGET] [-s SOURCE] [-e {google_trans,libretranslate}] [-c CONFIG] input

  input                    fichier XML Moodle à traduire
  -o, --output OUTPUT      fichier de sortie (défaut : <input>_<target>.xml)
  -t, --target TARGET      langue cible de la traduction : en, pt, es (défaut : en)
  -s, --source SOURCE      langue source de la traduction (défaut : fr)
  -e, --engine ENGINE      moteur de traduction (défaut : google_trans)
  -c, --config CONFIG      fichier de configuration des tags
```

### Traduire un fichier XML

```bash
xml2xml exemples/xml/multichoice.xml
```

produit `exemples/xml/multichoice_en.xml` (français vers anglais, Google Translate gratuit).

### Définir la langue cible et le moteur

```bash
xml2xml exemples/xml/multichoice.xml -t pt -e libretranslate -o multichoice_pt.xml
```

---
### Fichier de configuration

Vous pouvez enrichir la liste des **balises à traduire** ou à ne traduire qu'une seule fois
en fournissant un fichier via `--config` ou `-c`:

```bash
xml2xml exemples/xml/multichoice.xml -c tags.conf
```

Le fichier comporte des sections et pour chaque ligne définit après la section
doit contenir un **XPath** vers un tag, par exemple :

```
# [ translate ]
//answer/text
# [ translate_once ]
//correctfeedback/text
//partiallycorrectfeedback/text
//incorrectfeedback/text
```

---

## Tags traduisibles par défaut

Le script traduit uniquement certains tags selon le type de question Moodle.  
Ces règles sont définies dans le dictionnaire `tags_a_traduire_par_type` du fichier `xml2xml.py` :

```python
tags_a_traduire_par_type = {
    "coderunner"       : question_tags + general_feedback,
    "matching"         : question_tags + general_feedback + partial_feedbacks,
    "multichoice"      : question_tags + general_feedback + partial_feedbacks,
    "shortanswer"      : question_tags + general_feedback + partial_feedbacks,
    "shortanswerwiris" : question_tags + general_feedback,
    "numerical"        : question_tags + general_feedback,
    "category"         : category_tags
}
```

> Les balises `<name>` et `<questiontext>` sont toujours traduites.  
> Le contenu `<questiontext>` est automatiquement réécrit en CDATA si nécessaire.  
> Les réponses ne sont pas traduites (par défaut).

---

## merge_xml

Le dépôt contient également un second script : **`merge_xml.py`**.  
Il permet de **fusionner plusieurs fichiers XML Moodle** (traduit ou non) en un seul fichier global prêt à être importé dans Moodle.

### Exemple d'utilisation

```bash
merge_xml.py <repertoire>
```

Le script parcourt récursivement le répertoire indiqué, fusionne tous les fichiers XML qu'il contient et crée un fichier `<repertoire>.xml` à la racine.  
Chaque fichier est intégré à l'intérieur d'une balise `<quiz>...</quiz>` complète.

---

## Améliorations possibles

- Support d'autres moteurs de traduction (Claude, DeepL, etc.)  
- Détection automatique de la langue source  
- Meilleure gestion des CDATA et des balises complexes  
