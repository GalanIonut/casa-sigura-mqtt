# STATUS — casa-sigura-mqtt

> Citit PRIMUL la fiecare sesiune. Rescris la fiecare `/done-task` și `/handoff`. Maxim ~60 de rânduri.

**Actualizat:** 2026-12-05
**Versiune curentă:** v0.1.0
**Ramura:** m2-executabile

## Milestone activ
M2 — Executabile pentru demo (v0.2.0), `ACTIV`. Spec și plan aprobate.

## Sarcina în lucru (una singură)
T-019 — stratul `build_tools/` și build-ul PyInstaller local (plan M2, Task 1–2).

## Pasul următor exact
Execută Task 1 din `docs/superpowers/plans/2026-12-05-m2-executabile.md` (teste care pică în `tests/test_build_tools.py`), pe ramura `m2-executabile`. Metoda de execuție (subagent-driven sau nativ) o alege utilizatorul.

## Blocaje / întrebări deschise
- Numele colegilor pentru tabelul Echipa din README.
- De întrebat profesorul: rolurile publisher/subscriber par inversate în enunț (secțiunea 7 din spec).

## Ultimele lucruri făcute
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
