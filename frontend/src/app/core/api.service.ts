import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { firstValueFrom } from 'rxjs';
import {
  GroundTruth,
  Method,
  MetricsResponse,
  Page,
  RunDetail,
  RunStatus,
  SimParams,
  TrackState,
} from './models';

export const API_BASE = 'http://127.0.0.1:8000/api/v1';

/** Message lisible pour une erreur HTTP (422/409/429/réseau). */
export function describeError(e: unknown): string {
  if (e instanceof HttpErrorResponse) {
    if (e.status === 0) return "API injoignable : démarrer le backend (uvicorn) sur 127.0.0.1:8000.";
    const d = (e.error as { detail?: unknown } | null)?.detail;
    const text = typeof d === 'string' ? d : d ? JSON.stringify(d) : e.message;
    return `Erreur ${e.status} : ${text}`;
  }
  return e instanceof Error ? e.message : String(e);
}

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);

  health(): Promise<{ status: string; version: string }> {
    return firstValueFrom(this.http.get<{ status: string; version: string }>(`${API_BASE}/health`));
  }

  createRun(p: SimParams): Promise<RunStatus> {
    const body = {
      methods: p.methods,
      seed: p.seed,
      association_mode: 'locked',
      protocol_version: 'v1',
      scenario: {
        n_frames: p.n_frames,
        n_pedestrians: p.n_pedestrians,
        noise_sigma_px: p.noise_sigma_px,
        noise_kind: p.noise_kind,
        dropout_rate: p.dropout_rate,
        occlusion_frames: p.occlusion_frames,
      },
    };
    return firstValueFrom(this.http.post<RunStatus>(`${API_BASE}/experiments`, body));
  }

  getRun(id: string): Promise<RunDetail> {
    return firstValueFrom(this.http.get<RunDetail>(`${API_BASE}/experiments/${id}`));
  }

  listRuns(): Promise<Page<RunStatus>> {
    return firstValueFrom(this.http.get<Page<RunStatus>>(`${API_BASE}/experiments?limit=50`));
  }

  metrics(id: string): Promise<MetricsResponse> {
    return firstValueFrom(this.http.get<MetricsResponse>(`${API_BASE}/experiments/${id}/metrics`));
  }

  groundTruth(id: string, sceneId: string): Promise<GroundTruth> {
    return firstValueFrom(
      this.http.get<GroundTruth>(`${API_BASE}/experiments/${id}/ground-truth`, {
        params: { scene_id: sceneId },
      }),
    );
  }

  /** Charge toutes les pages de pistes (association verrouillée) pour une scène. */
  async allTracks(id: string, sceneId: string, method?: Method): Promise<TrackState[]> {
    const out: TrackState[] = [];
    let cursor = 0;
    for (;;) {
      const params: Record<string, string> = {
        scene_id: sceneId,
        association: 'locked',
        limit: '500',
        cursor: String(cursor),
      };
      if (method) params['method'] = method;
      const page = await firstValueFrom(
        this.http.get<Page<TrackState>>(`${API_BASE}/experiments/${id}/tracks`, { params }),
      );
      out.push(...page.items);
      if (page.next_cursor === null) return out;
      cursor = Number(page.next_cursor);
    }
  }

  exportUrl(id: string, format: 'json' | 'csv'): string {
    return `${API_BASE}/experiments/${id}/export?format=${format}`;
  }
}
