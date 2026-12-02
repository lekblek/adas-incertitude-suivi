import { Component, computed, effect, input, model, signal } from '@angular/core';

/**
 * Commandes de lecture accessibles au clavier :
 * Espace = lecture/pause ; flèches gauche/droite = image précédente/suivante ; Début/Fin.
 */
@Component({
  selector: 'app-player-controls',
  host: { '(keydown)': 'onKey($event)', tabindex: '0', role: 'group', 'aria-label': 'Lecteur de frames' },
  template: `
    <div class="bar">
      <button type="button" (click)="step(-1)" aria-label="Image précédente">◀︎</button>
      <button type="button" (click)="toggle()" [attr.aria-pressed]="playing()">
        {{ playing() ? 'Pause' : 'Lecture' }}
      </button>
      <button type="button" (click)="step(1)" aria-label="Image suivante">▶︎</button>
      <label>
        Vitesse
        <select [value]="speed()" (change)="setSpeed($event)">
          <option value="1">×1</option>
          <option value="2">×2</option>
          <option value="4">×4</option>
        </select>
      </label>
      <label class="grow">
        Frame
        <input
          type="range"
          min="0"
          [max]="max()"
          [value]="frame()"
          (input)="setFrame($event)"
          aria-describedby="frame-info"
        />
      </label>
      <output id="frame-info" aria-live="off">frame {{ frame() }} / {{ max() }} — t = {{ time().toFixed(1) }} s</output>
    </div>
    <p class="hint">Clavier : Espace pause/lecture, ← → image par image.</p>
  `,
  styles: `
    :host {
      display: block;
    }
    .bar {
      display: flex;
      gap: 0.75rem;
      align-items: center;
      flex-wrap: wrap;
    }
    .grow {
      flex: 1 1 220px;
      display: flex;
      gap: 0.5rem;
      align-items: center;
    }
    .grow input {
      flex: 1;
    }
    .hint {
      margin: 0.25rem 0 0;
      font-size: 0.85rem;
      color: #444;
    }
    button {
      padding: 0.35rem 0.8rem;
    }
  `,
})
export class PlayerControls {
  readonly frame = model.required<number>();
  readonly max = input.required<number>();
  readonly fps = input(10);
  readonly playing = signal(false);
  protected readonly speed = signal(1);
  protected readonly time = computed(() => this.frame() / this.fps());

  constructor() {
    effect((onCleanup) => {
      if (!this.playing()) return;
      const id = setInterval(
        () => {
          if (this.frame() >= this.max()) {
            this.playing.set(false);
          } else {
            this.frame.update((f) => f + 1);
          }
        },
        1000 / (this.fps() * this.speed()),
      );
      onCleanup(() => clearInterval(id));
    });
  }

  toggle(): void {
    this.playing.update((p) => !p);
  }

  step(d: number): void {
    this.playing.set(false);
    this.frame.update((f) => Math.min(this.max(), Math.max(0, f + d)));
  }

  protected setFrame(e: Event): void {
    this.frame.set(Number((e.target as HTMLInputElement).value));
  }

  protected setSpeed(e: Event): void {
    this.speed.set(Number((e.target as HTMLSelectElement).value));
  }

  protected onKey(e: KeyboardEvent): void {
    if ((e.target as HTMLElement).tagName === 'INPUT' || (e.target as HTMLElement).tagName === 'SELECT') return;
    if (e.key === ' ') {
      e.preventDefault();
      this.toggle();
    } else if (e.key === 'ArrowRight') {
      e.preventDefault();
      this.step(1);
    } else if (e.key === 'ArrowLeft') {
      e.preventDefault();
      this.step(-1);
    } else if (e.key === 'Home') {
      this.frame.set(0);
    } else if (e.key === 'End') {
      this.frame.set(this.max());
    }
  }
}
