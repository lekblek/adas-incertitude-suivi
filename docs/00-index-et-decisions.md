# Index, décisions et traçabilité

| Fichier | Objet |
| --- | --- |
| 01 | Vision, périmètre et question |
| 02 | Publications et apport proposé |
| 03 | Hypothèses et règle de décision fixée avant les essais |
| 04–05 | Repères, Kalman et réseau de covariance |
| 06–08 | Architecture, API et expérience utilisateur |
| 09–10 | Jeux de données et protocole préenregistré |
| 11–12 | Reproductibilité, tests, limites et sécurité |
| 13–15 | Article, phases et coopération avec Claude Code |
| 16–17 | Registre d'hypothèses et bibliographie datée |

## Décisions prises le 2 décembre 2026, avant expériences

1. Le résultat principal porte sur la **localisation image 2D**, pas sur la distance à un véhicule. Cible : piéton. Boîtes KITTI Tracking ; test de cyclistes seulement en annexe exploratoire si effectif défendable.
2. Trois méthodes partagent le modèle de mouvement, le détecteur, la liste de détections, la configuration d'association et la règle d'initialisation. Une comparaison à appariements verrouillés sépare le gain d'estimation de l'effet d'association.
3. Le réseau apprend **deux variances de mesure diagonales** conditionnées par des métadonnées observables en ligne, et non un gain de Kalman complet. Les absences de mesure entraînent une simple prédiction.
4. Paramètre `Q`, hyperparamètres et seuils fixés sur entraînement/validation. Ensemble test scellé. Analyse par séquence et intervalles appariés ; simulations répétées, données réelles limitées.
5. Une application pédagogique et un article de résultats négatifs restent des livrables valables. Aucune exigence de « battre l'état de l'art » ni de temps réel de sûreté automobile.

## États documentaires

- `PROPOSÉ` : architecture, métriques, critères, seuils, fichiers et commandes de ce dossier.
- `VÉRIFIÉ DANS UNE SOURCE` : faits accompagnés des liens primaires en 17.
- `MESURÉ` : réservé aux sorties futures signées par une configuration, un commit et un jeu de données.

Changer un critère après avoir regardé le test exige une entrée datée au journal et qualifie l'analyse d'exploratoire. Se reporter au registre 16 pour les inconnues qui ne bloquent pas la conception.
