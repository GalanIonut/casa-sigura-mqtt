# STATUS — casa-sigura-mqtt

> Citit PRIMUL la fiecare sesiune. Rescris la fiecare `/done-task` și `/handoff`. Maxim ~60 de rânduri.

**Actualizat:** 2026-12-05
**Versiune curentă:** v0.1.0
**Ramura:** m2-executabile

## Milestone activ
M2 — Executabile pentru demo (v0.2.0), `ACTIV`. Spec și plan aprobate.

## Sarcina în lucru (una singură)
T-021 — implementat pe `m2-executabile` (README, 0.2.0, CHANGELOG); rămân testul manual în rețea și release-ul cu aprobare.

## Pasul următor exact
1. Test manual în LAN, BLOCANT înainte de tag: Mosquitto pe Mac (`/opt/homebrew/sbin/mosquitto -c broker/mosquitto.conf -v`), un executabil descărcat din artefactele CI pe ALT laptop (ideal un Mac și un Windows), conectare la IP-ul Mac-ului (nu `localhost`), scenariul „Plecat de acasă”. Pe macOS: *Allow* la „Local Network”.
2. Cu aprobarea utilizatorului: merge `m2-executabile` → `main` (`--no-ff`), tag `v0.2.0`, push → workflow-ul Release publică cele 8 fișiere.

## Blocaje / întrebări deschise
- Numele colegilor pentru tabelul Echipa din README.
- De întrebat profesorul: rolurile publisher/subscriber par inversate în enunț (secțiunea 7 din spec).

## Ultimele lucruri făcute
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
