import { GroundTruth, Method, TrackState } from './models';

/** Paramètres SVG d'une ellipse 95 % (demi-axes en px image, angle en degrés). */
export function ellipseTransform(t: TrackState): string {
  return `translate(${t.xy_px[0]} ${t.xy_px[1]}) rotate(${t.ellipse95.angle_deg})`;
}

/** Surface d'une ellipse : pi * a * b, en px². */
export function ellipseArea(t: TrackState): number {
  return Math.PI * t.ellipse95.semi_major_px * t.ellipse95.semi_minor_px;
}

export interface Series {
  method: Method;
  /** une valeur par frame (NaN = pas de prédiction) */
  values: number[];
}

/** Erreur L2 du centre estimé (px) moyennée sur les pistes présentes, par frame. */
export function errorSeries(tracks: TrackState[], gt: GroundTruth, methods: Method[]): Series[] {
  const n = gt.timestamps_s.length;
  return methods.map((method) => {
    const sum = new Array<number>(n).fill(0);
    const cnt = new Array<number>(n).fill(0);
    for (const t of tracks) {
      if (t.method !== method) continue;
      const g = gt.centers_px[t.track_id]?.[t.frame_index];
      if (!g) continue;
      sum[t.frame_index] += Math.hypot(t.xy_px[0] - g[0], t.xy_px[1] - g[1]);
      cnt[t.frame_index] += 1;
    }
    return { method, values: sum.map((s, i) => (cnt[i] ? s / cnt[i] : NaN)) };
  });
}

/** Surface moyenne des ellipses 95 % (px²) par frame. */
export function areaSeries(tracks: TrackState[], n: number, methods: Method[]): Series[] {
  return methods.map((method) => {
    const sum = new Array<number>(n).fill(0);
    const cnt = new Array<number>(n).fill(0);
    for (const t of tracks) {
      if (t.method !== method) continue;
      sum[t.frame_index] += ellipseArea(t);
      cnt[t.frame_index] += 1;
    }
    return { method, values: sum.map((s, i) => (cnt[i] ? s / cnt[i] : NaN)) };
  });
}

/** Chemin SVG d'une série, avec coupure aux valeurs manquantes (NaN). */
export function seriesPath(values: number[], x: (i: number) => number, y: (v: number) => number): string {
  let d = '';
  let pen = false;
  values.forEach((v, i) => {
    if (Number.isNaN(v)) {
      pen = false;
      return;
    }
    d += `${pen ? 'L' : 'M'}${x(i).toFixed(2)} ${y(v).toFixed(2)}`;
    pen = true;
  });
  return d;
}
