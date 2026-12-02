# Vérification des références (2026-12-02)
Chaque entrée est interrogée sur Crossref (DOI) ou l'API arXiv ; le fichier `references.bib` est généré à partir des métadonnées retournées, après contrôle automatique du premier auteur et d'un mot du titre. Une vérification automatique ne remplace pas la lecture : l'adéquation du contenu à la phrase citée est contrôlée séparément (`reviews/`).

| clé | identifiant | statut | métadonnées retournées | rôle |
| --- | --- | --- | --- | --- |
| bewley2016 | doi:10.1109/ICIP.2016.7533003 | VÉRIFIÉE | Bewley et al., 2016, « Simple online and realtime tracking » — évaluée (proceedings-article, 2016 IEEE International Conference on Image Processing (ICIP)) | suivi en ligne, Kalman (SORT) |
| wojke2017 | doi:10.1109/ICIP.2017.8296962 | VÉRIFIÉE | Wojke et al., 2017, « Simple online and realtime tracking with a deep association metric » — évaluée (proceedings-article, 2017 IEEE International Conference on Image Processing (ICIP)) | Deep SORT |
| revach2022 | doi:10.1109/TSP.2022.3158588 | VÉRIFIÉE | Revach et al., 2022, « KalmanNet: Neural Network Aided Kalman Filtering for Partially Known Dynamics » — évaluée (journal-article, IEEE Transactions on Signal Processing) | filtre de Kalman guidé par réseau |
| klein2022 | doi:10.1109/ICASSP43922.2022.9746732 | VÉRIFIÉE | Klein et al., 2022, « Uncertainty in Data-Driven Kalman Filtering for Partially Known State-Space Models » — évaluée (proceedings-article, ICASSP 2022 - 2022 IEEE International Conference on Acoustics, Speech and Signal Processing (ICASSP)) | incertitude du filtrage guidé par les données |
| ulreich2024 | doi:10.1109/SDF63218.2024.10773809 | VÉRIFIÉE | Ulreich et al., 2024, « Uncertainty Quantification for Adaptive Measurement Noise in Kalman Filter Based Object Tracking » — évaluée (proceedings-article, 2024 Sensor Data Fusion: Trends, Solutions, Applications (SDF)) | bruit de mesure adaptatif en suivi 3D |
| luiten2021 | doi:10.1007/s11263-020-01375-2 | VÉRIFIÉE | Luiten et al., 2021, « HOTA: A Higher Order Metric for Evaluating Multi-object Tracking » — évaluée (journal-article, International Journal of Computer Vision) | métrique HOTA |
| geiger2012 | doi:10.1109/CVPR.2012.6248074 | VÉRIFIÉE | Geiger et al., 2012, « Are we ready for autonomous driving? The KITTI vision benchmark suite » — évaluée (proceedings-article, 2012 IEEE Conference on Computer Vision and Pattern Recognition) | jeu KITTI |
| ren2017 | doi:10.1109/TPAMI.2016.2577031 | VÉRIFIÉE | Ren et al., 2017, « Faster R-CNN: Towards Real-Time Object Detection with Region Proposal Networks » — évaluée (journal-article, IEEE Transactions on Pattern Analysis and Machine Intelligence) | détecteur Faster R-CNN |
| lin2014 | doi:10.1007/978-3-319-10602-1_48 | VÉRIFIÉE | Lin et al., 2014, « Microsoft COCO: Common Objects in Context » — évaluée (book-chapter, Lecture Notes in Computer Science) | jeu COCO (pré-entraînement du détecteur) |
| kalman1960 | doi:10.1115/1.3662552 | VÉRIFIÉE | Kalman et al., 1960, « A New Approach to Linear Filtering and Prediction Problems » — évaluée (journal-article, Journal of Basic Engineering) | filtre de Kalman |
| kuhn1955 | doi:10.1002/nav.3800020109 | VÉRIFIÉE | Kuhn et al., 1955, « The Hungarian method for the assignment problem » — évaluée (journal-article, Naval Research Logistics Quarterly) | affectation hongroise |
| ristani2016 | doi:10.1007/978-3-319-48881-3_2 | VÉRIFIÉE | Ristani et al., 2016, « Performance Measures and a Data Set for Multi-target, Multi-camera Tracking » — évaluée (book-chapter, Lecture Notes in Computer Science) | IDF1 |
| bernardin2008 | doi:10.1155/2008/246309 | VÉRIFIÉE | Bernardin et al., 2008, « Evaluating Multiple Object Tracking Performance: The CLEAR MOT Metrics » — évaluée (journal-article, EURASIP Journal on Image and Video Processing) | CLEAR MOT |
| nix1994 | doi:10.1109/ICNN.1994.374138 | VÉRIFIÉE | Nix et al., 1994, « Estimating the mean and variance of the target probability distribution » — évaluée (proceedings-article, Proceedings of 1994 IEEE International Conference on Neural Networks (ICNN'94)) | réseau estimant moyenne et variance |
| mehra1970 | doi:10.1109/TAC.1970.1099422 | VÉRIFIÉE | Mehra et al., 1970, « On the identification of variances and adaptive Kalman filtering » — évaluée (journal-article, IEEE Transactions on Automatic Control) | estimation adaptative des bruits |
| gneiting2007 | doi:10.1198/016214506000001437 | VÉRIFIÉE | Gneiting et al., 2007, « Strictly Proper Scoring Rules, Prediction, and Estimation » — évaluée (journal-article, Journal of the American Statistical Association) | règles de score propres (NLL) |
| efron1979 | doi:10.1214/aos/1176344552 | VÉRIFIÉE | Efron et al., 1979, « Bootstrap Methods: Another Look at the Jackknife » — évaluée (journal-article, The Annals of Statistics) | bootstrap |
| dollar2012 | doi:10.1109/TPAMI.2011.155 | VÉRIFIÉE | Dollar et al., 2012, « Pedestrian Detection: An Evaluation of the State of the Art » — évaluée (journal-article, IEEE Transactions on Pattern Analysis and Machine Intelligence) | détection de piétons |
| kendall2017 | arxiv:1703.04977 | VÉRIFIÉE | Kendall et al., 2017, « What Uncertainties Do We Need in Bayesian Deep Learning for Computer Vision? » — prépublication arXiv | incertitude aléatoire apprise |
| guo2017 | arxiv:1706.04599 | VÉRIFIÉE | Guo et al., 2017, « On Calibration of Modern Neural Networks » — prépublication arXiv | calibration des réseaux |
| haarnoja2016 | arxiv:1605.07148 | VÉRIFIÉE | Haarnoja et al., 2016, « Backprop KF: Learning Discriminative Deterministic State Estimators » — prépublication arXiv | filtre de Kalman différentiable |
| kingma2015 | arxiv:1412.6980 | VÉRIFIÉE | Kingma et al., 2014, « Adam: A Method for Stochastic Optimization » — prépublication arXiv | optimiseur Adam |
| paszke2019 | arxiv:1912.01703 | VÉRIFIÉE | Paszke et al., 2019, « PyTorch: An Imperative Style, High-Performance Deep Learning Library » — prépublication arXiv | PyTorch |
| zhang2022 | arxiv:2110.06864 | VÉRIFIÉE | Zhang et al., 2021, « ByteTrack: Multi-Object Tracking by Associating Every Detection Box » — prépublication arXiv | ByteTrack |
| cao2023 | arxiv:2203.14360 | VÉRIFIÉE | Cao et al., 2022, « Observation-Centric SORT: Rethinking SORT for Robust Multi-Object Tracking » — prépublication arXiv | OC-SORT |
| weng2020 | arxiv:1907.03961 | VÉRIFIÉE | Weng et al., 2019, « 3D Multi-Object Tracking: A Baseline and New Evaluation Metrics » — prépublication arXiv | AB3DMOT (base Kalman 3D) |
| chiu2021 | arxiv:2001.05673 | VÉRIFIÉE | Chiu et al., 2020, « Probabilistic 3D Multi-Object Tracking for Autonomous Driving » — prépublication arXiv | suivi 3D probabiliste |

**27 / 27 entrées vérifiées.**

## Contrôle complémentaire des versions publiées (2 décembre 2026)
Requêtes Crossref par titre (sans identifiant personnel). **Confirmées par DOI** : ByteTrack (ECCV 2022), OC-SORT (CVPR 2023), AB3DMOT (IROS 2020), Chiu et al. (ICRA 2021 ; le titre publié diffère légèrement de la version arXiv). **Sans DOI Crossref, vérifiées sur les pages officielles des actes (2 déc. 2026)** : Backprop KF (NeurIPS 2016, papers.nips.cc), Kendall & Gal (NeurIPS 2017, papers.nips.cc), Guo et al. (ICML 2017, PMLR 70:1321-1330), PyTorch (NeurIPS 2019, papers.nips.cc). **Adam (ICLR 2015)** : seule source disponible = champ « comment » des auteurs sur arXiv (« Published as a conference paper at the 3rd International Conference for Learning Representations, San Diego, 2015 ») ; les pages ICLR/OpenReview n'ont pas pu être lues (404 / contrôle anti-robot) ; à confirmer à la main. Les références du manuscrit pointent vers les versions arXiv citées.

## Ajouts du 2 déc. 2026 (vérifiés Crossref : titre, auteurs, venue, pages, année concordent)
- `lin2017` — Lin et al., Feature Pyramid Networks for Object Detection, CVPR 2017, pp. 936–944, DOI 10.1109/CVPR.2017.106 — rôle : backbone FPN du détecteur.
- `he2016` — He et al., Deep Residual Learning for Image Recognition, CVPR 2016, pp. 770–778, DOI 10.1109/CVPR.2016.90 — rôle : ResNet-50 du détecteur.
