# Architecture modulaire

```mermaid
flowchart TD
    S["Simulateur et vérité terrain"] --> O["Observations versionnées"]
    D["Images KITTI + détecteur figé"] --> O
    O --> T["Trackers : fixe, heuristique, appris"]
    T --> E["Évaluation et exports"]
    E --> A["API FastAPI"]
    A --> U["Interface Angular"]
```

Le simulateur produit aussi images synthétiques simples ou un canvas 2D, vérités terrain, mesures et indicateurs de régime. L'ingestion KITTI convertit les annotations sans les exposer aux trackers en évaluation. Une seule passe du détecteur produit un cache immuable de détections par séquence, modèle, seuil et résolution, hashé. Le moteur de suivi ne dépend d'aucune interface réseau ; l'API orchestre des expériences et lit des résultats, sans contenir la logique scientifique. Le calcul des métriques lit les prédictions et GT seulement **après** l'exécution.

```mermaid
sequenceDiagram
    participant UI as Angular
    participant API as FastAPI
    participant RUN as Exécuteur local
    participant FS as Résultats
    UI->>API: POST /api/v1/experiments
    API->>RUN: Configuration validée + identifiant
    RUN->>FS: Manifeste, prédictions, métriques
    UI->>API: GET /api/v1/experiments/{id}
    API-->>UI: État, artefacts et graphiques
```

## Répertoires **à créer lors des phases**, absents de la présente livraison

```text
backend/src/adas_uncertainty/{sim,data,detector,tracking,learning,evaluation,api,export}/
backend/tests/  frontend/src/app/{scenes,player,experiments,results,shared}/
configs/{simulation,tracking,training,protocol}/
data/{raw,interim,processed}/  results/runs/  paper/{figures,tables}/
```

Contrats entre modules : `SceneManifest`, `Frame`, `Observation`, `TrackState`, `ExperimentConfig`, `RunManifest`. Backend Python typé ; Pydantic aux frontières d'API et stockage ; tableaux numériques internes pour filtres. Stockage MVP fichiers locaux JSON/JSONL/PNG/CSV sous `results/runs/<id>` et cache d'observations hashé ; pas de base de données obligatoire. Un exécuteur local limité à une expérience à la fois avec états `queued/running/succeeded/failed`, écriture atomique et reprise idempotente. Un serveur exposé publiquement demanderait authentification, quotas, contrôle d'accès et stockage adapté, hors MVP.

Traitement vidéo : offline local d'abord ; lecture frame par frame et file bornée, pas de charge GPU depuis la requête HTTP. API ne sert les images KITTI que depuis disque local autorisé, sans endpoint d'upload arbitraire. Pas de téléchargement automatique des jeux. Configuration validée côté API, la copie canonique est persistée avant exécution. Une commande CLI pure sert de référence pour reproduire un run sans Angular.
