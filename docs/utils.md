# Quelques scripts secondaires utiles 

## `transqtex`

Permet de traduire une question qtex (par défaut du français vers l'anglais, options `-s` et `-t`)
avec Google Translate gratuit (module `googletrans`, sans clé d'API)

Exemple :

    bin/transqtex -i examples/bashcoderunner.qtex qtex_en/bashcoderunner_en.qtex

si l'option -o n'est pas donnée écrit dans la sortie standard

## `transqtexAll` :

Applique `transqtex` à tous les fichiers d'un répertoire passé en argument

Exemple :

    bin/transqtexAll qtex qtex_en
