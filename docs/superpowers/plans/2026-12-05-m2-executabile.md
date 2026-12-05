# M2 — Executabile pentru demo · Plan de implementare

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 4 executabile (Casa, Ușa, Tablou, Centrală) pentru Windows și macOS, construite de CI și publicate într-un GitHub Release, ca la demo colegii să nu instaleze nimic.

**Architecture:** Un strat subțire `build_tools/` lângă aplicații: lista celor 4 aplicații, o funcție pură care dă argumentele PyInstaller, un script de build și o verificare „pornește și rămâne deschis”. Punctele de intrare sunt fișierele `__main__.py` existente. Un workflow nou, `release.yml`, construiește pe Windows și macOS. Codul aplicațiilor nu se schimbă.

**Tech Stack:** Python ≥3.11, PyInstaller 6.x, CustomTkinter, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-05-m2-executabile-design.md`

## Global Constraints
- Nume executabile: `CasaSigura-Casa`, `CasaSigura-Usa`, `CasaSigura-Tablou`, `CasaSigura-Centrala` (fără diacritice).
- Windows: `--onefile --windowed` → `dist/<Nume>.exe`. macOS: `--windowed` → `dist/<Nume>.app`, livrat ca `<Nume>-macos.zip` (arhivat cu `ditto -c -k --keepParent`).
- CustomTkinter se include cu `--collect-data customtkinter`.
- Folderul se numește `build_tools/`, NU `packaging/` (ar acoperi pachetul PyPI `packaging`, de care depind pip și pytest).
- Fără modificări în `casa_sigura/` în afară de `__version__` (logica și GUI-ul rămân neatinse).
- Brokerul rămâne Mosquitto pe Mac-ul utilizatorului; aplicațiile se conectează ca acum.
- `ci.yml` rămâne neschimbat; testele existente (170) rămân verzi.
- `ruff check .`, `ruff format --check .`, `mypy` acoperă și `build_tools/`.
- Tag `v0.2.0` și Release doar cu aprobarea utilizatorului.

## Review Focus
1. Executabilul pornește, dar crapă la primul ecran din cauza fișierelor de temă CustomTkinter lipsă → verificarea de 10 s (Task 2, Task 3) rulează pe executabilul construit, nu pe cod.
2. Pe macOS se verifică binarul din `<Nume>.app/Contents/MacOS/<Nume>`, nu `.app`-ul → `executable_path()` testat pentru ambele sisteme (Task 1).
3. Un executabil care se închide imediat cu cod 0 (de ex. `main()` neapelat) e eșec, nu succes → test în Task 1.
4. Folder de lucru cu spații sau diacritice la coleg (ex. `Descărcări`) → executabilul nu depinde de calea curentă; setările merg în `~/.casa_sigura.json` (verificare manuală în Task 2).
5. Arhiva `.zip` de pe macOS pierde bitul de execuție dacă e făcută cu `zip` simplu → `ditto`, verificat prin dezarhivare + rulare în CI (Task 3).

---

## Fișiere
- Create: `build_tools/__init__.py` (gol)
- Create: `build_tools/apps.py` — lista aplicațiilor, argumentele PyInstaller, calea executabilului.
- Create: `build_tools/smoke.py` — pornește un executabil și verifică că rămâne deschis (`python -m build_tools.smoke <cale>`).
- Create: `build_tools/build.py` — construiește cele 4 executabile (`python -m build_tools.build`).
- Create: `requirements-build.txt` — `-r requirements.txt` + `pyinstaller>=6.10,<7`.
- Create: `tests/test_build_tools.py`
- Create: `.github/workflows/release.yml`
- Modify: `pyproject.toml` (mypy/ruff includ `build_tools`, versiune), `casa_sigura/__init__.py` (versiune), `README.md`, `CHANGELOG.md`, `.gitignore` (`build/`, `dist/`, `*.spec`).

---

### Task 1: Stratul `build_tools/` (listă, argumente PyInstaller, verificare) · T-019

**Files:**
- Create: `build_tools/__init__.py`, `build_tools/apps.py`, `build_tools/smoke.py`
- Test: `tests/test_build_tools.py`

**Interfaces:**
- Produces (`build_tools/apps.py`):
  - `@dataclass(frozen=True) class PackagedApp: name: str; entry: Path` (cale relativă la rădăcina repo-ului)
  - `APPS: tuple[PackagedApp, ...]` — exact 4, în ordinea Casa, Usa, Tablou, Centrala; `entry` = `casa_sigura/publisher/__main__.py`, `casa_sigura/subscribers/usa/__main__.py`, `casa_sigura/subscribers/tablou/__main__.py`, `casa_sigura/subscribers/centrala/__main__.py`.
  - `ROOT: Path` — rădăcina repo-ului.
  - `def pyinstaller_args(app: PackagedApp, platform: str) -> list[str]` — `platform` e `"win32"` sau `"darwin"`; altceva → `ValueError`.
  - `def executable_path(dist: Path, app: PackagedApp, platform: str) -> Path`
- Produces (`build_tools/smoke.py`):
  - `class SmokeError(Exception)`
  - `def check_stays_open(cmd: list[str], seconds: float = 10.0) -> None` — `SmokeError` dacă procesul s-a terminat (cu orice cod) înainte de `seconds`; altfel îl oprește (`terminate`, apoi `kill` după 5 s).
  - `def main(argv: list[str] | None = None) -> int` — 0 = ok, 1 = eșec (mesajul pe stderr).

- [ ] **Step 1: Teste care pică** în `tests/test_build_tools.py`:
  - `test_apps_are_the_four_with_existing_entries`: `[a.name for a in APPS] == ["CasaSigura-Casa", "CasaSigura-Usa", "CasaSigura-Tablou", "CasaSigura-Centrala"]`; fiecare `ROOT / a.entry` există.
  - `test_windows_args_onefile_windowed`: `pyinstaller_args(APPS[1], "win32")` conține `"--onefile"`, `"--windowed"`, `"--noconfirm"`, `"--name"` urmat de `"CasaSigura-Usa"`, `"--collect-data"` urmat de `"customtkinter"`; ultimul argument e `str(ROOT / APPS[1].entry)`.
  - `test_macos_args_bundle_not_onefile`: `"darwin"` → `"--windowed"` prezent, `"--onefile"` absent.
  - `test_unknown_platform_rejected`: `pyinstaller_args(APPS[0], "linux")` → `ValueError`.
  - `test_executable_path_per_platform`: `executable_path(Path("dist"), APPS[0], "win32") == Path("dist/CasaSigura-Casa.exe")`; `"darwin"` → `Path("dist/CasaSigura-Casa.app/Contents/MacOS/CasaSigura-Casa")`.
  - `test_smoke_passes_for_long_running_process`: `check_stays_open([sys.executable, "-c", "import time; time.sleep(30)"], seconds=1)` nu ridică.
  - `test_smoke_fails_for_process_that_exits_cleanly`: `[sys.executable, "-c", "pass"]`, `seconds=1` → `SmokeError`.
  - `test_smoke_fails_for_crash_and_reports_output`: `[sys.executable, "-c", "raise SystemExit('boom')"]`, `seconds=1` → `SmokeError` cu `"boom"` în mesaj.
- [ ] **Step 2:** `.venv/bin/python -m pytest tests/test_build_tools.py -v` → FAIL (`ModuleNotFoundError: build_tools`).
- [ ] **Step 3:** Implementează `apps.py` și `smoke.py` după interfețe. `check_stays_open`: `subprocess.Popen(cmd, stdout=PIPE, stderr=STDOUT)` + `proc.wait(timeout=seconds)`; dacă revine înainte de timeout → `SmokeError` cu codul și ultimele ~2000 de caractere din output.
- [ ] **Step 4:** testele trec; toată suita, `ruff check .`, `ruff format --check .`, `mypy` verzi (adaugă `build_tools` în configurația mypy dacă lista de fișiere e explicită).
- [ ] **Step 5: Commit** `feat(build): lista aplicațiilor, argumente PyInstaller și verificarea de pornire (T-019)`.

### Task 2: Build local + verificare pe Mac · T-019

**Files:**
- Create: `build_tools/build.py`, `requirements-build.txt`
- Modify: `.gitignore` (`build/`, `dist/`, `*.spec`)

**Interfaces:**
- Consumes: `APPS`, `ROOT`, `pyinstaller_args`, `executable_path`, `check_stays_open` (Task 1).
- Produces: `def build(app: PackagedApp) -> Path` (calea executabilului); `python -m build_tools.build [--only NUME]` construiește în `ROOT/dist` pentru `sys.platform`, apoi rulează `check_stays_open` pe fiecare și iese cu cod ≠ 0 la primul eșec; tipărește `OK <Nume>` pentru fiecare reușită.

- [ ] **Step 1:** `build()` apelează `PyInstaller.__main__.run(pyinstaller_args(app, sys.platform))` cu `cwd` = `ROOT`.
- [ ] **Step 2:** `.venv/bin/python -m pip install -r requirements-build.txt`, apoi `.venv/bin/python -m build_tools.build` pe Mac → 4 `.app` în `dist/` și 4 linii `OK <Nume>`.
- [ ] **Step 3 (manual, Review Focus 1 și 4):** pornește Mosquitto (`/opt/homebrew/sbin/mosquitto -c broker/mosquitto.conf -v`); deschide `dist/CasaSigura-Casa.app` și `dist/CasaSigura-Usa.app` cu dublu-click, conectează-le la `localhost`, aplică scenariul „Plecat de acasă” → Ușa se încuie. Copiază un `.app` într-un folder cu spații și diacritice și repetă pornirea.
- [ ] **Step 4:** ruff, mypy, toată suita verzi. **Commit** `feat(build): build PyInstaller pentru cele 4 aplicații (T-019)`.

### Task 3: Workflow de release (Windows + macOS) · T-020

**Files:**
- Create: `.github/workflows/release.yml`

**Interfaces:**
- Consumes: `python -m build_tools.build`, `python -m build_tools.smoke` (Task 1–2).
- Produces: artefacte `CasaSigura-<App>.exe` (×4) și `CasaSigura-<App>-macos.zip` (×4); la tag `v*`, un GitHub Release cu toate 8.

- [ ] **Step 1:** Declanșatori: `push` pe tag `v*`; `push` pe orice ramură cu `paths: [build_tools/**, requirements-build.txt, .github/workflows/release.yml]`; `workflow_dispatch`. `permissions: contents: write` doar pe jobul de release.
- [ ] **Step 2:** Job `build`, matrice `windows-latest` (Python 3.12) și `macos-latest` (Python 3.14): checkout, setup-python, `pip install -r requirements-build.txt`, `python -m build_tools.build`. Pe macOS: pentru fiecare `.app`, `ditto -c -k --keepParent dist/<Nume>.app dist/<Nume>-macos.zip`, dezarhivare într-un folder temporar, apoi `python -m build_tools.smoke <tmp>/<Nume>.app/Contents/MacOS/<Nume>`. `actions/upload-artifact` cu `.exe`-urile, respectiv `.zip`-urile.
- [ ] **Step 3:** Job `release` (`needs: build`, `if: startsWith(github.ref, 'refs/tags/v')`): descarcă artefactele, `gh release create "$GITHUB_REF_NAME" <8 fișiere> --title "$GITHUB_REF_NAME" --notes "<secțiunea versiunii din CHANGELOG>"`.
- [ ] **Step 4:** Push pe ramură → workflow-ul rulează (filtrul `paths`), verde pe ambele sisteme, 8 fișiere în artefacte, fără Release.
- [ ] **Step 5: Commit** `ci: build și release pentru executabile (T-020)`.

### Task 4: README, versiune 0.2.0, CHANGELOG · T-021

**Files:**
- Modify: `README.md`, `CHANGELOG.md`, `pyproject.toml` (`version = "0.2.0"`), `casa_sigura/__init__.py` (`__version__ = "0.2.0"`)

- [ ] **Step 1:** README, secțiune nouă „Demo fără instalare”, înainte de instalarea din cod:
  - de unde se descarcă (pagina Releases; numele fișierului per aplicație și sistem);
  - prima pornire: Windows SmartScreen „More info → Run anyway”; macOS: dezarhivează, click dreapta → Open (sau System Settings → Privacy & Security → Open Anyway); `.app` e pentru Mac cu Apple Silicon;
  - conectarea: host = IP-ul Mac-ului cu brokerul, port 1883; comanda de pornire a brokerului și `ipconfig getifaddr en0`;
  - scenariul de demo existent rămâne; laptopurile 2–4 pot folosi executabilele.
- [ ] **Step 2:** CHANGELOG `[Unreleased]` → `[0.2.0] - <data>`, cu „Added: executabile Windows/macOS pentru cele 4 aplicații, publicate la fiecare release”. Versiunea 0.2.0 în cele două fișiere.
- [ ] **Step 3:** toată suita, ruff, mypy verzi. **Commit** `docs: demo fără instalare, versiunea 0.2.0 (T-021)`.
- [ ] **Step 4 (cu aprobarea utilizatorului):** merge `m2-executabile` → `main` (`--no-ff`), tag `v0.2.0`, push → jobul de release publică cele 8 fișiere. Verificare: `gh release view v0.2.0` listează 8 fișiere.
