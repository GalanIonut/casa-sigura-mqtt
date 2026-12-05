# STATUS — casa-sigura-mqtt

> Citit PRIMUL la fiecare sesiune. Rescris la fiecare `/done-task` și `/handoff`. Maxim ~60 de rânduri.

**Actualizat:** 2026-12-05
**Versiune curentă:** v0.2.0
**Ramura:** m3-precizari

## Milestone activ
M3 — Conformitate cu „Precizări proiect IDI” (vezi `MILESTONES.md`, plan `docs/superpowers/plans/2026-12-05-m3-precizari.md`).

## Sarcina în lucru (una singură)
T-026 — documentație, verificare vizuală, review, CI, versiunea 0.3.0.

## Pasul următor exact
T-026: README și spec (modurile de lucru, LED-uri, pictograme, grafice, jurnal) în stilul Humanizer, fără emoticoane; verificare vizuală pe Mac a celor 4 ferestre; review (opus); push și CI pe 3 OS; versiunea 0.3.0 + CHANGELOG. Apoi cere aprobare pentru merge `m3-precizari` → `main` și tag v0.3.0.

## Blocaje / întrebări deschise
- Testul manual în rețea (executabil pe alt laptop → broker pe Mac) e la utilizator; Claude nu l-a rulat.
- Numele colegilor pentru tabelul Echipa din README.
- De întrebat profesorul: rolurile publisher/subscriber par inversate în enunț (secțiunea 7 din spec).

## Ultimele lucruri făcute
- 2026-12-05: T-022…T-025 gata pe `m3-precizari`: modurile Simulare/Buclă/Manual cu date aleatoare, widget-uri desenate (LED, bargraf, waveform, pictograme), integrate în cei 3 subscriberi, jurnal cu fiecare mesaj primit; 204 teste, ruff și mypy verzi.
- 2026-12-05: PDF-ul „Precizări proiect IDI” comparat cu v0.2.0: 7 lipsuri; utilizatorul a aprobat M3.
- 2026-12-05: merge `m2-executabile` → `main` (`--no-ff`), tag v0.2.0, cu aprobarea utilizatorului; 178 de teste, ruff și mypy verzi pe rezultat; Release v0.2.0 publicat cu cele 8 executabile.
- 2026-12-05: M2 implementat pe `m2-executabile`: `build_tools/` + PyInstaller (4 `.app` locale OK), workflow Release verde pe Windows și macOS (8 executabile verificate), README „Demo fără instalare”, v0.2.0; review final (opus): 0 critice, 2 importante reparate.
- 2026-12-05: M2 planificat — 4 executabile Windows/macOS prin PyInstaller și CI; brokerul Mosquitto rămâne pe Mac-ul utilizatorului (spec + plan aprobate de utilizator).
- 2026-12-05: T-018 gata — testele cu broker instabile reparate (GC pe thread paho + `Font.__del__`, D-004); reluare CI extinsă la toate formele erorii Tcl din toolcache; CI verde 3 rulări (7/7 joburi); merge `fix/test-e2e-instabil` → `main` (`--no-ff`) cu aprobarea utilizatorului.
- 2026-12-05: merge `texte-profesionale` → `main` (`--no-ff`), cu aprobarea utilizatorului.
- 2026-12-05: T-017 gata — README, spec și textele din interfață rescrise cu Humanizer; review APROBAT; 169 de teste, ruff și mypy verzi.
- 2026-12-05: demo complet rulat pe Mac (toți pașii din README OK); emoticoanele scoase din aplicații, README și spec.
- 2026-12-05: merge `m1-aplicatii` → `main` (`--no-ff`), tag v0.1.0, cu aprobarea utilizatorului.
- 2026-12-05: review final reparat (6 constatări), 169 de teste; CI verde pe toate cele 6 joburi, 3 rulări consecutive.
- 2026-12-05: cele 4 aplicații + lansator implementate; ~150 de teste (logică, broker real, GUI real); CI pe 3 OS.
- 2026-12-05: verificare vizuală pe Mac; bara de scenarii mutată sus; ferestrele se adaptează la ecran.
- 2026-12-05: proiect creat din `_workflow` (v0.0.0); spec; README; repo public GitHub `casa-sigura-mqtt`.
