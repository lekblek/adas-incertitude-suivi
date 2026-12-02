# Guide de collaboration avec Claude Code

## Ordre de lecture au début de **chaque** phase

`README.md` → `docs/00-index-et-decisions.md` → `docs/03-hypotheses-et-criteres.md` → `docs/10-protocole-experimental.md` → `docs/14-feuille-de-route.md` (phase courante et dépendances) → `docs/16-registre-hypotheses.md` → document spécialisé de la phase → dernières entrées de `docs/journal-recherche.md` → `AGENTS.md` s'il existe. Vérifier l'état réel du dépôt ; la présence de documentation n'atteste pas la réalisation d'une phase. Ne jamais annoncer un entraînement, un test ou un article achevés sans sortie observable.

## Règles de travail

Une seule phase à la fois ; annoncer plan et critères avant modifications, puis implémenter en petites étapes explicables à l'utilisateur. Conventions : Python typé, modules découplés, tests de propriété ou cas analytiques pour mathématiques, DTO validés FastAPI, typage Angular strict, chemins Windows compatibles, `.env` et données hors Git. Garder `Q`, split, détections et protocole communs ; journaliser toute variation avant exécution test. Aucune « amélioration » clandestine des seuils après regard sur test ; rapporter échecs. Les commandes de vérification et leur sortie réelle vont dans `docs/preuve-phases/phase-XX.md` ; si elles échouent, documenter cause et rester dans la phase.

À la fin : présenter fichiers touchés, décisions, commandes exécutées sur PowerShell/Git Bash, sorties et métriques **réelles**, test échoué/résolu ou blocage, hashes Git/artefacts, risques restants, entrée journal, critère de sortie atteint/non atteint et phase suivante seulement comme proposition. Ne pas fabriquer de sorties ni de captures. Poser une question seulement si une donnée véritablement inaccessible bloque la phase (chemin d'un dataset, licence, machine, etc.).

## Modèle de prompt à copier au début d'une phase

```text
Tu es Claude Code dans ce dépôt. Réalise UNIQUEMENT la phase [XX — TITRE] de docs/14-feuille-de-route.md.

Lis d'abord README.md, AGENTS.md s'il existe, docs/00-index-et-decisions.md,
docs/03-hypotheses-et-criteres.md, docs/10-protocole-experimental.md,
docs/14-feuille-de-route.md, docs/16-registre-hypotheses.md,
docs/journal-recherche.md, ainsi que les documents propres à cette phase.
Inspecte les fichiers et l'état du dépôt. Ne suppose pas que les phases antérieures
sont validées sans preuves enregistrées.

1. Présente-moi le plan concret de la phase : fichiers, dépendances, commandes
   PowerShell et Git Bash, tests utiles, critères de sortie et risques.
2. Implémente la phase pas à pas ; explique les choix scientifiques et techniques.
   Ne modifie pas rétrospectivement les critères ni le split après accès au test.
   Conserve les mêmes observations et paramètres communs pour les comparaisons.
3. Exécute réellement tests et commandes applicables ; enregistre leurs sorties,
   hashes, versions et limitations dans docs/preuve-phases/phase-XX.md.
4. Mets à jour docs/journal-recherche.md avec date, décision, preuves, anomalies
   et éventuel amendement clairement marqué pré-test/post-test.
5. Termine par bilan : changements, commandes avec statut, artefacts vérifiables,
   critères atteints ou non, ce que je dois vérifier, et suite logique.

Contexte : Windows local, PowerShell et Git Bash, backend Python/FastAPI/PyTorch,
frontend Angular. L'application est un prototype de recherche en image 2D et
l'article ne doit contenir aucun résultat non mesuré. Arrête-toi après cette phase.
```

## Conseils de phase

Pour 00, vérifier environnement avant de figer les versions. Pour 06, montrer le manifeste des séquences et son hash avant ouverture des résultats. Pour 08, demander explicitement la confirmation que le protocole est scellé dans Git **sans bloquer le travail préalable déjà autorisé** ; cette confirmation fait partie du contrôle du chercheur avant test final et doit être enregistrée. Pour 10–11, remonter chaque nombre de l'article à un export daté. Toujours signaler que l'article peut être positif, négatif ou inconclusif.
