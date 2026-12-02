# Registre des hypothèses et décisions ouvertes

Chaque entrée est datée au 2 décembre 2026 ; modifier avec date et motif dans `journal-recherche.md`, jamais réécrire silencieusement un critère après test.

| ID | Hypothèse de travail | Risque / résolution prévue |
| --- | --- | --- |
| A01 | Développement Windows local ; Python et Node compatibles disponibles | Phase 00 vérifie versions, processeur, stockage, CUDA éventuel ; figer lockfiles |
| A02 | KITTI Tracking piéton suffisamment représenté dans 5 séquences test | Avant test, auditer uniquement métadonnées autorisées ; si insuffisant, conclusion H1 insuffisante selon 03 |
| A03 | Un détecteur pré-entraîné fournit scores de confiance et boîtes exploitées par les trois méthodes | Phase 03 journalise poids/licence/source/contamination ; si non, adapter le protocole avant test |
| A04 | Au moins deux séquences train suffisent pour débuter localement | Sous-ensemble sert au développement, jamais aux conclusions finales |
| A05 | Pas d'horodatages exploitables sur certaines séquences | Phase 03 documente cadence et `dt` de remplacement, identiques pour toutes les méthodes |
| A06 | La qualité de crop en ligne est calculable sans GT | Phase 07 vérifie disponibilité et absence de fuite ; ablation si indice non fiable |
| A07 | Les 5 séquences de test peuvent donner un IC informatif | Afficher les valeurs individuelles et analyse de sensibilité ; ne pas élargir le test après lecture |
| A08 | Les conditions de licence de la démonstration seront acceptables | Phase 12 limite la démo aux simulations originales si autre média non autorisé |
| A09 | Les seuils 5 %, 2 points et 30 trajectoires sont des conventions de protocole | Justifier avant expérience, donner effets continus et IC, ne pas les présenter comme standard ADAS |
| A10 | L'erreur de centre GT reflète suffisamment l'objectif de localisation image | Examiner biais d'annotation, occlusions et qualité de boîte dans discussion ; pas de conclusion 3D |
| A11 | Un score confiance inférieur à un seuil choisi sur validation est un proxy de dégradation utilisable | Si absent, scénario réel uniquement sur étiquette d'occlusion ; amendement pré-test |

**Décisions reportées, non bloquantes** : versions précises de logiciels et poids de détecteur, machine GPU, nombre réel d'annotations utilisables, nom de revue/conférence, hébergement. Leur choix se fait avant les étapes dépendantes avec preuve et journal, conformément à 11 et 14.
