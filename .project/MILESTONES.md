# MILESTONES — casa-sigura-mqtt

> Un singur milestone `ACTIV`. Fiecare milestone e livrabil și testabil singur.
> Stări: `PLANIFICAT` · `ACTIV` · `GATA` · `ABANDONAT`

## M0 — Spec, plan și fundația de calitate · `GATA` · v0.0.0
**Spec:** `docs/superpowers/specs/2026-12-05-casa-sigura-mqtt-design.md`
**Plan:** `docs/superpowers/plans/2026-12-05-casa-sigura-mqtt.md`

## M1 — Aplicațiile complete · `GATA` · v0.1.0
**Scop:** cele 4 aplicații rulează cap-coadă pe Windows și macOS, cu teste și CI.
> Adaptare față de șablon: proiectul e desktop (LAN), deci „publicat” = repo public + CI verde pe 3 OS, nu URL online.
**Definition of Done:**
- [x] Casa + Ușa + Tablou + Centrală funcționale, conform spec
- [x] Teste: logică, broker Mosquitto real, ferestre reale
- [x] CI verde pe macOS/Linux × Python 3.11/3.14 și Windows × 3.12/3.14
- [x] README cu instalare pe ambele OS, demo, probleme frecvente
- [x] Review final, merge `--no-ff` în `main` (cu aprobare), tag v0.1.0
**Ramura:** m1-aplicatii

## M2 — Executabile pentru demo · `GATA` · v0.2.0
**Scop:** colegii rulează aplicația lor fără nicio instalare; brokerul Mosquitto rulează pe Mac-ul utilizatorului.
**Spec:** `docs/superpowers/specs/2026-12-05-m2-executabile-design.md`
**Plan:** `docs/superpowers/plans/2026-12-05-m2-executabile.md`
**Definition of Done:**
- [x] 4 executabile (Casa, Ușa, Tablou, Centrală) pentru Windows (`.exe`) și macOS (`.app` în `.zip`)
- [x] Fiecare executabil verificat automat în CI (pornește și rămâne deschis)
- [x] Release GitHub v0.2.0 cu cele 8 fișiere
- [x] README: „Demo fără instalare”; CI-ul existent verde
- [x] Review final, merge `--no-ff` în `main` (cu aprobare), tag v0.2.0
**Ramura:** m2-executabile

## M3 — Conformitate cu „Precizări proiect IDI” · `ACTIV` · țintă v0.3.0
**Scop:** aplicațiile bifează tot ce cere PDF-ul profesoarei: date aleatoare și mod simulare în publisher, LED-uri, imagini, waveform/bargraf și jurnal cu fiecare mesaj în subscriberi.
**Plan:** `docs/superpowers/plans/2026-12-05-m3-precizari.md`
**Definition of Done:**
- [x] Publisher: moduri Simulare / Buclă / Manual, achiziție aleatoare, „Achiziție nouă”
- [x] Subscriberi: LED-uri, imagini de stare, bargraf (Tablou), waveform (Centrală)
- [x] Jurnal cu fiecare mesaj primit, cu filtru
- [x] Teste noi, toate verzi; ruff + mypy; verificare vizuală pe Mac
- [x] README/spec actualizate; review; CI verde pe 3 OS
- [ ] Merge `--no-ff` în `main` (cu aprobare), tag v0.3.0
**Ramura:** m3-precizari
