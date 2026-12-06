# Fichiers qtex invalides

Chaque fichier doit être refusé avec une `ParseError`. Le nom du fichier est le
code d'erreur attendu (`stray_line.qtex` → `stray_line`), sauf exceptions listées
dans `tests/unit/test_parser.py`.

Ces fichiers servent aux tests : ils ne sont pas des exemples du format
(voir `exemples/`).
