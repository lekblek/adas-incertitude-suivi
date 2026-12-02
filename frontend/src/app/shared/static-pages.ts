import { Component } from '@angular/core';

@Component({
  selector: 'app-real-page',
  template: `
    <h2>Séquences réelles</h2>
    <div class="banner real" role="note">RÉEL — annotations de référence (aucune séquence chargée)</div>
    <p>
      Aucun jeu de données réel n'est disponible localement. Pour activer cette vue : télécharger KITTI Tracking
      (inscription et licence non commerciale sur le site du jeu), le placer dans <code>data/raw/kitti/</code>, puis
      exécuter <code>python -m adas_uncertainty.cli prepare-kitti --config configs/protocol/kitti.yaml</code>
      (phase 06, non réalisée à ce jour). Aucune image ni annotation de jeu tiers n'est redistribuée par cette application.
    </p>
  `,
  styles: `
    .banner.real {
      background: #e3f0ff;
      border: 1px solid #174a86;
      color: #0b2a4d;
      padding: 0.4rem 0.6rem;
      font-weight: 600;
    }
  `,
})
export class RealPage {}

@Component({
  selector: 'app-about-page',
  template: `
    <h2>Méthode et limites</h2>
    <p>
      Prototype de recherche. Les positions sont des <strong>centres de boîtes 2D dans l'image, en pixels</strong>, et
      les vitesses des vitesses <strong>apparentes en pixels par seconde</strong> : ce ne sont ni des distances ni des
      vitesses physiques de piétons, et l'ego-mouvement de la caméra n'est pas compensé.
    </p>
    <ul>
      <li>Trois filtres de Kalman partagent le même modèle de mouvement, Q, P0 et les mêmes observations ; seule la covariance de mesure R diffère (fixe, règle de confiance, réseau).</li>
      <li>Une détection absente donne une prédiction sans mise à jour : l'ellipse s'agrandit.</li>
      <li>L'ellipse 95 % est l'incertitude <em>du modèle</em> (bloc position de P⁺), pas une garantie de sécurité.</li>
      <li>Le mode « associations verrouillées » utilise la vérité terrain pour associer : c'est un oracle de diagnostic, pas un suivi opérationnel.</li>
      <li>Aucun résultat affiché ici ne constitue une validation ADAS ni une mesure de position du véhicule.</li>
    </ul>
    <p>Voir le protocole et les hypothèses dans la documentation du dépôt (docs/03, docs/10).</p>
  `,
})
export class AboutPage {}
