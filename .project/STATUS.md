# STATUS — casa-sigura-mqtt

> Citit PRIMUL la fiecare sesiune. Rescris la fiecare `/done-task` și `/handoff`. Maxim ~60 de rânduri.

**Actualizat:** 2026-12-05
**Versiune curentă:** v0.1.0
**Ramura:** fix/test-e2e-instabil (din `texte-profesionale`)

## Milestone activ
Niciunul — M1 `GATA` (v0.1.0). Următorul milestone se alege cu utilizatorul.

## Sarcina în lucru (una singură)
T-018 — testul instabil `test_publisher_drives_all_three_controllers_end_to_end`. Cauza e găsită și reparată (gunoiul Tk era finalizat pe un thread paho; vezi D-004). Fix-ul e comis pe `fix/test-e2e-instabil`, cu verde local: 170 de teste, ruff și mypy.

## Pasul următor exact
Verifică cele 3 rulări CI consecutive pe `fix/test-e2e-instabil` (run 47519842723, attempt 1–3). Dacă sunt verzi pe toate joburile, bifează T-018 în BACKLOG și comite `.project/`. Merge în `main` doar cu aprobarea utilizatorului (după `texte-profesionale`, care așteaptă și ea aprobarea).

## Blocaje / întrebări deschise
- Numele colegilor pentru tabelul Echipa din README.
- De întrebat profesorul: rolurile publisher/subscriber par inversate în enunț (secțiunea 7 din spec).

## Ultimele lucruri făcute
- 2026-12-05: T-018 — cauza testelor cu broker instabile găsită (GC pe thread paho + `Font.__del__`), reparată în teste; 0 blocaje MQTT în 16 iterații Windows.
- 2026-12-05: T-017 gata — README, spec și textele din interfață rescrise cu Humanizer; review APROBAT; 169 de teste, ruff și mypy verzi.
- 2026-12-05: demo complet rulat pe Mac (toți pașii din README OK); emoticoanele scoase din aplicații, README și spec.
- 2026-12-05: merge `m1-aplicatii` → `main` (`--no-ff`), tag v0.1.0, cu aprobarea utilizatorului.
- 2026-12-05: review final reparat (6 constatări), 169 de teste; CI verde pe toate cele 6 joburi, 3 rulări consecutive.
- 2026-12-05: cele 4 aplicații + lansator implementate; ~150 de teste (logică, broker real, GUI real); CI pe 3 OS.
- 2026-12-05: verificare vizuală pe Mac; bara de scenarii mutată sus; ferestrele se adaptează la ecran.
- 2026-12-05: proiect creat din `_workflow` (v0.0.0); spec; README; repo public GitHub `casa-sigura-mqtt`.
