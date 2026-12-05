# Changelog — casa-sigura-mqtt

Format: [Keep a Changelog](https://keepachangelog.com/ro/1.1.0/) · [SemVer](https://semver.org/lang/ro/)

## [Unreleased]

## [0.3.0] - 2026-12-05
### Added
- Casa are trei moduri de lucru: Simulare (achiziție nouă cu valori aleatoare la fiecare interval, apoi publicare), Buclă (republicarea valorilor curente) și Manual (butoanele „Achiziție nouă” și „Publică acum”). Un scenariu demo trece Casa din Simulare în Buclă. În Manual, nici scenariile, nici reconectarea nu trimit valori; pleacă doar statusul casei.
- Elemente grafice desenate din cod, fără imagini: LED-uri, pictograme de stare (lacăt, ușă deschisă, flacără), bargraf și grafic în timp.
- Ușa: pictograma stării și LED-urile Încuiată, Ușă deschisă, Alarmă, Casa.
- Tablou electric: bargraf cu puterea totală față de limită, LED Suprasarcină și LED-uri pe fiecare consumator (pornit în casă, releu).
- Centrală: flacăra, LED-urile Arzător, Supraîncălzire, Date lipsă, Casa și graficul temperaturilor din ultimele 3 minute, cu pragurile.
- Jurnalul subscriberilor scrie fiecare mesaj primit; după scoaterea bifei „Toate mesajele primite” se mai scriu doar evenimentele.
- 204 teste.

### Changed
- Starea casei din subscriberi e un LED (verde online, roșu deconectată). Centrala nu mai afișează temperaturile ca text, pentru că le arată legenda graficului.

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
