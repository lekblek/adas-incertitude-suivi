import { Component, computed, input } from '@angular/core';
import { ellipseTransform } from '../core/geometry';
import { GroundTruth, METHOD_LABEL, Method, TrackState } from '../core/models';

export const METHOD_COLOR: Record<Method, string> = {
  fixed: '#1f5fa8',
  confidence: '#a04a00',
  learned: '#1b7a3d',
};

/**
 * Vue image (repère caméra : u vers la droite, v vers le bas, en pixels).
 * Plein = mise à jour avec mesure ; pointillé / cercle creux = prédiction sans mesure.
 */
@Component({
  selector: 'app-scene-viewer',
  template: `
    <svg
      role="img"
      [attr.aria-label]="'Scène ' + gt().scene_id + ', frame ' + frame() + ' ; unités : pixels image'"
      [attr.viewBox]="viewBox()"
      preserveAspectRatio="xMidYMid meet"
    >
      <rect [attr.width]="gt().width_px" [attr.height]="gt().height_px" fill="#f4f4f2" stroke="#555" stroke-width="2" />
      @for (obs of observations(); track obs.detection_id) {
        <rect
          [attr.x]="obs.bbox_xyxy_px[0]"
          [attr.y]="obs.bbox_xyxy_px[1]"
          [attr.width]="obs.bbox_xyxy_px[2] - obs.bbox_xyxy_px[0]"
          [attr.height]="obs.bbox_xyxy_px[3] - obs.bbox_xyxy_px[1]"
          fill="none"
          stroke="#666"
          stroke-width="1"
        >
          <title>Détection {{ obs.detection_id }} ; score {{ obs.score.toFixed(2) }}</title>
        </rect>
      }
      @for (p of gtPoints(); track p.ped) {
        <g>
          <circle [attr.cx]="p.x" [attr.cy]="p.y" r="4" fill="#000" />
          <title>Vérité terrain ARTIFICIELLE, piéton {{ p.ped }}{{ p.occluded ? ' (occulté)' : '' }}</title>
        </g>
      }
      @for (t of current(); track t.method + t.track_id) {
        <g [attr.transform]="transform(t)">
          <ellipse
            [attr.rx]="t.ellipse95.semi_major_px"
            [attr.ry]="t.ellipse95.semi_minor_px"
            fill="none"
            [attr.stroke]="color(t.method)"
            stroke-width="1.5"
            [attr.stroke-dasharray]="t.mode === 'update' ? null : '6 4'"
          />
        </g>
        <circle
          [attr.cx]="t.xy_px[0]"
          [attr.cy]="t.xy_px[1]"
          r="3.5"
          [attr.fill]="t.mode === 'update' ? color(t.method) : '#fff'"
          [attr.stroke]="color(t.method)"
          stroke-width="1.5"
        >
          <title>{{ tip(t) }}</title>
        </circle>
      }
    </svg>
  `,
  styles: `
    svg {
      width: 100%;
      height: auto;
      display: block;
      background: #fff;
    }
  `,
})
export class SceneViewer {
  readonly gt = input.required<GroundTruth>();
  readonly tracks = input.required<TrackState[]>();
  readonly frame = input.required<number>();
  readonly visible = input.required<Method[]>();

  /** Cadrage automatique sur l'étendue des trajectoires (le repère reste celui de l'image, en px). */
  protected readonly viewBox = computed(() => {
    const g = this.gt();
    const pts = g.centers_px.flat();
    if (!pts.length) return `0 0 ${g.width_px} ${g.height_px}`;
    const pad = 70;
    const xs = pts.map((p) => p[0]);
    const ys = pts.map((p) => p[1]);
    let x0 = Math.max(0, Math.min(...xs) - pad);
    let y0 = Math.max(0, Math.min(...ys) - pad);
    let x1 = Math.min(g.width_px, Math.max(...xs) + pad);
    let y1 = Math.min(g.height_px, Math.max(...ys) + pad);
    const minW = 300;
    if (x1 - x0 < minW) {
      const c = (x0 + x1) / 2;
      x0 = c - minW / 2;
      x1 = c + minW / 2;
    }
    const minH = 0.4 * (x1 - x0);
    if (y1 - y0 < minH) {
      const c = (y0 + y1) / 2;
      y0 = c - minH / 2;
      y1 = c + minH / 2;
    }
    return `${x0} ${y0} ${x1 - x0} ${y1 - y0}`;
  });

  protected readonly observations = computed(() => this.gt().observations[this.frame()] ?? []);

  protected readonly gtPoints = computed(() =>
    this.gt().centers_px.map((c, ped) => ({
      ped,
      x: c[this.frame()]?.[0] ?? 0,
      y: c[this.frame()]?.[1] ?? 0,
      occluded: this.gt().occluded[ped]?.[this.frame()] ?? false,
    })),
  );

  protected readonly current = computed(() =>
    this.tracks().filter((t) => t.frame_index === this.frame() && this.visible().includes(t.method)),
  );

  protected tip(t: TrackState): string {
    const state = t.mode === 'update' ? 'mesuré' : t.mode === 'init' ? 'initialisation' : 'prédiction sans mesure';
    const r = t.measurement_covariance_2x2;
    const rText = r ? `; R = diag(${r[0][0].toFixed(1)}, ${r[1][1].toFixed(1)}) px²` : '';
    const e = t.ellipse95;
    return (
      `${METHOD_LABEL[t.method]} — piste ${t.track_id} — ${state} ; ellipse 95 % : ` +
      `${e.semi_major_px.toFixed(1)} × ${e.semi_minor_px.toFixed(1)} px (incertitude du modèle) ${rText} ; ` +
      `P+ position = diag(${t.covariance_4x4[0][0].toFixed(1)}, ${t.covariance_4x4[1][1].toFixed(1)}) px²`
    );
  }

  protected transform(t: TrackState): string {
    return ellipseTransform(t);
  }
  protected color(m: Method): string {
    return METHOD_COLOR[m];
  }
  protected label(m: Method): string {
    return METHOD_LABEL[m];
  }
}
