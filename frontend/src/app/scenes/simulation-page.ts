import { Component, computed, effect, inject, input, signal } from '@angular/core';
import { Router } from '@angular/router';
import { ApiService, describeError } from '../core/api.service';
import { areaSeries, errorSeries } from '../core/geometry';
import {
  GroundTruth,
  METHODS,
  METHOD_LABEL,
  Method,
  MetricsResponse,
  SimParams,
  TrackState,
} from '../core/models';
import { PlayerControls } from '../player/player-controls';
import { METHOD_COLOR, SceneViewer } from '../player/scene-viewer';
import { LineChart } from '../results/line-chart';
import { MetricsTable } from '../results/metrics-table';

@Component({
  selector: 'app-simulation-page',
  imports: [SceneViewer, PlayerControls, LineChart, MetricsTable],
  templateUrl: './simulation-page.html',
  styleUrl: './simulation-page.css',
})
export class SimulationPage {
  private readonly api = inject(ApiService);
  private readonly router = inject(Router);

  /** Paramètre de route /simulation/:runId (rechargement = même run). */
  readonly runId = input<string | undefined>();

  protected readonly methodsList = METHODS;
  protected readonly methodLabel = METHOD_LABEL;
  protected readonly methodColor = METHOD_COLOR;

  // paramètres
  protected readonly seed = signal(42);
  protected readonly sigma = signal(4);
  protected readonly kind = signal<'constant' | 'heteroscedastic'>('heteroscedastic');
  protected readonly dropout = signal(0.1);
  protected readonly occStart = signal(30);
  protected readonly occLen = signal(8);
  protected readonly nFrames = signal(100);
  protected readonly chosen = signal<Method[]>(['fixed', 'confidence']);

  // état
  protected readonly busy = signal(false);
  protected readonly error = signal<string | null>(null);
  protected readonly info = signal<string | null>(null);
  protected readonly metrics = signal<MetricsResponse | null>(null);
  protected readonly gt = signal<GroundTruth | null>(null);
  protected readonly tracks = signal<TrackState[]>([]);
  protected readonly frame = signal(0);
  protected readonly visible = signal<Method[]>([]);

  protected readonly ranMethods = computed(() => {
    const m = this.metrics();
    return m ? (Object.keys(Object.values(m.metrics)[0] ?? {}) as Method[]) : [];
  });
  protected readonly maxFrame = computed(() => Math.max(0, (this.gt()?.timestamps_s.length ?? 1) - 1));
  protected readonly errSeries = computed(() => {
    const g = this.gt();
    return g ? errorSeries(this.tracks(), g, this.visible()) : [];
  });
  protected readonly areaSeries = computed(() => {
    const g = this.gt();
    return g ? areaSeries(this.tracks(), g.timestamps_s.length, this.visible()) : [];
  });
  protected readonly sceneMetrics = computed(() => {
    const m = this.metrics();
    const id = this.gt()?.scene_id;
    return m && id ? m.metrics[id] : null;
  });

  constructor() {
    effect(() => {
      const id = this.runId();
      if (id) void this.load(id);
    });
  }

  protected toggleMethod(m: Method, checked: boolean): void {
    this.chosen.update((c) => (checked ? [...new Set([...c, m])] : c.filter((x) => x !== m)));
  }

  protected toggleVisible(m: Method, checked: boolean): void {
    this.visible.update((c) => (checked ? [...c, m] : c.filter((x) => x !== m)));
  }

  protected num(e: Event): number {
    return Number((e.target as HTMLInputElement).value);
  }

  protected setKind(e: Event): void {
    this.kind.set((e.target as HTMLSelectElement).value as 'constant' | 'heteroscedastic');
  }

  protected async submit(): Promise<void> {
    this.error.set(null);
    this.info.set(null);
    if (this.chosen().length === 0) {
      this.error.set('Choisir au moins une méthode.');
      return;
    }
    const p: SimParams = {
      seed: this.seed(),
      noise_sigma_px: this.sigma(),
      noise_kind: this.kind(),
      dropout_rate: this.dropout(),
      occlusion_frames: this.occLen() > 0 ? [this.occStart(), this.occLen()] : null,
      n_frames: this.nFrames(),
      n_pedestrians: 2,
      methods: this.chosen(),
    };
    this.busy.set(true);
    try {
      const st = await this.api.createRun(p);
      await this.router.navigate(['/simulation', st.run_id]);
    } catch (e) {
      this.error.set(describeError(e));
      this.busy.set(false);
    }
  }

  private async load(id: string): Promise<void> {
    this.busy.set(true);
    this.error.set(null);
    try {
      let run = await this.api.getRun(id);
      for (let i = 0; i < 400 && (run.status === 'queued' || run.status === 'running'); i++) {
        this.info.set(`Run ${id} : ${run.status}…`);
        await new Promise((r) => setTimeout(r, 300));
        run = await this.api.getRun(id);
      }
      if (run.status === 'failed') {
        this.error.set(`Run échoué : ${run.error ?? 'erreur inconnue'}`);
        return;
      }
      const metrics = await this.api.metrics(id);
      const sceneId = Object.keys(metrics.metrics)[0];
      const [gt, tracks] = await Promise.all([
        this.api.groundTruth(id, sceneId),
        this.api.allTracks(id, sceneId),
      ]);
      this.metrics.set(metrics);
      this.gt.set(gt);
      this.tracks.set(tracks);
      this.visible.set(Object.keys(metrics.metrics[sceneId]) as Method[]);
      this.frame.set(0);
      this.info.set(`Run ${id} chargé (association verrouillée = oracle de diagnostic).`);
    } catch (e) {
      this.error.set(describeError(e));
    } finally {
      this.busy.set(false);
    }
  }
}
