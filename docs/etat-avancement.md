# État d'avancement (point de reprise)

Dernière mise à jour : 2026-12-02, après la phase 06 partielle. Dernier commit : voir `git log`.

## Phases
| Phase | Statut | Preuve |
| --- | --- | --- |
| 00 environnement | terminée | `docs/preuve-phases/phase-00.md` |
| 01 simulateur | terminée | `docs/preuve-phases/phase-01.md` |
| 02 filtres + éval basique | terminée (A et B) | `docs/preuve-phases/phase-02.md` |
| 03 détecteur figé | partielle (chaîne OK, clip réel en attente KITTI) | `phase-03.md` |
| 04 API FastAPI | terminée | `phase-04.md` |
| 05 Angular | terminée (simulation, runs ; réel = écran vide) | phase-05.md |
| 06 KITTI + split | terminée (split v2 amendé avant résultat) ; H1 réel : non soutenue | phase-06.md |
| 07 R appris | terminée (simulation et KITTI) | phase-07.md |
| 08 comparaisons | terminée sur simulation | phase-08.md |
| 09 stats et figures | terminée sur simulation | phase-09.md |
| 10 article | terminé (simulation + KITTI, résultats négatifs) | phase-10.md |
| 12 démo locale | terminée ; images Docker construites et vérifiées (2 déc. 2026) | phase-12.md |
| 11 réplication | partielle (doc écrite, installation propre non testée) | phase-11.md |

## Environnement
Python 3.12.10 dans `.venv` (PyTorch 2.11.0+cu128, CUDA OK), Node 24.22.3. Lock : `backend/requirements-lock.txt`.

## Reprise
```powershell
cd C:\Users\blek\Documents\projects\adas-incertitude-suivi
.\.venv\Scripts\python.exe -m pytest backend/tests -q
.\.venv\Scripts\python.exe -m ruff check backend
```
Puis phase 02 selon `docs/14-feuille-de-route.md`. Clarifications C1–C6 : `docs/journal-recherche.md`.

## Blocage prévisible
Phase 06 : KITTI Tracking (images caméra gauche + labels + calib/oxts si besoin) à télécharger manuellement après connexion sur le site KITTI ; chemin attendu `data/raw/kitti/`. Tout le reste avance sans.

## Notes d'implémentation
- Écrire les fichiers avec l'outil Write (les gros heredocs shell ont échoué une fois).
- `results/` non versionné ; les exports finaux utiles iront dans `paper/`.

## Clôture (2 déc. 2026)
Projet clos. Voir `docs/suite-optionnelle.md` pour les pistes optionnelles et la reprise.
