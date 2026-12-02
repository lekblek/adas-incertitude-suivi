# Parcours utilisateur et écrans Angular

## Chemin pédagogique

1. **Simuler** : sélectionner une graine, amplitude de bruit, régime hétéroscédastique, durée de trou et taux de détections absentes. Montrer en temps réel que les valeurs choisies ne sont pas une garantie statistique ; afficher le point vrai en simulation seulement, les observations, les trajectoires et ellipses.
2. **Comparer** : cocher fixe / confiance / appris, verrouiller mêmes observations et même graine, lire graphiques d'erreur image par frame, surface d'ellipse, couverture agrégée et avertissements. Différencier état prédit (pointillé) et mesuré (plein) ; infobulle `R_t` et `P+` en unités.
3. **Données réelles** : choisir une séquence KITTI locale autorisée, lecteur image par image avec index/temps, boîtes détectées et GT uniquement dans la vue d'évaluation, trajectoires côte à côte synchronisées et explication des limites de l'annotation.
4. **Résultats et export** : fiche du run, état d'exécution, configuration exacte, hashes, dénominateurs, IC, sous-groupes et téléchargement sans média tiers ; le bouton comparer signale si jeux ou détecteurs diffèrent et refuse une comparaison qualifiée d'« équitable ».

## Composition

Navigation explicite `Simulation` / `Séquences réelles` / `Runs` / `Méthode et limites`. Grand lecteur central avec commandes lecture, pause, vitesse, pas suivant/précédent et légende des couleurs accessible au clavier. Deux lecteurs synchronisés ou calques sélectionnables ; panneau paramètres à gauche, graphiques responsive en bas ; formats haute résolution exportés séparément par Python. Palette lisible, contrastes suffisants, labels textuels en plus des couleurs, état de chargement, erreurs de réseau, écran vide sans dataset, accès clavier aux curseurs ; sur mobile préférer panneaux empilés.

## Garde-fous de lecture

- Barre `SIMULATION — vérité terrain artificielle` et `RÉEL — annotations de référence` persistante ; ne jamais combiner courbes d'un même graphique sans origine, axe et unité.
- Sous de longues occlusions, afficher `prédiction sans mesure` et agrandissement de `P`, et indiquer lorsqu'un track a expiré.
- Si le modèle n'est pas entraîné, ne pas afficher de résultat appris factice : étiquette `modèle indisponible` avec scénario fixe accessible.
- Aucune mention « position véhicule » ou « ADAS validé ». Les trajectoires en pixels sont relatives à la caméra.

## Acceptation UX

Une personne peut reproduire le même scénario en rechargeant la page via identifiant de run ; les trois méthodes reçoivent le même hash d'observations ; le clavier permet pause et frame suivante ; chaque graphique précise quantité, dénominateur, niveau d'IC et provenance. Contrat 07 ; tests utiles 11 ; phases 05–06 dans 14.
