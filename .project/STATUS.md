# STATUS — casa-sigura-mqtt

> Citit PRIMUL la fiecare sesiune. Rescris la fiecare `/done-task` și `/handoff`. Maxim ~60 de rânduri.

**Actualizat:** 2026-12-05
**Versiune curentă:** v0.1.0
**Ramura:** texte-profesionale

## Milestone activ
Niciunul — M1 `GATA` (v0.1.0). Următorul milestone se alege cu utilizatorul.

## Sarcina în lucru (una singură)
T-017 — texte profesionale: emoticoane scoase; README, textele din interfață și spec-ul rescrise cu Humanizer (comis). Se așteaptă verdictul agentului `reviewer`.

## Pasul următor exact
Citește verdictul review-ului pe commitul de rescriere T-017. Dacă cere modificări: repară, rulează teste + lint + mypy, comite. Apoi pașii 4–6 din `/done-task` (BACKLOG `[x]`, CHANGELOG, SESSION-LOG, push, CI). Merge `texte-profesionale` → `main` doar cu aprobarea utilizatorului.

## Blocaje / întrebări deschise
- Numele colegilor pentru tabelul Echipa din README.
- De întrebat profesorul: rolurile publisher/subscriber par inversate în enunț (secțiunea 7 din spec).

## Ultimele lucruri făcute
- 2026-12-05: README, spec și textele din interfață rescrise cu Humanizer (fără linii de pauză ca legătură, fără săgeți, fără bold decorativ); 169 de teste, ruff și mypy verzi.
- 2026-12-05: demo complet rulat pe Mac (toți pașii din README OK); emoticoanele scoase din aplicații, README și spec.
- 2026-12-05: merge `m1-aplicatii` → `main` (`--no-ff`), tag v0.1.0, cu aprobarea utilizatorului.
- 2026-12-05: review final reparat (6 constatări), 169 de teste; CI verde pe toate cele 6 joburi, 3 rulări consecutive.
- 2026-12-05: cele 4 aplicații + lansator implementate; ~150 de teste (logică, broker real, GUI real); CI pe 3 OS.
- 2026-12-05: verificare vizuală pe Mac; bara de scenarii mutată sus; ferestrele se adaptează la ecran.
- 2026-12-05: proiect creat din `_workflow` (v0.0.0); spec; README; repo public GitHub `casa-sigura-mqtt`.
