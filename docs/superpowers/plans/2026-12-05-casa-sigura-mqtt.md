# Casa Sigură MQTT — plan de implementare

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 4 aplicații desktop Python (publisher „Casa” + subscriberii „Ușa”, „Tablou electric”, „Centrală”) care comunică prin MQTT și rulează identic pe Windows și macOS.

**Architecture:** pachet `casa_sigura` cu `common/` (config, topicuri, mesaje, client MQTT thread-safe, componente GUI comune), logică pură per aplicație (fără Tk, fără MQTT) și un strat GUI subțire CustomTkinter. Mesajele MQTT trec din thread-ul paho în GUI printr-o coadă, golită cu `after()`.

**Tech Stack:** Python ≥3.11, paho-mqtt 2.x, CustomTkinter 5.2, Mosquitto 2, pytest, ruff, mypy, GitHub Actions.

**Spec:** `docs/superpowers/specs/2026-12-05-casa-sigura-mqtt-design.md`

## Global Constraints
- Python `>=3.11`; dependențe runtime: `paho-mqtt>=2.1,<3`, `customtkinter>=5.2.2,<6`. Nimic altceva la runtime.
- Prefix implicit `idi13/casa1`, port implicit `1883`, host implicit `localhost`.
- Topicuri și payload-uri exact ca în spec §5.3 (chei JSON: `valoare`, `unitate`, `ts`, `pornit`, `putere_w`).
- Praguri implicite: ușă `30 s`; tablou `3500 W`, esențiali `{"frigider"}`; centrală `30 °C` ambient, `75 °C` apă, histerezis `2 °C`, timeout `60 s`.
- Consumatori: fier de călcat 2000 W, aragaz electric 1500 W, aer condiționat 1200 W, TV 150 W, frigider 150 W.
- Textele din interfață sunt în română, cu diacritice.
- Modulele `logic.py`/`model.py` nu importă `tkinter`, `customtkinter` sau `paho`.
- Fără căi specifice unui OS în cod; `pathlib` peste tot.

## Review Focus
1. **Închiderea normală a Casei:** Last Will nu se trimite la o deconectare curată. Casa trebuie să publice explicit `offline` (retain) înainte de deconectare. *Test:* `test_publisher_gui_close_publishes_offline`.
2. **Payload-uri invalide sau străine** pe topicuri (JSON greșit, tip greșit, NaN, putere negativă, venite din `mosquitto_pub` sau de la altă echipă): ignorate cu avertisment în jurnal, fără crash. *Teste:* `test_parse_*_rejects_*`, `test_*_controller_ignores_garbage`.
3. **Republicarea periodică a acelorași valori** nu re-declanșează acțiuni și nu anulează o acțiune manuală. Exemplu: ușa descuiată manual nu se re-încuie la fiecare mesaj periodic `prezenta=false`. *Teste:* `test_door_manual_unlock_survives_repeated_presence`, `test_panel_repeated_messages_emit_no_events`.
4. **Broker indisponibil, IP greșit sau broker repornit în timpul demo-ului:** GUI-ul nu îngheață, reconectarea e automată, iar abonările se refac. *Test:* `test_link_reconnects_and_resubscribes_after_broker_restart`.
5. **Input invalid în câmpuri** (port `abc`, host gol, prefix cu `#`/`+`, prag nenumeric): mesaj de validare, fără excepție. *Teste:* `test_validate_settings_*`, `test_parse_number_*`.

---

### Task 1: Fundație — pachet, config, topicuri, mesaje, evenimente
**Files:** `pyproject.toml`, `requirements.txt`, `requirements-dev.txt`, `casa_sigura/__init__.py`, `casa_sigura/common/{__init__,config,topics,messages,events,catalog}.py`, `tests/test_{config,topics,messages}.py`

**Interfaces — Produces:**
- `config.BrokerSettings(host: str="localhost", port: int=1883, prefix: str="idi13/casa1")`, `validate_settings(host: str, port: str, prefix: str) -> BrokerSettings` (aruncă `ValueError` cu mesaj în română), `load_settings(path: Path|None=None) -> BrokerSettings` (fișier lipsă sau corupt → valori implicite), `save_settings(s, path=None) -> None`. Calea implicită: `Path.home()/".casa_sigura.json"`.
- `config.parse_number(text: str, minimum: float, maximum: float, name: str) -> float` (aruncă `ValueError`).
- `topics.Topics(prefix)` cu atributele `ambient`, `apa_calda`, `usa`, `prezenta`, `status`, `consum_wildcard`, `temperatura_wildcard`, `all_wildcard`; metodele `consum(slug) -> str` și `consumer_from_topic(topic) -> str|None`.
- `messages`: `encode_reading(valoare, unitate=None, ts=None) -> bytes`, `encode_consumer(pornit, putere_w, ts=None) -> bytes`, `parse_float(payload) -> float|None`, `parse_bool(payload) -> bool|None`, `parse_door_open(payload) -> bool|None`, `parse_consumer(payload) -> ConsumerReading|None`, `parse_status_online(payload) -> bool|None`; `STATUS_ONLINE=b"online"`, `STATUS_OFFLINE=b"offline"`.
- `events.Event(level: Literal["info","warn","alarm"], text: str)`.
- `catalog.CONSUMERS: tuple[ConsumerSpec(slug, nume, putere_w), ...]`, `catalog.display_name(slug) -> str`.

- [ ] Teste: `test_topics_*` (construire topicuri, `consumer_from_topic`, prefix cu `/` la capete normalizat), `test_messages_roundtrip_*`, `test_parse_*_rejects_*` (JSON invalid, NaN, inf, string în loc de număr, putere negativă, bytes non-UTF-8), `test_validate_settings_*` (port `abc`, `0`, `70000`, host gol, prefix gol, prefix cu `#`/`+`), `test_load_settings_corrupt_file_returns_defaults`.
- [ ] Rulare → FAIL; implementare; rulare → PASS; ruff + mypy curate; commit.

### Task 2: Logica „Ușa”
**Files:** `casa_sigura/subscribers/usa/logic.py`, `tests/test_usa_logic.py`
**Produces:** `DoorController(open_alarm_s: float=30.0)` cu `locked: bool`, `alarm: bool`, `door_open: bool|None`, `present: bool|None`; `handle_message(topics, topic, payload, now) -> list[Event]`, `on_door(is_open, now)`, `on_presence(present, now)`, `tick(now)`, `unlock_manual(now)`, `set_open_alarm_s(s)`. Reacționează doar la **schimbări** de valoare.
- [ ] Teste: ușă închisă + absent → încuiat; ușă deschisă > 30 s → alarmă o singură dată; închiderea după alarmă → încuiat și alarma oprită; deschiderea → descuiat; `test_door_manual_unlock_survives_repeated_presence`; ignoră payload invalid.

### Task 3: Logica „Tablou electric”
**Files:** `casa_sigura/subscribers/tablou/logic.py`, `tests/test_tablou_logic.py`
**Produces:** `PanelController(max_power_w=3500, essentials={"frigider"}, auto_reconnect=False)`, `consumers: dict[str, ConsumerState(slug, putere_w, pornit, conectat)]`, `handle_message`, `on_consumer(slug, pornit, putere_w)`, `on_presence(present)`, `reconnect(slug) -> list[Event]` (refuz cu `warn` dacă ar reintroduce o cauză), `set_max_power_w`, `set_essential(slug, bool)`, `set_auto_reconnect(bool)`, `total_load_w() -> int`.
**Algoritm `_evaluate()`:** (1) absent → taie toți neesențialii conectați; (2) cât timp sarcina > max, taie consumatorul neesențial pornit și conectat cu puterea cea mai mare (egalitate → slug alfabetic); dacă rămân doar esențiali, emite o singură dată `warn`; (3) dacă `auto_reconnect` e activ și omul e prezent, reconectează consumatorii tăiați în ordine crescătoare a puterii, cât încap sub limită. Emite evenimente doar la schimbări.
- [ ] Teste: scenariul de suprasarcină din spec (fier + aragaz + AC + frigider = 4850 W → se taie fierul, 2850 W); absent → rămâne doar frigiderul; esențialul nu e tăiat niciodată; reconectare manuală refuzată la suprasarcină; auto-reconectare; `test_panel_repeated_messages_emit_no_events`.

### Task 4: Logica „Centrală”
**Files:** `casa_sigura/subscribers/centrala/logic.py`, `tests/test_centrala_logic.py`
**Produces:** `BoilerController(amb_max=30.0, water_max=75.0, hysteresis=2.0, timeout_s=60.0)`, `running: bool`, `reason: str`, `ambient`, `water`, `handle_message`, `on_ambient`, `on_water`, `on_house_status(online)`, `tick(now)`, setterii pragurilor.
**Reguli:** pornită ⇔ ambele citiri primite, casa nu e `offline`, nicio citire mai veche de timeout și nu e în supraîncălzire. Supraîncălzirea (`>` prag) rămâne activă până când **ambele** temperaturi ≤ `prag − histerezis`.
- [ ] Teste: start = oprită „așteaptă date”; pornire la date valide; 31 °C → oprită; 29 °C → tot oprită (histerezis); 28 °C → pornită; apă 76 °C → oprită; timeout → oprită „lipsă date”; `offline` → oprită; payload invalid ignorat.

### Task 5: Modelul publisher-ului
**Files:** `casa_sigura/publisher/model.py`, `tests/test_publisher_model.py`
**Produces:** `HouseState` (temperatură ambient 22.0, apă 50.0, ușă închisă, prezent, consumatori: frigider și TV porniți), `PublishSettings(interval_s=5, qos=1, retain=True, active=set(SENSORS))`, `SENSORS = ("ambient","apa_calda","usa","prezenta","consum")`, `OutMessage(topic, payload)`, `messages_for(state, settings, topics, sensors: Iterable[str]|None=None, now=None) -> list[OutMessage]` (doar senzorii activi), `SCENARIOS: dict[str, Callable[[HouseState], None]]` cu cheile `"Normal"`, `"Supraîncălzire"` (ambient 35, apă 85), `"Plecat de acasă"` (ușă închisă, absent), `"Suprasarcină"` (prezent, fier + aragaz + AC + frigider pornite).
- [ ] Teste: numărul și topicurile mesajelor; senzorii inactivi nu se publică; fiecare scenariu produce valori care declanșează controllerul corespunzător din Task 2–4 (test încrucișat).

### Task 6: Clientul MQTT comun (`MqttLink`)
**Files:** `casa_sigura/common/mqtt_link.py`, `tests/conftest.py` (fixture `broker`: pornește `mosquitto` pe un port liber cu config temporar; skip dacă binarul lipsește), `tests/test_mqtt_integration.py`
**Produces:** `MqttLink(role: str)`, `connect(settings, subscriptions: list[str], will: tuple[str, bytes]|None=None)` (nebrocant: `connect_async` + `loop_start`, `reconnect_delay_set(1, 5)`, client_id `f"{role}-{uuid8}"`), `disconnect()`, `publish(topic, payload, qos, retain) -> bool`, `connected: bool`, `poll() -> list[LinkEvent]` (`kind` ∈ `connected`/`disconnected`/`message`/`error`, plus `topic`, `payload`, `detail`). Re-abonare în `on_connect`.
- [ ] Teste: publicare → primire; retain pentru abonat târziu; Last Will la pierderea conexiunii; `test_link_reconnects_and_resubscribes_after_broker_restart`; host inexistent → eveniment `error`/`disconnected`, fără excepție și fără blocare.

### Task 7: GUI comun + cele 4 aplicații + lansator
**Files:** `casa_sigura/common/gui.py` (`BaseApp(ctk.CTk)` cu `ConnectionPanel`, `LogPanel`, `Indicator`, `house_status_label`, buclă `poll` la 100 ms, `tick` la 1 s, `on_close`), `casa_sigura/publisher/{app,__main__}.py`, `casa_sigura/subscribers/{usa,tablou,centrala}/{app,__main__}.py`, `casa_sigura/{launcher,__main__}.py`, `tests/test_gui.py`
- [ ] Teste GUI (skip fără display): fiecare fereastră se construiește și se închide; cu broker real, scenariul Casei ajunge pe `prefix/#`; `test_publisher_gui_close_publishes_offline`; fiecare subscriber GUI primește mesaje și își schimbă indicatorul; câmpurile invalide afișează eroare.

### Task 8: CI, lefthook, documentație, release
**Files:** `.github/workflows/ci.yml` (matrice `ubuntu`/`windows`/`macos` × Python `3.11`/`3.14`; Mosquitto prin apt, choco sau brew; `xvfb-run` pe Linux; ruff, mypy, pytest), `lefthook.yml`, `README.md`, `CLAUDE.md`, `.project/*`, `CHANGELOG.md`
- [ ] CI verde pe toate cele 6 joburi; README verificat urmând pașii pe Mac; review final; tag `v0.1.0` după merge (cu aprobare).
