# 🏠 Casa Sigură MQTT

Aplicație IoT pentru **asigurarea securității locuinței**, realizată prin protocolul **MQTT**.
Proiect la disciplina *Internetul Dispozitivelor Inteligente (IDI)*, **tema 13**.

> **Stare:** 🚧 în dezvoltare. Designul este în
> [`docs/superpowers/specs/2026-12-05-casa-sigura-mqtt-design.md`](docs/superpowers/specs/2026-12-05-casa-sigura-mqtt-design.md).
> Comenzile de rulare de mai jos descriu forma finală. Vor funcționa pe măsură ce codul este adăugat.

---

## Ce face

O „casă” simulată publică valorile senzorilor. Trei dispozitive de siguranță, fiecare pe alt laptop, le primesc și reacționează automat:

| Aplicație | Rol MQTT | Ce face |
|---|---|---|
| **Casa** | publisher | Panou cu senzori simulați: temperatura camerei, temperatura apei calde, ușa, prezența în casă, consumatorii electrici. Setezi valorile din interfață, apoi intervalul de publicare, QoS și retain. |
| **Ușa** | subscriber | Încuie automat ușa când nu e nimeni acasă. Dă alarmă dacă ușa rămâne deschisă prea mult. |
| **Tablou electric** | subscriber | Deconectează automat consumatorii la suprasarcină sau când pleacă toată lumea. Consumatorii esențiali rămân porniți. |
| **Centrală** | subscriber | Oprește centrala dacă temperatura ambientală sau a apei calde depășește pragul. Se oprește și dacă nu mai primește date (fail-safe). |

Fiecare subscriber are praguri setabile din interfață, un indicator de stare și un jurnal de evenimente.

## Arhitectură

```mermaid
flowchart LR
    P["🏠 Casa<br/>(publisher)"] -- MQTT --> B[("Broker<br/>Mosquitto :1883")]
    B -- "usa/stare, prezenta" --> U["🚪 Ușa"]
    B -- "consum/+, prezenta" --> T["⚡ Tablou electric"]
    B -- "temperatura/#" --> C["🔥 Centrală"]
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

---

## Instalare

Merge pe **Windows** și **macOS** cu același cod.

### 1. Python 3.11+

- **Windows:** instalează de pe [python.org](https://www.python.org/downloads/). La instalare bifează **„Add python.exe to PATH”**. Tkinter este inclus.
- **macOS:** recomandat installerul de pe [python.org](https://www.python.org/downloads/), care include Tkinter. Dacă folosești Homebrew, instalează și `brew install python-tk`.

### 2. Codul și dependențele

**Windows (PowerShell):**
```powershell
git clone https://github.com/GalanIonut/casa-sigura-mqtt.git
cd casa-sigura-mqtt
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

**macOS (Terminal):**
```bash
git clone https://github.com/GalanIonut/casa-sigura-mqtt.git
cd casa-sigura-mqtt
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### 3. Brokerul MQTT (Mosquitto)

Brokerul rulează pe **un singur laptop**. Ceilalți se conectează la el prin IP. Pentru testat singur, rulează-l local și folosește `localhost`.

> ⚠️ Mosquitto 2.x ascultă implicit **doar pe localhost**. Pentru rețea folosește configul din repo: [`broker/mosquitto.conf`](broker/mosquitto.conf).

**macOS:**
```bash
brew install mosquitto
mosquitto -c broker/mosquitto.conf -v
```

**Windows:**
1. Instalează Mosquitto de pe [mosquitto.org/download](https://mosquitto.org/download/).
2. Pornește-l din folderul proiectului:
   ```powershell
   & "C:\Program Files\mosquitto\mosquitto.exe" -c broker\mosquitto.conf -v
   ```
3. Permite portul 1883 în firewall, o singură dată, din PowerShell **ca Administrator**:
   ```powershell
   netsh advfirewall firewall add rule name="Mosquitto MQTT" dir=in action=allow protocol=TCP localport=1883
   ```
   Rețeaua Wi-Fi trebuie să fie setată ca **Private**, nu Public.

**IP-ul laptopului cu broker:** pe macOS `ipconfig getifaddr en0`, pe Windows `ipconfig` (linia *IPv4 Address*).

---

## Rulare

Fiecare aplicație se pornește din folderul proiectului, cu mediul virtual activat:

```bash
python -m casa_sigura.publisher               # Casa
python -m casa_sigura.subscribers.usa         # Ușa
python -m casa_sigura.subscribers.tablou      # Tablou electric
python -m casa_sigura.subscribers.centrala    # Centrală
```

În fiecare fereastră introdu IP-ul brokerului (sau `localhost`) și apasă **Conectare**.

**Verificare rapidă a brokerului,** fără aplicații: afișează tot ce circulă pe topicurile proiectului.
```bash
mosquitto_sub -h <IP_BROKER> -t "idi13/#" -v
```

## Scenariu de demo (4 laptopuri)

1. Laptopul 1 pornește brokerul și **Casa**. Laptopurile 2–4 pornesc câte un subscriber.
2. **Supraîncălzire:** în Casa urci temperatura apei peste 75 °C. Centrala trece pe **OPRITĂ**.
3. **Plecat de acasă:** închizi ușa și debifezi prezența. Ușa se **încuie**, iar tabloul taie consumatorii neesențiali.
4. **Suprasarcină:** pornești fierul de călcat, aragazul și aerul condiționat. Tabloul deconectează consumatorii mari până sub limită.
5. **Casa pică:** închizi aplicația Casa. Toți subscriberii afișează „Casa deconectată” (Last Will), iar centrala se oprește preventiv.

**Plan B** dacă rețeaua facultății blochează portul: hotspot de pe telefon, cu toate laptopurile conectate la el.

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
  common/           configurare, topicuri, format mesaje, client MQTT, temă GUI
  publisher/        aplicația „Casa”
  subscribers/
    usa/            logica + interfața „Ușa”
    tablou/         logica + interfața „Tablou electric”
    centrala/       logica + interfața „Centrală”
tests/              teste automate pentru reguli (fără GUI, fără broker)
broker/             configurația Mosquitto pentru LAN
docs/               design și planuri
```

## Tehnologii

Python 3.11+ · [paho-mqtt](https://pypi.org/project/paho-mqtt/) 2.x · [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) · [Mosquitto](https://mosquitto.org/) · pytest · ruff · mypy · GitHub Actions (Windows, macOS, Linux).

## Dezvoltare

```bash
pip install -r requirements-dev.txt
pytest            # teste
ruff check .      # lint
ruff format .     # formatare
mypy casa_sigura  # verificare tipuri
```
