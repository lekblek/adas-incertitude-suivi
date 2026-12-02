# Suivi 2D sous incertitude (ADAS)

Étude appliquée et application Python/FastAPI + Angular : comment garder une estimation fiable de la position et du mouvement d'un piéton quand les observations deviennent incertaines ? « Position » = centre d'une boîte 2D dans l'image (pixels) ; « mouvement » = vitesse apparente (pixels/seconde). Aucun système de conduite homologué n'est décrit.

**Comparaison centrale** sur les mêmes observations : (A) Kalman à bruit de mesure fixe, (B) Kalman à bruit modulé par la confiance du détecteur, (C) Kalman dont deux variances de mesure sont prédites par un petit réseau. Un résultat positif, négatif ou indéterminé est accepté.

## Contenu
- `backend/` : simulateur, filtres de Kalman, réseau de covariance, évaluation, API FastAPI, tests.
- `frontend/` : interface Angular.
- `configs/` : scénarios de simulation, protocole, suivi.
- `deploy/` : démo locale et compose.
- `docs/` : modèle, méthode, architecture, API, données et licences, protocole, reproductibilité, limites.

## Démarrage
Installation, lancement et reproduction : [docs/replication.md](docs/replication.md). Démo locale : [docs/demo.md](docs/demo.md).

## Données et licences
Les jeux de données et les poids ne sont pas versionnés. KITTI est sous licence CC BY-NC-SA 3.0 (usage non commercial) : voir [docs/09-donnees-et-licences.md](docs/09-donnees-et-licences.md). Utilisation locale de recherche seulement.
