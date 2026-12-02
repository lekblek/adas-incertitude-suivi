/** Types alignés sur l'API v1 (docs/07). Géométrie en pixels image ; R en px² ; P 4x4 en unités mixtes. */
export type Method = 'fixed' | 'confidence' | 'learned';
export const METHODS: readonly Method[] = ['fixed', 'confidence', 'learned'];

export const METHOD_LABEL: Record<Method, string> = {
  fixed: 'R fixe',
  confidence: 'R règle de confiance',
  learned: 'R appris (réseau)',
};

export type RunState = 'queued' | 'running' | 'succeeded' | 'failed';

export interface RunStatus {
  run_id: string;
  status: RunState;
  error: string | null;
}

export interface RunDetail extends RunStatus {
  manifest: Record<string, unknown> | null;
}

export interface Page<T> {
  items: T[];
  next_cursor: string | null;
  total: number;
}

export interface Ellipse95 {
  semi_major_px: number;
  semi_minor_px: number;
  angle_deg: number;
  label: string;
}

export interface TrackState {
  scene_id: string;
  method: Method;
  mode_association: 'locked' | 'online';
  track_id: number;
  frame_id: string;
  frame_index: number;
  xy_px: [number, number];
  velocity_px_s: [number, number];
  covariance_4x4: number[][];
  measurement_covariance_2x2: number[][] | null;
  mode: 'init' | 'predict' | 'update';
  ellipse95: Ellipse95;
  bbox_for_display: [number, number, number, number];
}

export interface Observation {
  detection_id: string;
  bbox_xyxy_px: [number, number, number, number];
  score: number;
}

export interface GroundTruth {
  origin: 'simulated';
  label: string;
  scene_id: string;
  unit: 'px';
  timestamps_s: number[];
  width_px: number;
  height_px: number;
  centers_px: [number, number][][];
  occluded: boolean[][];
  observations: Observation[][];
}

export type SubsetMetrics = Record<string, number>;
/** scène -> méthode -> sous-ensemble (all|degraded|normal) -> métriques. */
export type MetricsBySceneMethod = Record<string, Record<string, Record<string, SubsetMetrics>>>;

export interface MetricsResponse {
  run_id: string;
  units: Record<string, string>;
  association_note: string;
  metrics: MetricsBySceneMethod;
}

export interface SimParams {
  seed: number;
  noise_sigma_px: number;
  noise_kind: 'constant' | 'heteroscedastic';
  dropout_rate: number;
  occlusion_frames: [number, number] | null;
  n_frames: number;
  n_pedestrians: number;
  methods: Method[];
}
