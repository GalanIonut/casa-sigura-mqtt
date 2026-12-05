# M2 — Executabile pentru demo (design)

**Data:** 2026-12-05 · **Stare:** aprobat de utilizator · **Versiune țintă:** v0.2.0

## De ce
La demo, colegii rulează câte o aplicație pe laptopul lor. Acum fiecare are nevoie de Python, `pip install` și (pe Mac) `python-tk`. Scopul M2: fiecare coleg descarcă un singur fișier și îl deschide, fără nicio instalare.

## Ce se schimbă la demo
- **Brokerul rămâne Mosquitto, pe Mac-ul utilizatorului** (deja instalat, Homebrew 2.1.4), pornit din folderul proiectului:
  `/opt/homebrew/sbin/mosquitto -c broker/mosquitto.conf -v`
  Pe același Mac rulează din cod și una dintre cele 4 aplicații.
- Ceilalți colegi primesc executabilul aplicației lor și se conectează la IP-ul Mac-ului.

## Obiective
- 4 executabile separate, câte unul per aplicație: Casa, Ușa, Tablou electric, Centrală.
- Pentru Windows (`.exe`, un singur fișier) și macOS (`.app`, livrat ca `.zip`).
- Construite automat de CI la un tag `v*` și atașate unui GitHub Release. Primul: v0.2.0.
- Fiecare executabil e verificat automat în CI: pornește și rămâne deschis.
- README: secțiune „Demo fără instalare” (descărcare, prima pornire, conectare la broker).

## Non-obiective
- Broker integrat în aplicație (rămâne în BACKLOG „Mai târziu”).
- Lansatorul împachetat (lansatorul rămâne pentru rularea din cod).
- Semnare de cod / notarizare Apple, installer, actualizare automată.
- Linux.

## Anti-obiective (ar fi eșec chiar dacă „merge tehnic”)
- Executabilele se comportă altfel decât aplicațiile rulate din cod (alte reguli, alte topicuri, altă configurație).
- Codul aplicațiilor se complică pentru împachetare (logica și GUI-ul rămân neatinse; dacă e nevoie de ceva, e un strat subțire separat).
- Colegii trebuie să facă pași nedocumentați ca să pornească aplicația.

## Constrângeri
- PyInstaller construiește doar pentru sistemul pe care rulează: `.exe` pe runner Windows, `.app` pe runner macOS.
- Aplicațiile nesemnate declanșează Windows SmartScreen („More info → Run anyway”) și macOS Gatekeeper (click dreapta → Open, sau System Settings → Privacy & Security → Open Anyway). Se documentează, nu se ocolește.
- CustomTkinter are fișiere de temă (JSON) care trebuie incluse explicit în pachet.
- Setările se salvează în `~/.casa_sigura.json` (deja în afara pachetului; merge și din `.app`, care e read-only).
- Runnerul `macos-latest` e Apple Silicon: `.app`-ul va fi arm64.

## Variante analizate
1. **4 executabile separate, broker Mosquitto pe Mac-ul utilizatorului** — ALEASĂ de utilizator. Cel mai puțin cod nou; fiecare coleg primește exact aplicația lui; brokerul rămâne cel testat de toată suita.
2. Un singur executabil cu lansator și broker integrat (amqtt) — respinsă: cere schimbarea lansatorului și un broker nou de validat; brokerul e oricum pe Mac-ul utilizatorului.
3. Mosquitto împachetat în aplicație — respinsă: pe Mac depinde de bibliotecile Homebrew, greu de inclus.

## Ce e decis
- Unealtă: **PyInstaller** (6.x), configurată în repo, reproductibilă local cu o singură comandă.
- Puncte de intrare: funcțiile `main()` existente din `casa_sigura/publisher/app.py` și `casa_sigura/subscribers/{usa,tablou,centrala}/app.py`, prin fișierele `__main__.py` existente, cu un strat subțire `build_tools/` (nu `packaging/`, care ar acoperi pachetul PyPI cu același nume), fără modificări în aplicații.
- Nume: `CasaSigura-Casa`, `CasaSigura-Usa`, `CasaSigura-Tablou`, `CasaSigura-Centrala` (fără diacritice în numele fișierelor).
- Windows: `--onefile --windowed`. macOS: `--windowed` (bundle `.app`), arhivat `.zip` cu `ditto` ca să păstreze atributele.
- CI: un workflow nou de release, declanșat de tag `v*` (și manual, `workflow_dispatch`, fără Release), pe `windows-latest` și `macos-latest`. Testele existente rămân în `ci.yml`, neschimbate.
- Verificare executabil în CI: pornește fiecare executabil, așteaptă ~10 s, verifică că procesul încă rulează (n-a crăpat la import/Tk), apoi îl oprește.
- Versiune: `0.2.0` în `pyproject.toml` și `casa_sigura/__init__.py`; CHANGELOG; tag `v0.2.0` doar cu aprobarea utilizatorului.

## Lăsat implementatorului
- Versiunea de Python folosită la build (recomandat 3.12 pe Windows, 3.14 pe macOS — cele deja verzi în CI).
- Iconițe (opțional; implicit cele PyInstaller).
- Detaliile verificării „pornește și rămâne deschis” pe fiecare OS (PowerShell `Start-Process` / rularea binarului din bundle pe macOS).
