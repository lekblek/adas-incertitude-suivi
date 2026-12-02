import { describe, expect, it } from 'vitest';
import { ellipseArea, errorSeries, seriesPath } from './geometry';
import { GroundTruth, TrackState } from './models';

const gt: GroundTruth = {
  origin: 'simulated',
  label: 'SIMULATION',
  scene_id: 's',
  unit: 'px',
  timestamps_s: [0, 0.1, 0.2],
  width_px: 100,
  height_px: 100,
  centers_px: [[[0, 0], [10, 0], [20, 0]]],
  occluded: [[false, false, false]],
  observations: [[], [], []],
};

function track(frame: number, x: number, y: number): TrackState {
  return {
    scene_id: 's', method: 'fixed', mode_association: 'locked', track_id: 0, frame_id: `f${frame}`,
    frame_index: frame, xy_px: [x, y], velocity_px_s: [0, 0], covariance_4x4: [],
    measurement_covariance_2x2: null, mode: 'update',
    ellipse95: { semi_major_px: 2, semi_minor_px: 1, angle_deg: 0, label: '' },
    bbox_for_display: [0, 0, 1, 1],
  };
}

describe('geometry', () => {
  it('computes L2 error in px per frame and NaN where no prediction exists', () => {
    const [s] = errorSeries([track(0, 3, 4), track(2, 20, 0)], gt, ['fixed']);
    expect(s.values[0]).toBeCloseTo(5);
    expect(Number.isNaN(s.values[1])).toBe(true);
    expect(s.values[2]).toBeCloseTo(0);
  });

  it('computes ellipse area as pi*a*b', () => {
    expect(ellipseArea(track(0, 0, 0))).toBeCloseTo(2 * Math.PI);
  });

  it('breaks the path at missing values', () => {
    const d = seriesPath([1, NaN, 2], (i) => i, (v) => v);
    expect(d).toBe('M0.00 1.00M2.00 2.00');
  });
});
