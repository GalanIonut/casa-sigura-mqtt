# 🏠 Casa Sigură MQTT

Aplicație IoT pentru **asigurarea securității locuinței**, realizată prin protocolul **MQTT**.
Proiect la disciplina *Internetul Dispozitivelor Inteligente (IDI)*, **tema 13**.

[![CI](https://github.com/GalanIonut/casa-sigura-mqtt/actions/workflows/ci.yml/badge.svg)](https://github.com/GalanIonut/casa-sigura-mqtt/actions/workflows/ci.yml)
Testat automat pe **Windows** (Python 3.12 și 3.14), **macOS și Linux** (Python 3.11 și 3.14), cu un broker Mosquitto real.

---

## Ce face

O „casă” simulată publică valorile senzorilor. Trei dispozitive de siguranță, fiecare pe alt laptop, le primesc și reacționează automat:

| Aplicație | Rol MQTT | Ce face |
|---|---|---|
| **🏠 Casa** | publisher | Panou cu senzori simulați: temperatura camerei, temperatura apei calde, ușa, prezența în casă, consumatorii electrici. Setezi valorile din interfață, apoi intervalul de publicare, QoS, retain și ce senzori sunt activi. Are butoane de scenarii demo. |
| **🚪 Ușa** | subscriber | Încuie automat ușa când e închisă și nu e nimeni acasă. Dă alarmă dacă ușa rămâne deschisă prea mult, apoi se încuie imediat ce se închide. Are butoane manuale „Descuie”/„Încuie”. |
| **⚡ Tablou electric** | subscriber | Deconectează automat consumatorii la suprasarcină (întâi pe cel mai mare) sau, când pleacă toată lumea, pe cei porniți. Consumatorii esențiali (implicit frigiderul) nu sunt tăiați. Reconectarea e manuală sau automată. |
| **🔥 Centrală** | subscriber | Oprește centrala dacă temperatura ambientală (> 30 °C) sau a apei calde (> 75 °C) depășește pragul. Repornește cu histerezis. Se oprește și dacă nu mai primește date sau dacă se deconectează casa (fail-safe). |

Fiecare subscriber are praguri setabile din interfață, un indicator mare de stare, starea casei (online/offline) și un jurnal de evenimente.

## Arhitectură

```mermaid
flowchart LR
    P["🏠 Casa<br/>(publisher)"] -- MQTT --> B[("Broker<br/>Mosquitto :1883")]
    B -- "usa/stare, prezenta, status" --> U["🚪 Ușa"]
    B -- "consum/+, prezenta, status" --> T["⚡ Tablou electric"]
    B -- "temperatura/#, status" --> C["🔥 Centrală"]
```

Comunicarea este **unidirecțională**: casa publică, dispozitivele ascultă și reacționează local.

### Topicuri

Prefix implicit: `idi13/casa1`, configurabil din interfață.

| Topic | Exemplu de mesaj |
|---|---|
| `idi13/casa1/temperatura/ambient` | `{"valoare": 23.5, "unitate": "C", "ts": "2026-12-05T12:00:00"}` |
| `idi13/casa1/temperatura/apa_calda` | `{"valoare": 55.0, "unitate": "C", "ts": "..."}` |
| `idi13/casa1/usa/stare` | `{"valoare": "deschisa", "ts": "..."}` |
| `idi13/casa1/prezenta` | `{"valoare": false, "ts": "..."}` |
| `idi13/casa1/consum/<nume>` | `{"pornit": true, "putere_w": 2000, "ts": "..."}` |
| `idi13/casa1/status` | `online` / `offline` (Last Will) |

Concepte MQTT folosite, utile la prezentare:
- **Retain:** un subscriber pornit mai târziu primește imediat ultima valoare.
- **QoS 0/1/2:** se alege din interfața Casei.
- **Last Will:** dacă aplicația Casa „cade”, brokerul anunță singur `offline`. La o închidere normală, Casa trimite ea `offline`.
- **Wildcard-uri:** `+` și `#`.

---

## Instalare

Merge pe **Windows** și **macOS** cu același cod.

### 1. Python 3.11 sau mai nou

- **Windows:** instalează ultima versiune de pe [python.org](https://www.python.org/downloads/) (minim 3.12). La instalare bifează **„Add python.exe to PATH”**. Tkinter (interfața grafică) este inclus.
- **macOS:** cel mai simplu e installerul de pe [python.org](https://www.python.org/downloads/), care include Tkinter. Dacă folosești Python din Homebrew, instalează și Tkinter-ul potrivit versiunii, de exemplu `brew install python-tk@3.14`. Fără el apare eroarea `No module named '_tkinter'`.

### 2. Codul și dependențele

**Windows (PowerShell sau Command Prompt):**
```powershell
git clone https://github.com/GalanIonut/casa-sigura-mqtt.git
cd casa-sigura-mqtt
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```
> Folosim direct `.venv\Scripts\python`, fără `Activate.ps1`, ca să evităm eroarea de „execution policy” din PowerShell.

**macOS (Terminal):**
```bash
git clone https://github.com/GalanIonut/casa-sigura-mqtt.git
cd casa-sigura-mqtt
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

### 3. Brokerul MQTT (Mosquitto)

Brokerul rulează pe **un singur laptop**. Ceilalți se conectează la el prin IP. Pentru testat singur, rulează-l local și folosește `localhost`.

> ⚠️ Mosquitto 2.x ascultă implicit **doar pe localhost**. Pentru rețea folosește configul din repo: [`broker/mosquitto.conf`](broker/mosquitto.conf).

**macOS:**
```bash
brew install mosquitto
/opt/homebrew/sbin/mosquitto -c broker/mosquitto.conf -v
```

**Windows:**
1. Instalează Mosquitto de pe [mosquitto.org/download](https://mosquitto.org/download/) (installerul pe 64 de biți).
2. Pornește-l din folderul proiectului:
   ```powershell
   & "C:\Program Files\mosquitto\mosquitto.exe" -c broker\mosquitto.conf -v
   ```
   Dacă apare că portul 1883 e ocupat, serviciul Windows „Mosquitto Broker” rulează deja, dar doar local. Oprește-l din *Services* sau cu `net stop mosquitto` ca Administrator, apoi rulează comanda de mai sus.
3. Permite portul 1883 în firewall, o singură dată, din PowerShell **ca Administrator**:
   ```powershell
   netsh advfirewall firewall add rule name="Mosquitto MQTT" dir=in action=allow protocol=TCP localport=1883
   ```
   Rețeaua Wi-Fi trebuie să fie setată ca **Private**, nu Public (*Settings → Network & Internet → Wi-Fi → proprietățile rețelei*).

**IP-ul laptopului cu broker:** pe macOS `ipconfig getifaddr en0`, pe Windows `ipconfig` (linia *IPv4 Address*).

---

## Rulare

Cel mai simplu e **lansatorul**: o fereastră cu 4 butoane, câte unul pentru fiecare aplicație.

```bash
.venv/bin/python -m casa_sigura          # macOS
.venv\Scripts\python -m casa_sigura      # Windows
```

Sau direct, fiecare aplicație (pe Windows înlocuiește `.venv/bin/python` cu `.venv\Scripts\python`):

```bash
.venv/bin/python -m casa_sigura.publisher              # 🏠 Casa
.venv/bin/python -m casa_sigura.subscribers.usa        # 🚪 Ușa
.venv/bin/python -m casa_sigura.subscribers.tablou     # ⚡ Tablou electric
.venv/bin/python -m casa_sigura.subscribers.centrala   # 🔥 Centrală
```

În fiecare fereastră scrie IP-ul brokerului (sau `localhost`) și apasă **Conectare**. Ultimele setări sunt ținute minte în `~/.casa_sigura.json`. Toate aplicațiile trebuie să aibă **același prefix**.

**Verificare rapidă a brokerului,** fără aplicații: afișează tot ce circulă pe topicurile proiectului.
```bash
mosquitto_sub -h <IP_BROKER> -t "idi13/#" -v
```

### Testat individual, de acasă
- **Pe un singur laptop:** pornește brokerul local, apoi toate cele 4 aplicații cu `localhost`.
- **Fără Mosquitto instalat** (necesită internet): folosește brokerul public de test `test.mosquitto.org`, port `1883`, cu un **prefix unic**, ex. `idi13/echipa-mea`, ca să nu primești datele altora.

## Scenariu de demo (4 laptopuri)

1. Laptopul 1 pornește brokerul și **Casa**. Laptopurile 2–4 pornesc câte un subscriber. Toți se conectează la IP-ul laptopului 1.
2. **Supraîncălzire** (buton în Casa): Centrala trece pe ⛔ **OPRITĂ**. La **Normal** repornește.
3. **Plecat de acasă:** Ușa se 🔒 **încuie**, Tabloul taie tot ce e pornit, în afară de frigider (aici televizorul). Ce pornește cât nu e nimeni acasă e tăiat imediat.
4. **Suprasarcină** (fier + aragaz + aer condiționat + frigider = 4850 W > 3500 W): Tabloul deconectează fierul de călcat (cel mai mare) și rămân 2850 W.
5. **Ușă lăsată deschisă:** deschide ușa din Casa și așteaptă pragul (30 s; se poate micșora din Ușa). Apare alarma.
6. **Casa pică:** închide fereastra Casa. Toți subscriberii afișează „Casa: DECONECTATĂ”, iar centrala se oprește preventiv.

**Plan B** dacă rețeaua facultății blochează conexiunile între laptopuri: hotspot de pe un telefon, cu toate laptopurile conectate la el.

## Probleme frecvente

| Simptom | Cauză / soluție |
|---|---|
| `No module named '_tkinter'` (macOS) | Python din Homebrew fără Tk: `brew install python-tk@3.X` (versiunea ta), sau Python de pe python.org. |
| „Nu mă pot conecta la …” doar de pe alte laptopuri | Brokerul nu a fost pornit cu `-c broker/mosquitto.conf`, firewall-ul Windows blochează portul 1883, sau rețeaua e „Public”. |
| „Nu mă pot conecta” nici local | Brokerul nu rulează. Pornește-l (pasul 3). |
| Subscriberul e conectat, dar nu primește nimic | Prefixul diferă între aplicații. |
| Eroare la `Activate.ps1` | Nu e nevoie de activare; folosește `.venv\Scripts\python ...`. |
| Pe Windows `py` nu există | Folosește `python` în loc de `py`, sau reinstalează Python bifând „Add to PATH”. |

---

## Echipa

| Membru | Partea |
|---|---|
| _Student 1_ | modulul comun + publisher „Casa” + broker |
| _Student 2_ | subscriber „Ușa” |
| _Student 3_ | subscriber „Tablou electric” |
| _Student 4_ | subscriber „Centrală” |

## Structura proiectului

```
casa_sigura/
  __main__.py         lansatorul (python -m casa_sigura)
  common/             configurare, topicuri, mesaje, client MQTT, componente GUI comune
  publisher/          aplicația „Casa”: model.py (logica) + app.py (interfața)
  subscribers/
    usa/              logic.py (reguli) + app.py (interfața)
    tablou/           logic.py + app.py
    centrala/         logic.py + app.py
tests/                teste automate (logică, broker real, ferestre reale)
broker/               configurația Mosquitto pentru LAN
docs/superpowers/     design (specs/) și planul de implementare (plans/)
```

Logica de siguranță (`logic.py`, `model.py`) nu depinde de interfață sau de rețea, deci se testează direct. Interfața doar afișează și transmite acțiunile.

## Tehnologii

Python 3.11+ · [paho-mqtt](https://pypi.org/project/paho-mqtt/) 2.x · [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) · [Mosquitto](https://mosquitto.org/) · pytest · ruff · mypy · GitHub Actions.

## Dezvoltare și teste

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest          # ~150 de teste
.venv/bin/python -m ruff check .    # lint
.venv/bin/python -m ruff format .   # formatare
.venv/bin/python -m mypy            # verificare tipuri
```

Testele pornesc singure un Mosquitto pe un port liber, dacă e instalat. Fără Mosquitto, testele de broker sunt sărite. Testele de interfață deschid ferestre reale pentru câteva secunde.
