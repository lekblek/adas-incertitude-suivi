import { Routes } from '@angular/router';

export const routes: Routes = [
  { path: '', pathMatch: 'full', redirectTo: 'simulation' },
  {
    path: 'simulation',
    loadComponent: () => import('./scenes/simulation-page').then((m) => m.SimulationPage),
  },
  {
    path: 'simulation/:runId',
    loadComponent: () => import('./scenes/simulation-page').then((m) => m.SimulationPage),
  },
  {
    path: 'reel',
    loadComponent: () => import('./shared/static-pages').then((m) => m.RealPage),
  },
  { path: 'runs', loadComponent: () => import('./results/runs-page').then((m) => m.RunsPage) },
  { path: 'runs/:runId', loadComponent: () => import('./results/runs-page').then((m) => m.RunsPage) },
  {
    path: 'methode',
    loadComponent: () => import('./shared/static-pages').then((m) => m.AboutPage),
  },
  { path: '**', redirectTo: 'simulation' },
];
