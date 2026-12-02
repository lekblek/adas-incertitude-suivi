# Preuve phase 05 — interface Angular (simulation, comparaison, runs)

Statut : **terminée pour la simulation, les runs et les pages de méthode** ; la vue « Séquences réelles » n'est qu'un écran vide expliqué (KITTI absent, phase 06 non réalisée). Aucune simulation n'est calculée dans Angular : tout vient de l'API.

Versions : Angular CLI 22.3.0 (`@angular/*` 22.3.x), TypeScript 6.0, Vitest 5.1 via `ng test`, Node 24.22.3, npm 11.19.1. Application créée par `npx @angular/cli new frontend --ai-config=claude-code --style=css --routing --ssr=false --skip-git` (dossier inexistant au départ).

Fichiers : `frontend/src/app/{core,player,results,scenes,shared}` — `ApiService` (HTTP + messages d'erreur 0/409/422), vue SVG de la scène (détections, point vrai artificiel, ellipses 95 %, plein = mesuré / pointillé = prédiction, infobulle R_t et P⁺ en px²), lecteur (lecture/pause, vitesse, pas à pas, curseur, clavier : Espace, ←, →, Début, Fin), deux graphiques par frame (erreur px, surface d'ellipse px² ; axes, unités, légende textuelle), tableau de métriques avec dénominateurs, liste/fiche des runs (manifeste, hashes, exports sans média tiers), pages « Séquences réelles » (vide) et « Méthode et limites ». Bandeau persistant `SIMULATION — vérité terrain artificielle`. Route `/simulation/:runId` : le rechargement rouvre le même run.

Ajouts API pour l'UI (testés) : `GET /api/v1/experiments` (liste) et `GET /api/v1/experiments/{id}/ground-truth` (vérité terrain artificielle des runs simulés uniquement). L'API utilise désormais les réglages figés `configs/tracking/tuned_v1.yaml`.

## Commandes et sorties réelles
```
cd frontend; npm test -- --watch=false   -> 3 fichiers, 9 tests passés
cd frontend; npm run build               -> Application bundle generation complete (main 263 kB, chunks paresseux par page)
python -m pytest backend/tests -q        -> 51 passed
python -m ruff check backend             -> All checks passed!
```
Vérification dans le navigateur intégré (API réelle + `ng serve`) : run avec R fixe + confiance + appris, 100 frames : page chargée, 3 courbes, tableau de métriques avec dénominateurs ; ArrowRight ×25 → « frame 25 / 99 — t = 2.5 s » ; rechargement de `/simulation/<run_id>` → même run ; l'identifiant est affiché. Les trois méthodes reçoivent les mêmes observations (mêmes hash côté moteur).

## Limites
Audit axe/WCAG automatisé non exécuté (contraste et libellés soignés à la main, non mesurés). Pas de lecteur deux-panneaux synchronisé ni de vue réelle. Les paramètres du formulaire se réinitialisent après création d'un run (le run, lui, se recharge par son identifiant). Les graphiques sont des SVG maison (pas de bibliothèque).
