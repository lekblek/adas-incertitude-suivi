# Reproductibilité et stratégie de vérification

## Manifeste de chaque exécution

Enregistrer `git_sha`, fichiers `pyproject.toml`/lock et `package-lock.json`, version Python/Node/Angular/FastAPI/PyTorch/Numpy/OpenCV, OS, GPU/CUDA ou CPU, détecteur/poids/source/licence, hash des données et des détections, schéma des caractéristiques, split/scénario/graine, arguments complets, UTC, temps mur et pic mémoire. Choisir versions **compatibles et stables au moment de l'implémentation**, puis figer les versions directes et transitives ; ne pas recopier de numéros non vérifiés. CPU-only reste viable pour simulateur et filtres ; charge d'entraînement/détection estimée avant engagement. Seeds Python/NumPy/PyTorch et dataloader ; activer déterminisme si supporté, lister opérations GPU non déterministes et tolérances plutôt que promettre l'identité bit à bit.

Lancer par CLI depuis config versionnée, jamais à partir d'un état Angular non sauvegardé. `results/runs/<run_id>/` contient config canonique, traces, prédictions, métriques, splits et figures générées ; `run_id` réfère à hashes, pas seulement un horodatage. Conserver `data/raw` et secrets hors Git ; publier manifestes, instructions d'accès autorisé et scripts régénérateurs. `docs/journal-recherche.md` créé en phase 00, avec entrée datée par décision, succès, échec, révision du protocole et coût matériel. `docs/preuve-phases/` conserve commandes, sorties pertinentes et hashes, sans données protégées.

## Tests ciblés et critères

| Composant | Test significatif | Condition de réussite |
| --- | --- | --- |
| Simulateur | même seed → mêmes octets de mesures ; ablation d'occlusion masque uniquement les frames ciblées | GT et mesures distinctes ; jamais de fuite du paramètre caché |
| Kalman | cas linéaire calculable manuellement ; `dt` variable ; cinq prédictions sans mesure | matrices symétriques finies et PSD, `P` grandit dans les trous ; test de Joseph avec petits bruits |
| MLP / covariance | sorties extrêmes et entrées hors distribution ; gradients finis | `R` SPD bornée, `S` résoluble ; mesure absente ne sollicite pas MLP |
| Ingestion / split | vérification de séquences disjointes, bornes et transformation des boîtes, `DontCare` | 12/4/5 ; aucun ID de test dans train/validation ; checksum stable |
| Détecteur/cache | comparer SHA-256 des détections transmises aux trois méthodes | égalité stricte des entrées au suivi |
| Évaluation | scène jouet avec couverture connue, ID switch, trajectoire manquante et pénalité | valeurs attendues, dénominateurs et erreur sur `P` invalide |
| API | contrat OpenAPI, 422/404/409, run idempotent, traversée de chemins | sortie bornée, pas de GT caché ou fichier arbitraire |
| Angular | tâche clavier lecture/pause, chargement, erreur, mode réel/simulé | axes/unités et provenance visibles, comparaison synchronisée |
| Export | CLI et API du même run | mêmes hashes, métriques et figures régénérables |

Commandes cibles après phase 00 (elles ne fonctionnent pas encore dans la présente archive) : PowerShell `python -m pytest backend/tests -q`, `python -m ruff check backend`, `cd frontend; npm ci; npm test -- --watch=false; npm run build`; Git Bash `python -m pytest backend/tests -q` et `(cd frontend && npm ci && npm run build)`. Pour expériences, `python -m adas_uncertainty.cli run --config configs/protocol/<nom>.yaml` sera créé en phase 02 et stabilisé en phase 09. Les tests statistiques se font sur données synthétiques dont les réponses sont calculables, pas en réaffirmant les formules d'implémentation.
