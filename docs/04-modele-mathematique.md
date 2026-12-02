# États, observation et filtre de Kalman

## Coordonnées et objets

- Repère image caméra gauche rectifiée KITTI : origine en haut à gauche, `u` à droite, `v` vers le bas ; coordonnées continues en **pixels**. Boîte `x1,y1,x2,y2`, bord droit/bas exclusif selon adaptateur documenté ; centre `u=(x1+x2)/2`, `v=(y1+y2)/2`.
- État d'un piéton `x_t=[u_t,v_t,du_t,dv_t]^T`, position en px et vitesse apparente en px/s. Observation disponible `z_t=[u_det,v_det]^T` en px. Identifiant persistant distinct du `detection_id`. `dt=(timestamp_t-timestamp_{t-1})/s`, strictement positif ; ne jamais supposer un débit fixe si horodatages disponibles. La boîte entière reste jointe pour affichage, score de suivi et appariement ; le filtre MVP ne lisse que son centre.
- `F(dt)=[[1,0,dt,0],[0,1,0,dt],[0,0,1,0],[0,0,0,1]]`, `H=[[1,0,0,0],[0,1,0,0]]`. Accélération blanche par axe : blocs `(q*dt^4/4,q*dt^3/2;q*dt^3/2,q*dt^2)` réordonnés en `[u,v,du,dv]`, `q` en px²/s⁴. `Q` identique entre comparateurs, réglé sur validation. Aucune compensation explicite de l'ego-mouvement ; écart au modèle attendu en virage.

## Étapes pédagogiques

Prédire `x- = F x+`, `P- = F P+ Fᵀ + Q`. Si une observation existe, innovation `y=z-Hx-`, variance `S=H P- Hᵀ + R_t`, gain `K=P- Hᵀ S^{-1}`, état `x+=x-+K y`. Calculer `K` via résolution Cholesky de `S`, jamais via inversion explicite. Mise à jour Joseph `P+=(I-KH)P-(I-KH)ᵀ + K R_t Kᵀ`, symétriser et vérifier la semi-définie positivité. Si observation absente, `x+=x-`, `P+=P-` ; ne pas produire de fausse mesure par interpolation future. Afficher ellipse 95 % issue du bloc 2×2 position de `P+` (`χ²_2=.95 ≈ 5.991`), avec étiquette « incertitude du modèle ».

Initialisation : première détection crée `[u,v,0,0]` avec `P0=diag(σu²,σv²,σdu²,σdv²)` réglé sur validation ; même `P0`, démarrage, cycle de vie et longueur maximum de trou pour tous. Si divergence, matrice non finie ou `dt` aberrant, retourner une erreur traçable, sans remplacement silencieux.

## Nature de l'incertitude

`R_t` (px²) : erreur de mesure conditionnelle, non mesure d'« importance morale » du piéton. `Q` : erreur de dynamique, mouvements imprévus et ego-mouvement ; `P` : incertitude de l'état filtré **selon le modèle** ; `S` : incertitude de l'innovation. Occlusion annotée dans KITTI est une étiquette d'évaluation, pas une variable disponible au filtre en production. Boîte GT imparfaite et visibilité partielle limitent la calibration mesurable. La covariance ne peut corriger à elle seule biais systématique, disparition prolongée ou mauvais appariement.
