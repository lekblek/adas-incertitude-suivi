import { HttpErrorResponse, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { describe, expect, it } from 'vitest';
import { API_BASE, ApiService, describeError } from './api.service';

describe('describeError', () => {
  it('explains an unreachable API', () => {
    const e = new HttpErrorResponse({ status: 0 });
    expect(describeError(e)).toContain('API injoignable');
  });
  it('shows the server detail for 409', () => {
    const e = new HttpErrorResponse({ status: 409, error: { detail: 'méthode « learned » indisponible' } });
    expect(describeError(e)).toContain('409');
    expect(describeError(e)).toContain('indisponible');
  });
});

describe('ApiService', () => {
  it('posts a locked-association experiment with the chosen scenario', async () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    const api = TestBed.inject(ApiService);
    const http = TestBed.inject(HttpTestingController);
    const p = api.createRun({
      seed: 7, noise_sigma_px: 4, noise_kind: 'constant', dropout_rate: 0.1,
      occlusion_frames: [10, 5], n_frames: 40, n_pedestrians: 2, methods: ['fixed', 'confidence'],
    });
    const req = http.expectOne(`${API_BASE}/experiments`);
    expect(req.request.method).toBe('POST');
    expect(req.request.body.association_mode).toBe('locked');
    expect(req.request.body.scenario.occlusion_frames).toEqual([10, 5]);
    req.flush({ run_id: 'abc', status: 'queued', error: null });
    expect((await p).run_id).toBe('abc');
  });

  it('loads all track pages until the cursor is exhausted', async () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    const api = TestBed.inject(ApiService);
    const http = TestBed.inject(HttpTestingController);
    const p = api.allTracks('abc', 's');
    http.expectOne((r) => r.params.get('cursor') === '0').flush({ items: [{ a: 1 }], next_cursor: '500', total: 2 });
    await Promise.resolve();
    await new Promise((r) => setTimeout(r));
    http.expectOne((r) => r.params.get('cursor') === '500').flush({ items: [{ a: 2 }], next_cursor: null, total: 2 });
    expect((await p).length).toBe(2);
  });
});
