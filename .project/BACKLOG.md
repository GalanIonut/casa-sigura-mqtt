# BACKLOG — casa-sigura-mqtt

> ID-uri `T-NNN`, niciodată refolosite. O singură sarcină `[~]` (în lucru) la un moment dat.
> `[ ]` de făcut · `[~]` în lucru · `[x]` gata · `[-]` abandonată (motivul în ATTEMPTS.md)

## M0 — Spec, milestones și fundația de calitate
- [x] T-001 Brainstorming → spec aprobat (varianta A)
- [x] T-002 Plan de implementare (`docs/superpowers/plans/2026-12-05-casa-sigura-mqtt.md`)
- [x] T-003 Alegere stack (D-001)
- [x] T-004 Inițializare stack (pachet `casa_sigura`, pytest)
- [x] T-005 Calitate automată: ruff + mypy + gitleaks în lefthook; CI pe 3 OS × 2 versiuni Python

## M1 — Aplicațiile complete (v0.1.0)
- [x] T-010 Fundație comună: config, topicuri, mesaje robuste, catalog consumatori
- [x] T-011 Logica Ușa / Tablou / Centrală + modelul Casei și scenariile demo
- [x] T-012 MqttLink: neblocant, reconectare, re-abonare, Last Will
- [x] T-013 GUI comun + cele 4 aplicații + lansator
- [x] T-014 Teste de integrare (broker real) și GUI (ferestre reale)
- [x] T-015 Verificare vizuală a ferestrelor; ajustări (scenarii sus, ferestre adaptate la ecran)
- [x] T-016 README final, CI verde, review final, merge în `main` + tag v0.1.0
- [x] T-017 Texte profesionale: fără emoticoane + rescriere cu Humanizer
- [x] T-018 Testul instabil `test_publisher_drives_all_three_controllers_end_to_end` (Windows CI): cauza găsită și reparată, CI verde 3 rulări (ramura `fix/test-e2e-instabil`)

## M2 — Executabile pentru demo (v0.2.0)
- [x] T-019 Stratul `build_tools/` + build PyInstaller local, verificat pe Mac (plan: Task 1–2)
- [x] T-020 Workflow de release Windows + macOS, cu verificarea executabilelor (plan: Task 3)
- [x] T-021 README „Demo fără instalare”, versiunea 0.2.0, CHANGELOG; release cu aprobare (plan: Task 4)

## M3 — Conformitate cu precizările (v0.3.0)
- [x] T-022 Publisher: moduri Simulare/Buclă/Manual + achiziție aleatoare
- [x] T-023 Widget-uri comune: LED, bargraf, waveform, imagini de stare
- [x] T-024 Subscriberi: LED-uri, imagini, grafice
- [x] T-025 Jurnal cu fiecare mesaj primit
- [x] T-026 Documentație, verificare vizuală, review, CI

## Mai târziu (idei noi — nu se încep până nu sunt mutate într-un milestone)
- Senzor de fum/gaz + al 5-lea subscriber.
- Autentificare/TLS pe broker.
- Istoric al valorilor (graficul Centralei acoperă acum doar ultimele 3 minute).
- Minore amânate din review-ul M3: culorile pânzelor nu urmează o schimbare de temă luminoasă/întunecată făcută cât rulează aplicația; legenda graficului arată valoarea limitată la -50…150 °C, fără să spună că e în afara domeniului; testele de mod apelează `set_mode` direct, nu prin comutator.
- Broker MQTT integrat în Python (fără instalare Mosquitto) și lansator împachetat (respinse pentru M2).
- Minore amânate din review-ul M2: filtrul `paths` din `release.yml` fără `casa_sigura/**`, `requirements.txt`, `pyproject.toml`; note de release goale dacă lipsește secțiunea din CHANGELOG; bundle id/versiune în Info.plist; teste pentru codurile de ieșire din `build.main()`/`smoke.main()`; verificarea de 10 s nu prinde excepțiile din callback-urile Tk.
