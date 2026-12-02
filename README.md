# Suivi 2D sous incertitude pour une étude ADAS

**Statut : documentation de conception, 2 décembre 2026. Aucun résultat expérimental.** Ce dépôt est le cahier de travail d'une étude appliquée, d'une application Python/FastAPI + Angular et d'un article fondé exclusivement sur les expériences effectivement réalisées. Il ne décrit aucun système de conduite homologué.

**Question** : comment garder une estimation fiable de la position et du mouvement d'un usager quand les images ou les capteurs deviennent incertains ? Ici, « position » signifie **centre d'une boîte 2D dans l'image (pixels)**, et « mouvement » signifie **vitesse apparente dans l'image (pixels/seconde)**, sans prétendre mesurer une position routière en mètres.

**Essai central** : comparer, sur les mêmes observations, (A) un Kalman à bruit de mesure fixe, (B) un Kalman avec bruit modulé par une règle fondée sur la confiance, et (C) un Kalman dont deux variances de mesure sont prédites par un petit réseau. Les associations fixes servent à isoler l'estimation ; une seconde évaluation compare le suivi complet. Résultat positif, négatif ou indéterminé accepté.

## Parcours

1. Lire [l'index et les décisions](docs/00-index-et-decisions.md), [la question](docs/01-vision-et-question.md) et [les hypothèses](docs/03-hypotheses-et-criteres.md).
2. Lire [le modèle](docs/04-modele-mathematique.md), [la méthode](docs/05-methode-apprise.md), [les données](docs/09-donnees-et-licences.md) et [le protocole](docs/10-protocole-experimental.md).
3. Exécuter chaque étape de [la feuille de route](docs/14-feuille-de-route.md) avec [le guide Claude Code](docs/15-guide-claude-code.md), sans déclarer une phase terminée sans preuves.
4. Quand les calculs sont réalisés, remplir [le plan de l'article](docs/13-plan-article.md) à partir des sorties vérifiées.

## Préparation locale prévue

Windows PowerShell et Git Bash sont documentés dans la feuille de route. Les commandes de création et de vérification de l'application sont **prévisionnelles** : les répertoires `backend/`, `frontend/`, `configs/`, `data/`, `results/` et `paper/` n'existent pas encore. Ne pas interpréter les commandes proposées comme des tests déjà exécutés. Python, Node, Angular et PyTorch devront être figés après vérification de leur compatibilité sur la machine réelle. Les jeux de données et poids de modèles ne seront pas committés.

## Périmètre et utilisation

Simulation puis suivi caméra de piétons sur KITTI Tracking. Cyclistes exploratoires si annotations et effectifs suffisants ; nuScenes, 3D et caméra–radar hors de l'article initial. Utilisation locale de recherche seulement. Les jeux KITTI ont des restrictions non commerciales ; aucune image ni annotation de jeu tiers n'est redistribuée dans la démonstration. Voir [données et licences](docs/09-donnees-et-licences.md).

Les sources vérifiées et leurs dates figurent dans [la bibliographie](docs/17-bibliographie.md). Le journal de recherche commence à la première phase ; les preuves futures y seront consignées.
