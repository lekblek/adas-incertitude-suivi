# Revue interne simulée (agents) — NON une évaluation par les pairs externe

Trois relecteurs indépendants (sous-agents, rôles : méthodologie/statistiques ; bibliographie/intégrité ; langue/mise en page) ont lu les PDF finaux (texte extrait + images de pages) et recoupé les exports. Aucun n'a modifié de fichier. Rôles non instanciés séparément : expert du domaine (couvert par la méthodologie), rédacteur FR/EN (couverts par le relecteur de langue), principal chercheur (l'auteur humain, à venir).

## Méthodologie et statistiques (synthèse)
- Les chiffres principaux concordent avec les exports (tableaux 2 et 3 recalculés).
- **Grave :** le signe du résultat KITTI dépend d'une séquence (0010, 13 images dégradées, 2 trajectoires). Sans elle, l'appris est meilleur de 0,11 px (vs fixe) et 0,41 px (vs confiance). -> **corrigé** : paragraphe §6.3, résumé, §7 nuancés.
- Légende du tableau 3 : 3,7 px concernait toutes les images (dégradé : 2,7 px). -> **corrigé**.
- Q choisi sur la NLL, critère de résultat = erreur ; en simulation l'erreur de validation favoriserait Q = 300 ; grille étendue deux fois en simulation et pas sur KITTI ; Q très élevé atténue l'effet de R. -> **déclaré** en limites (§10) ; non réanalysé (nécessiterait un nouveau protocole, risque d'ajustement sur le test).
- Bootstrap percentile sur n = 5 : intervalle borné par l'étendue des données. -> signalé ; test de permutation exact déjà fourni.
- Sous-ensemble « dégradé » de H1 = toutes les trajectoires de test ; critère de manques vide par construction. -> signalés (§10).
- Ablations KITTI non rapportées (la variance constante bat toutes les baselines : 6,84 px). -> **ajouté**.
- Non fait : plus de graines en simulation, équivalence (TOST), correction de biais par moyenne d'entraînement avant test, validation croisée par séquence. Recommandé comme nouvelle étude pré-enregistrée.
- Confiance KITTI : la config scellée (σ0 = 4, g = 1, choisie sur NLL du filtre) diffère de la re-calibration de l'analyse de sensibilité (grille plus grossière, (6 ; 0) à Q = 30 000). À reconcilier par l'auteur (non vérifié ici).
- Simulation H3 (n = 45) omise du texte : à ajouter.

## Bibliographie et intégrité (synthèse)
- Backprop KF apprend déjà des covariances d'observation à partir d'images : antécédent direct. -> **corrigé** (§2, §9).
- « Idée ancienne » (R dépendant de la détection) : citation [Dollár 2012] ajoutée pour la variabilité de qualité ; l'antériorité de l'idée reste non sourcée précisément. À préciser.
- Étiquettes « prépublication » erronées pour 9 références publiées ensuite (ByteTrack, OC-SORT, AB3DMOT, Chiu, Backprop KF, Adam, Kendall & Gal, Guo, PyTorch). -> **corrigé dans le .bib** (venue indiquée de mémoire, non vérifiée par DOI : à confirmer).
- Surinterprétations : « biais de convention », « dominée par la structure du biais », « la règle de score capte l'essentiel ». -> **reformulées comme hypothèses non testées**.
- « Chaque test lu une fois » -> **qualifié**. « Pré-enregistré » : journal daté + commit, pas de registre public (déclaré).
- Équivalence FR/EN : résumés désormais repris de la source de l'autre langue, avec ses valeurs.
- Non fait : FPN/ResNet non cités ; Kuleshov 2018 pour la calibration en régression ; vérification du contenu réel d'Ulreich 2024 (qualifié d'« apparenté »).

## Langue et mise en page (synthèse)
- Décimales mélangées entre résumés -> **corrigé**. « pré-enregistré » harmonisé. « baisse de +0,006 » -> « réduction d'erreur (positive = appris meilleur) ». « pas 10⁻³ » -> « taux d'apprentissage ». Faute « Yonina. C. » -> corrigée.
- Mise en page : légende de la figure 2 séparée, titre orphelin « Permutation exacte », colonnes de tableaux -> **corrigés** (liens de pagination, phrase d'introduction).
- Non fait : espaces insécables avant ; : ? ! (à vérifier dans le DOCX), annexes hyperparamètres/grilles complètes, pseudo-code, tableau comparatif des travaux, table de notation, aération du §6.1.
