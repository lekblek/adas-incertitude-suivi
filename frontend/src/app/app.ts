import { Component } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

@Component({
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  selector: 'app-root',
  styleUrl: './app.css',
  template: `
    <a class="skip" href="#contenu">Aller au contenu</a>
    <header>
      <h1>Suivi 2D sous incertitude — prototype de recherche</h1>
      <nav aria-label="Navigation principale">
        <a routerLink="/simulation" routerLinkActive="active">Simulation</a>
        <a routerLink="/reel" routerLinkActive="active">Séquences réelles</a>
        <a routerLink="/runs" routerLinkActive="active">Runs</a>
        <a routerLink="/methode" routerLinkActive="active">Méthode et limites</a>
      </nav>
    </header>
    <main id="contenu" tabindex="-1">
      <router-outlet />
    </main>
    <footer>
      Centres de boîtes en pixels image — pas une position routière en mètres. Aucune validation ADAS.
    </footer>
  `,
})
export class App {}
