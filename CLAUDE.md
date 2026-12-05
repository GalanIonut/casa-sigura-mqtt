# casa-sigura-mqtt

Acest proiect urmează `~/Projects/_workflow/WORKFLOW.md`.

## La începutul fiecărei sesiuni
1. Citește `.project/STATUS.md` (e injectat automat de hook, dar verifică).
2. Confirmă cu git că starea e cea scrisă (ramura, arborele de lucru curat).
3. Continuă de la „Pasul următor exact”. Nimic altceva.

## Reguli scurte
- O singură sarcină în lucru. Idei noi → BACKLOG „Mai târziu”.
- 3 încercări eșuate → ATTEMPTS.md + agentul `debugger` sau întrebare.
- Nu închide sesiunea cu cod necomis sau STATUS vechi (`/handoff`).
- Modele: `planner`/`reviewer`/`debugger` = opus · `implementer` = sonnet · `scout` = haiku.
- Proiectul e independent: nu citi și nu refolosi alte proiecte din `~/Projects`.

## Comenzi de rulare
- Instalare: `python3 -m venv .venv && .venv/bin/python -m pip install -r requirements-dev.txt`
- Broker LAN: `/opt/homebrew/sbin/mosquitto -c broker/mosquitto.conf -v`
- Lansator: `.venv/bin/python -m casa_sigura` · aplicații: `-m casa_sigura.publisher`, `-m casa_sigura.subscribers.{usa,tablou,centrala}`
- Teste: `.venv/bin/python -m pytest` (pornesc singure Mosquitto; testele GUI deschid ferestre)
- Lint/format/tipuri: `.venv/bin/ruff check . && .venv/bin/ruff format --check . && .venv/bin/mypy`

## Reguli de arhitectură
- `logic.py`/`model.py` nu importă tkinter/customtkinter/paho — logică pură, testată direct.
- Thread-ul paho nu atinge GUI-ul: evenimente prin `MqttLink.poll()` din `after()`.
- Nu folosi în ferestre atribute cu nume de metode Tk (`state`, `title`, `config`…) — `self.state` a stricat CustomTkinter.
- Pe macOS cu Tk 9.1: un `tk.Tk()` distrus urmat de `CTk()` în același proces crapă (bug Tk) — în teste verificarea de afișaj rulează în subproces.
