import { Component, signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { describe, expect, it } from 'vitest';
import { PlayerControls } from './player-controls';

@Component({
  imports: [PlayerControls],
  template: `<app-player-controls [(frame)]="frame" [max]="9" />`,
})
class Host {
  readonly frame = signal(3);
}

describe('PlayerControls keyboard', () => {
  it('steps frames with arrows and clamps at the bounds', async () => {
    const f = TestBed.createComponent(Host);
    await f.whenStable();
    const el: HTMLElement = f.nativeElement.querySelector('app-player-controls');
    el.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true }));
    expect(f.componentInstance.frame()).toBe(4);
    el.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowLeft', bubbles: true }));
    el.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowLeft', bubbles: true }));
    expect(f.componentInstance.frame()).toBe(2);
    el.dispatchEvent(new KeyboardEvent('keydown', { key: 'End', bubbles: true }));
    expect(f.componentInstance.frame()).toBe(9);
    el.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true }));
    expect(f.componentInstance.frame()).toBe(9);
  });

  it('toggles play/pause with space and exposes aria-pressed', async () => {
    const f = TestBed.createComponent(Host);
    await f.whenStable();
    const el: HTMLElement = f.nativeElement.querySelector('app-player-controls');
    el.dispatchEvent(new KeyboardEvent('keydown', { key: ' ', bubbles: true }));
    await f.whenStable();
    const toggle = el.querySelectorAll('button')[1];
    expect(toggle.getAttribute('aria-pressed')).toBe('true');
    el.dispatchEvent(new KeyboardEvent('keydown', { key: ' ', bubbles: true }));
    await f.whenStable();
    expect(toggle.getAttribute('aria-pressed')).toBe('false');
  });
});
