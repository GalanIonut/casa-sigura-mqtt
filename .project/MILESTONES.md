# MILESTONES — casa-sigura-mqtt

> Un singur milestone `ACTIV`. Fiecare milestone e livrabil și testabil singur.
> Stări: `PLANIFICAT` · `ACTIV` · `GATA` · `ABANDONAT`
> **Limită:** maxim ~1 săptămână și ~10 sarcini pe milestone. Dacă depășește → se împarte.

## M0 — Spec, milestones și fundația de calitate · `ACTIV` · țintă v0.1.0
**Scop:** știm exact ce construim, în ce ordine, și calitatea e verificată automat.
**Definition of Done:**
- [ ] Spec aprobat în `docs/superpowers/specs/`
- [ ] Milestones M1..Mn scrise aici, fiecare cu DoD
- [ ] Stack ales și notat în `DECISIONS.md`
- [ ] Lefthook: lint + format + typecheck + gitleaks la commit
- [ ] CI: jobul `test` (lint, typecheck, teste, build) verde pe GitHub
- [ ] Sarcinile M1 în `BACKLOG.md`
**Spec:** `docs/superpowers/specs/2026-12-05-casa-sigura-mqtt-design.md`
**Plan:** —
**Ramura:** main

## M1 — Schelet publicat · `PLANIFICAT` · țintă v0.2.0
**Scop:** aplicația minimă rulează ONLINE, cap-coadă, înaintea oricărei funcții.
**Definition of Done:**
- [ ] O pagină / un endpoint minim, publicat la un URL real
- [ ] Baza de date (dacă există) conectată în mediul publicat
- [ ] Deploy automat din `main` (sau pas documentat de deploy)
- [ ] CI verde; comenzile de rulare și deploy scrise în `CLAUDE.md`
**Plan:** —
**Ramura:** m1-schelet
