# Preuve phase 12 — démonstration locale

Statut : **terminée en local, sans Docker construit**. Livrables : `deploy/demo.ps1`, `deploy/demo_check.py`, `deploy/compose.yaml`, `deploy/Dockerfile.{backend,frontend}`, `deploy/nginx.conf`, `deploy/requirements-demo.txt`, `.dockerignore`, `docs/demo.md`.

## Vérifié (sortie réelle de `python deploy/demo_check.py` contre un uvicorn local)
health OK ; run simulé (3 méthodes dont appris, 120 images, 3 piétons) 202 puis `succeeded` ; export zip = manifest, config, tracks, warnings, README, metrics (aucune image) ; run de 100 000 images refusé (422) ; identifiant de scène `../../etc/passwd` refusé (404) ; aucun média, poids, archive ni motif de secret parmi les fichiers suivis par Git (seules figures générées du dossier `paper/figures/`). Serveur arrêté ensuite.
`docker compose -f deploy/compose.yaml config` : syntaxe valide.

## Non vérifié
Construction et exécution des images Docker (démon non lancé) ; lancement sur machine vierge ; interface via `demo.ps1` dans un navigateur dans cette session (vérifiée en phase 05 avec le même couple API + `ng serve`) ; aucun déploiement public, aucune URL.
