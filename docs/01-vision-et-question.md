# Vision et question

## Problème

Une caméra fournit des boîtes qui se décalent, disparaissent ou deviennent ambiguës : flou, faible lumière, occlusion, faux positif, changement de taille. Un filtre qui fait confiance à toutes les boîtes de façon identique peut dériver ; un filtre qui réduit trop la confiance peut retarder la trajectoire. Une trajectoire lisse n'est pas une preuve de précision ni de bonne calibration.

**Question opérationnelle** : à boîtes d'entrée identiques, l'estimation filtrée du centre 2D et de la vitesse apparente devient-elle plus exacte et mieux calibrée lorsque la covariance de mesure varie avec les indices de qualité accessibles au moment de la détection ?

## Livrables vérifiables

- Simulateur reproductible : états vrais, détections bruitées, manques, dégradations, identités et graines.
- Trois filtres comparables, et si possible comparaison du suivi multiobjet avec association commune.
- Interface Angular : vidéo/simulation, trajectoires et incertitudes, scénarios, graphiques et exports.
- Expériences sur scènes réelles selon un manifeste de séparation gelé ; statistiques par séquence et documentation d'échecs.
- Article pouvant conclure à un effet positif, nul, défavorable ou impossible à distinguer.

## Hors périmètre de l'étude initiale

La profondeur 3D, la prédiction de collision, les décisions de freinage, la fusion caméra–radar, les garanties de sûreté, les cyclistes comme cible confirmatoire, la généralisation géographique et le déploiement sur route. Les boîtes 2D subissent l'ego-mouvement : une vitesse image n'est pas une vitesse physique de piéton. L'interface ne doit pas afficher de distance en mètres ni de niveau de sécurité véhicule.

## Critère de succès du projet

Application manipulable, protocole exécutable, journal de preuves, export déterministe et article honnête. Une hypothèse rejetée avec analyse reproductible remplit l'objectif scientifique. Voir 03, 10 et 13.
