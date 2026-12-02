# Preuve phase 00 — environnement et dépôt

Statut : **terminée** (critères : import réel testé, ruff propre, lock gelé, hash du protocole enregistré).

## Versions observées
Windows 11 Pro 10.0.26300 ; i9-13980HX ; 31,6 Go RAM ; RTX 4070 Laptop 8 Go, pilote 595.79 ; Python 3.12.10 (venv) ; Node 24.22.3 ; npm 11.19.1 ; Git 2.56.1.windows.1 ; torch 2.11.0+cu128 (CUDA disponible = True) ; torchvision 0.26.0+cu128 ; numpy 2.5.5 ; scipy 1.18.1 ; pydantic 2.14.4 ; fastapi 0.165.0 ; pytest 9.2.0 ; ruff 0.17.6. Docker non vérifié (non requis).

## Commandes exécutées (PowerShell / Git Bash équivalentes)
```
git init
py -3.12 -m venv .venv
.venv/Scripts/python.exe -m pip install -e './backend[dev]'
.venv/Scripts/python.exe -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128
.venv/Scripts/python.exe -m pytest backend/tests -q     -> 1 passed
.venv/Scripts/python.exe -m ruff check backend          -> All checks passed!
.venv/Scripts/python.exe -m pip freeze --exclude-editable > backend/requirements-lock.txt   (52 lignes)
```

## Protocole v1 initial scellé
Commit initial : `5f98f66bff6d452f51d950157461317cf89103ce`
SHA-256 docs/10-protocole-experimental.md : `a657e329369b9f1030ec0b8b1b219c7b3257e2f8e27304c64367a0e73db78981`
SHA-256 docs/03-hypotheses-et-criteres.md : `ec44c7a818a650510450db11baabb7718cb51b6cc1ee3bba4c70eb48252c5b6b`
Les clarifications C1–C6 du journal (2026-12-02) précèdent toute expérience.

## Limites
Lock pip (pas de hashes). Pas de test CPU-only séparé. Python 3.14 système non utilisé (compatibilité roues).
