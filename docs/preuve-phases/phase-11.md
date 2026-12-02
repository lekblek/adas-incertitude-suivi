# Preuve phase 11 — réplication

Statut : **partielle**. Écrit : `docs/replication.md` (installation, vérifications, lancement, ordre de reproduction, procédure KITTI), README mis à jour, `verify-paper`.

Vérifié dans cette session (environnement existant, pas une installation propre) : `pytest` 58 passés, `ruff` propre, `verify_paper` 21 OK, tests et build Angular passés en phase 05, API et interface lancées et essayées dans le navigateur intégré.

**Non vérifié** : installation depuis un environnement vierge (venv neuf, `npm ci`) ; ré-exécution complète de bout en bout de l'expérience de simulation depuis zéro (le test scellé ne doit pas être relancé librement ; les checkpoints GPU ne sont pas reproductibles bit à bit) ; absence de commande unique `reproduce`.
