# MILESTONES — casa-sigura-mqtt

> Un singur milestone `ACTIV`. Fiecare milestone e livrabil și testabil singur.
> Stări: `PLANIFICAT` · `ACTIV` · `GATA` · `ABANDONAT`

## M0 — Spec, plan și fundația de calitate · `GATA` · v0.0.0
**Spec:** `docs/superpowers/specs/2026-12-05-casa-sigura-mqtt-design.md`
**Plan:** `docs/superpowers/plans/2026-12-05-casa-sigura-mqtt.md`

## M1 — Aplicațiile complete · `ACTIV` · țintă v0.1.0
**Scop:** cele 4 aplicații rulează cap-coadă pe Windows și macOS, cu teste și CI.
> Adaptare față de șablon: proiectul e desktop (LAN), deci „publicat” = repo public + CI verde pe 3 OS, nu URL online.
**Definition of Done:**
- [x] Casa + Ușa + Tablou + Centrală funcționale, conform spec
- [x] Teste: logică, broker Mosquitto real, ferestre reale
- [x] CI verde pe macOS/Linux × Python 3.11/3.14 și Windows × 3.12/3.14
- [x] README cu instalare pe ambele OS, demo, probleme frecvente
- [ ] Review final, merge `--no-ff` în `main` (cu aprobare), tag v0.1.0
**Ramura:** m1-aplicatii
