# Changelog — casa-sigura-mqtt

Format: [Keep a Changelog](https://keepachangelog.com/ro/1.1.0/) · [SemVer](https://semver.org/lang/ro/)

## [Unreleased]

## [0.2.0] - 2026-12-05
### Added
- Executabile pentru demo, fără instalare: Casa, Ușa, Tablou electric și Centrală, pentru Windows (`.exe`) și macOS (`.app` în `.zip`), construite și verificate în CI și publicate la fiecare release.

### Fixed
- Teste GUI cu broker instabile (în special pe Windows): gunoiul Tk al ferestrelor închise se colectează acum pe thread-ul principal după fiecare test, nu pe thread-ul paho al testului următor (blocaj de până la zeci de secunde). Test de regresie nou.

### Changed
- Texte profesionale: fără emoticoane; README, spec și mesajele din aplicații rescrise mai clar (titluri, regulile Ușii, mesaje fără semne de exclamare).

## [0.1.0] - 2026-12-05
### Added
- Publisher „Casa”: senzori simulați (temperatură ambientală/apă caldă, ușă, prezență, 5 consumatori), interval/QoS/retain/senzori activi, scenarii demo, Last Will + `offline` la închidere.
- Subscriber „Ușa”: încuiere automată când nu e nimeni acasă, alarmă ușă lăsată deschisă, descuiere/încuiere manuală.
- Subscriber „Tablou electric”: deconectare la suprasarcină (cel mai mare primul) și a consumatorilor porniți la plecarea din casă, consumatori esențiali, reconectare manuală/automată.
- Subscriber „Centrală”: oprire la supraîncălzire cu histerezis, fail-safe la lipsă date sau casă deconectată.
- Client MQTT comun neblocant cu reconectare și re-abonare; lansator cu 4 butoane.
- 169 de teste (logică, broker Mosquitto real, ferestre reale); CI pe macOS/Linux × Python 3.11/3.14 și Windows × 3.12/3.14.
- Validare strictă a host-ului; `connected` anunțat după confirmarea abonărilor; deconectare fără blocarea ferestrei.

## [0.0.0] - 2026-12-05
### Added
- Scheletul proiectului din `_workflow`.
