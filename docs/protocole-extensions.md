# Protocole des extensions E1–E3 (figé avant exécution)

Date : 2 décembre 2026. Ce document est commité **avant** toute exécution des extensions. Il répond aux limites relevées par la revue interne (`publication/reviews/peer-review.md`). Les résultats des extensions **ne remplacent pas** les décisions H1/H2 scellées (qui restent « non soutenues ») ; ils sont rapportés comme analyses supplémentaires, étiquetées.

## E1 — Simulation avec plus de graines (réplication élargie de H2)
- Modèles, Q, P₀, σ, σ₀, g et seuil « dégradé » : **ceux du protocole scellé v1-sim** (aucun réglage, aucun réentraînement). Hash du config réglé et des points de contrôle vérifiés.
- Données : scénario `hetero` uniquement, **60 graines nouvelles 3001–3060**, disjointes de l'entraînement (1001–1012), de la validation (2001–2004) et du test scellé (11…71). Protocole : `configs/protocol/experiments_sim_ext_v1.yaml`.
- Unité d'analyse : la scène (graine). Appris = moyenne des 5 initialisations.
- Décision : règle H2 inchangée (gain ≥ 5 % face à la meilleure baseline, écart de couverture réduit d'au moins 2 pp, IC bootstrap appariés à 95 % excluant 0 face aux deux baselines, manques ≤ +2 pp), sur « toutes images » (primaire) ; « dégradé » en exploratoire.

## E2 — Test d'équivalence (TOST)
- Quantité : différence appariée par unité d = erreur(baseline) − erreur(appris), en px ; idem pour l'écart de couverture (pp).
- Marge d'équivalence fixée a priori : **±5 % de l'erreur moyenne de la baseline comparée** (miroir du seuil de gain de H2) pour l'erreur ; **±2 pp** pour l'écart de couverture.
- Test : deux tests t unilatéraux appariés (df = n − 1), α = 0,05 ; équivalence conclue si l'IC à 90 % de la moyenne de d est inclus dans ]−marge ; +marge[. Appliqué à E1 (n = 60), au test simulation scellé (n = 5) et à KITTI (n = 5, puissance attendue très faible : un résultat « non concluant » est un résultat valide).

## E3 — Correction du biais de boîte KITTI avant le test
- Biais estimé **uniquement sur les résidus d'entraînement** (détection − GT, moyenne par axe), appliqué identiquement aux trois méthodes en translatant chaque boîte détectée de −biais avant appariement.
- Réglages refaits sur la validation corrigée (mêmes grilles et critères que v1 : Q, σ, P₀, σ₀, g par NLL de validation), MLP réentraîné sur l'entraînement corrigé (5 initialisations, mêmes hyperparamètres), seuil « dégradé » = p25 des scores appariés de validation corrigée.
- Évaluation : validation (diagnostic) et test. **Le test KITTI a déjà été lu une fois** : cette lecture est une seconde passe, exploratoire, non pré-enregistrée comme confirmatoire ; elle ne modifie pas la décision H1 scellée. Même règle de décision, rapportée pour information.

## E4 — Documentation
Annexes : hyperparamètres complets (grilles, valeurs retenues, graines) lus depuis les journaux de réglage et configs ; pseudo-code du filtre et du pipeline.

## Garde-fous
Aucune graine du test scellé n'est réutilisée en E1. E1 et E3 n'altèrent ni `experiments_v1.yaml` ni `experiments_kitti_v1.yaml`. Les écarts éventuels seront consignés dans `publication/reviews/corrections.md`.
