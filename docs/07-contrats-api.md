# Contrats de données et API v1 (spécification proposée)

Les noms ci-dessous sont la cible de l'implémentation, pas une API déjà active. Tous les identifiants sont des chaînes opaques ; temps UTC ISO 8601 et `timestamp_s` relatif monotone ; valeurs numériques finies. Géométrie image en pixels, `P` 4×4 en unités mixtes de l'état, `R` 2×2 en px². Les transformations de résolution et leurs matrices doivent être enregistrées ; aucune covariance sans repère.

| Objet | Champs minimaux | Invariants |
| --- | --- | --- |
| `Scene` | `scene_id`, `origin: simulated|kitti`, `split`, `width_px`, `height_px`, `frames`, `fps_or_timestamps`, `license_tag` | Pas de vérité terrain de test dans réponses d'entrée |
| `Frame` | `frame_id`, `index`, `timestamp_s`, `image_ref?` | index unique, horodatage croissant |
| `Observation` | `detection_id`, `frame_id`, `class`, `bbox_xyxy_px`, `score`, `feature_schema`, `features` | score [0,1], boîte dans image, observations manquantes = liste vide |
| `TrackState` | `track_id`, `frame_id`, `xy_px`, `velocity_px_s`, `covariance_4x4`, `measurement_covariance_2x2?`, `mode: predict|update`, `bbox_for_display?` | `P` symétrique, `R` déf. positive si update |
| `ExperimentConfig` | `origin`, `scene_ids`, `methods[]`, `seed`, `scenario`, `detector_manifest_id`, `association_mode`, `protocol_version` | `test` interdit hors commande scellée ; méthodes partagent cache |
| `RunManifest` | `run_id`, `config_hash`, `git_sha`, `dataset_hash`, `detector_hash`, `created_at`, `status`, `versions`, `hardware`, `warnings` | hash d'une configuration sérialisée canonique |
| `Metrics` | `run_id`, `scene_id`, `method`, `subset`, `n_tracks`, `n_frames`, `mean_l2_px`, `rmse_px`, `coverage95`, `coverage_gap_pp`, `nll?`, `hota?`, `idf1?`, `id_switches?` | dénominateurs et traitement des manques explicités en 10 |

Exemple de configuration simulée (illustration de contrat, **aucun résultat**) :

```json
{"origin":"simulated","scene_ids":["sim-001"],"methods":["fixed","confidence","learned"],"seed":42,"scenario":{"dropout_rate":0.2,"noise_sigma_px":6,"occlusion_frames":[15,20]},"detector_manifest_id":null,"association_mode":"locked","protocol_version":"v1"}
```

## Endpoints prévus

| Méthode et chemin | Entrée → sortie | Erreurs et précautions |
| --- | --- | --- |
| `GET /api/v1/health` | vide → version et état | aucune donnée privée |
| `GET /api/v1/scenes?origin=&split=` | filtres → résumé paginé | scènes locales disponibles uniquement ; test verrouillé |
| `GET /api/v1/scenes/{id}/frames?cursor=` | scène → frames paginées | images sous autorisation locale, pas de chemins arbitraires |
| `GET /api/v1/scenes/{id}/observations?cursor=` | scène → détections figées | GT jamais incluse dans entrée tracker |
| `POST /api/v1/experiments` | config → `202 {run_id,status}` | 422 schéma/paramètres, 409 config incompatible, 429 run déjà actif |
| `GET /api/v1/experiments/{id}` | id → manifeste, statut, erreurs | 404 inconnu |
| `GET /api/v1/experiments/{id}/tracks?method=&cursor=` | id → états/ellipses paginés | 409 si incomplet |
| `GET /api/v1/experiments/{id}/metrics` | id → métriques et dénominateurs | 409 si calcul non achevé |
| `GET /api/v1/experiments/{id}/export?format=json|csv` | id → archive bornée et manifeste | pas de média tiers redistribué |

Les fichiers exportés incluent `manifest.json`, `config.json`, `tracks.jsonl`, `metrics.csv`, `warnings.json`, hashes et `README-results.md` ; figures facultatives. L'export public exclut images et annotations KITTI, chemins privés, poids et données personnelles. `OpenAPI` généré depuis FastAPI, snapshot validé ; Angular utilise des types générés ou des DTO alignés sur le schéma. Définir des cas d'erreurs exemplaires et pagination stable avant UI.
