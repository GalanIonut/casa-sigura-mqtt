# Casa Sigură MQTT

Aplicație IoT pentru securitatea locuinței, construită pe protocolul MQTT.
Proiect la disciplina *Internetul Dispozitivelor Inteligente (IDI)*, tema 13.

[![CI](https://github.com/GalanIonut/casa-sigura-mqtt/actions/workflows/ci.yml/badge.svg)](https://github.com/GalanIonut/casa-sigura-mqtt/actions/workflows/ci.yml)
Testele rulează automat pe Windows (Python 3.12 și 3.14), macOS și Linux (Python 3.11 și 3.14), cu un broker Mosquitto real.

## Ce face

O casă simulată publică valorile senzorilor. Trei dispozitive de siguranță, fiecare pe alt laptop, primesc aceste valori și reacționează automat.

| Aplicație | Rol MQTT | Ce face |
|---|---|---|
| Casa | publisher | Panou cu senzori simulați: temperatura camerei, temperatura apei calde, ușa, prezența în casă și consumatorii electrici. Are trei moduri de lucru. În Simulare face la fiecare interval o achiziție nouă, cu valori aleatoare, și o publică. În Buclă republică valorile curente. În Manual nu publică nimic singură: „Achiziție nouă” citește senzorii, iar „Publică acum” trimite valorile. Intervalul, QoS-ul, retain-ul și senzorii activi se setează din interfață, iar butoanele de scenarii pregătesc situațiile din demo. |
| Ușa | subscriber | Încuie automat ușa când e închisă și nu e nimeni acasă. Dacă ușa rămâne deschisă prea mult, dă alarmă și o încuie imediat ce se închide. Are și butoane manuale „Descuie” și „Încuie”. |
| Tablou electric | subscriber | La suprasarcină deconectează automat consumatorii, începând cu cel mai mare. Când pleacă toată lumea, îi deconectează pe toți cei porniți. Consumatorii esențiali (implicit frigiderul) rămân alimentați. Reconectarea poate fi manuală sau automată. |
| Centrală | subscriber | Oprește centrala când temperatura camerei trece de 30 °C sau cea a apei calde trece de 75 °C și o repornește cu histerezis. Se oprește preventiv (fail-safe) și când nu mai primește date sau când casa se deconectează. |

Fiecare subscriber are praguri reglabile din interfață, un indicator mare de stare, LED-uri și un jurnal. LED-ul „Casa” e verde cât casa e online, roșu după ce s-a deconectat și stins până sosește primul mesaj de stare. Jurnalul scrie o linie pentru fiecare mesaj primit, cu ora lui, și una pentru fiecare eveniment. După ce scoți bifa „Toate mesajele primite”, jurnalul mai scrie doar evenimentele.

### Ce se vede în ferestre

| Fereastră | Pictogramă de stare | LED-uri | Grafic |
|---|---|---|---|
| Ușa | lacăt închis, lacăt deschis sau ușă deschisă | Încuiată, Ușă deschisă, Alarmă, Casa | nu are |
| Tablou electric | nu are | Suprasarcină, Casa și, pe fiecare consumator, „pornit în casă” și releul (verde conectat, roșu deconectat) | bargraf cu puterea totală față de limită, marcată cu o linie roșie |
| Centrală | flacără aprinsă sau flacără tăiată | Arzător, Supraîncălzire, Date lipsă, Casa | temperatura camerei și a apei din ultimele 3 minute, cu pragurile desenate punctat |

Pictogramele, LED-urile și graficele sunt desenate din cod, fără fișiere de imagine, deci arată la fel pe Windows și pe macOS.

## Arhitectură

```mermaid
flowchart LR
    P["Casa<br/>(publisher)"] -- MQTT --> B[("Broker<br/>Mosquitto :1883")]
    B -- "usa/stare, prezenta, status" --> U["Ușa"]
    B -- "consum/+, prezenta, status" --> T["Tablou electric"]
    B -- "temperatura/#, status" --> C["Centrală"]
```

Mesajele circulă într-un singur sens: casa publică, iar dispozitivele ascultă și decid local.

### Topicuri

Prefixul implicit este `idi13/casa1` și se poate schimba din interfață.

| Topic | Exemplu de mesaj |
|---|---|
| `idi13/casa1/temperatura/ambient` | `{"valoare": 23.5, "unitate": "C", "ts": "2026-12-05T12:00:00"}` |
| `idi13/casa1/temperatura/apa_calda` | `{"valoare": 55.0, "unitate": "C", "ts": "..."}` |
| `idi13/casa1/usa/stare` | `{"valoare": "deschisa", "ts": "..."}` |
| `idi13/casa1/prezenta` | `{"valoare": false, "ts": "..."}` |
| `idi13/casa1/consum/<nume>` | `{"pornit": true, "putere_w": 2000, "ts": "..."}` |
| `idi13/casa1/status` | `online` / `offline` (Last Will) |

Concepte MQTT folosite în proiect:
- Retain: un subscriber pornit mai târziu primește imediat ultima valoare.
- QoS 0, 1 sau 2, ales din interfața Casei.
- Last Will: dacă aplicația Casa se închide brusc sau pierde conexiunea, brokerul publică singur `offline`. La o închidere normală, Casa trimite ea `offline`.
- Wildcard-urile `+` și `#`.

## Demo fără instalare (executabile)

Pentru demo, colegii nu au nevoie de Python sau de Mosquitto. Fiecare descarcă doar aplicația lui de pe pagina [Releases](https://github.com/GalanIonut/casa-sigura-mqtt/releases/latest):

| Aplicația | Windows | macOS (Apple Silicon) |
|---|---|---|
| Casa | `CasaSigura-Casa.exe` | `CasaSigura-Casa-macos.zip` |
| Ușa | `CasaSigura-Usa.exe` | `CasaSigura-Usa-macos.zip` |
| Tablou electric | `CasaSigura-Tablou.exe` | `CasaSigura-Tablou-macos.zip` |
| Centrală | `CasaSigura-Centrala.exe` | `CasaSigura-Centrala-macos.zip` |

La prima pornire, sistemul avertizează că aplicația nu e semnată:
- Windows: în fereastra SmartScreen apasă *More info*, apoi *Run anyway*.
- macOS: dezarhivează `.zip`-ul, apoi click dreapta pe aplicație > *Open* > *Open*. Dacă nu apare butonul, mergi în *System Settings > Privacy & Security* și apasă *Open Anyway*. Aplicațiile pentru macOS merg pe Mac-uri cu procesor Apple (M1 sau mai nou).
- macOS: la prima conectare, aplicația cere acces la rețeaua locală („find devices on local networks”). Răspunde *Allow*, altfel conexiunea la IP-ul brokerului eșuează. Dacă ai ratat întrebarea, activeaz-o din *System Settings > Privacy & Security > Local Network*.

Brokerul rulează pe un singur laptop, cel cu proiectul instalat din cod (vezi [Brokerul MQTT](#3-brokerul-mqtt-mosquitto)). Pe Mac:
```bash
/opt/homebrew/sbin/mosquitto -c broker/mosquitto.conf -v
ipconfig getifaddr en0
```
A doua comandă afișează IP-ul pe care îl trec colegii în aplicație la *Host* (portul rămâne 1883). Dacă macOS întreabă dacă `mosquitto` poate primi conexiuni, alege *Allow*. Laptopurile au nevoie de aceeași rețea Wi-Fi sau de hotspotul unui telefon.

## Instalare

Același cod rulează pe Windows și pe macOS.

### 1. Python 3.11 sau mai nou

- Windows: instalează ultima versiune de pe [python.org](https://www.python.org/downloads/) (minim 3.12) și bifează „Add python.exe to PATH”. Tkinter, folosit pentru interfața grafică, vine inclus.
- macOS: installerul de pe [python.org](https://www.python.org/downloads/) include Tkinter. Dacă folosești Python din Homebrew, instalează și Tkinter-ul pentru versiunea ta, de exemplu `brew install python-tk@3.14`. Altfel apare eroarea `No module named '_tkinter'`.

### 2. Codul și dependențele

Windows (PowerShell sau Command Prompt):
```powershell
git clone https://github.com/GalanIonut/casa-sigura-mqtt.git
cd casa-sigura-mqtt
py -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```
> Comenzile apelează direct `.venv\Scripts\python`, fără `Activate.ps1`, ca să nu apară eroarea de „execution policy” din PowerShell.

macOS (Terminal):
```bash
git clone https://github.com/GalanIonut/casa-sigura-mqtt.git
cd casa-sigura-mqtt
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
```

### 3. Brokerul MQTT (Mosquitto)

Brokerul rulează pe un singur laptop, iar celelalte se conectează la el prin IP. Ca să testezi singur, pornește-l local și folosește `localhost`.

> Atenție: Mosquitto 2.x ascultă implicit doar pe localhost. Pentru rețea, pornește-l cu configurația din repo, [`broker/mosquitto.conf`](broker/mosquitto.conf).

macOS:
```bash
brew install mosquitto
/opt/homebrew/sbin/mosquitto -c broker/mosquitto.conf -v
```

Windows:
1. Instalează Mosquitto de pe [mosquitto.org/download](https://mosquitto.org/download/) (installerul pe 64 de biți).
2. Pornește-l din folderul proiectului:
   ```powershell
   & "C:\Program Files\mosquitto\mosquitto.exe" -c broker\mosquitto.conf -v
   ```
   Dacă portul 1883 apare ocupat, rulează deja serviciul Windows „Mosquitto Broker”, care ascultă doar local. Oprește-l din *Services* sau cu `net stop mosquitto` ca Administrator, apoi rulează din nou comanda de mai sus.
3. Deschide portul 1883 în firewall. Se face o singură dată, din PowerShell pornit ca Administrator:
   ```powershell
   netsh advfirewall firewall add rule name="Mosquitto MQTT" dir=in action=allow protocol=TCP localport=1883
   ```
   Rețeaua Wi-Fi trebuie să fie de tip Private, nu Public (*Settings > Network & Internet > Wi-Fi > proprietățile rețelei*).

IP-ul laptopului cu broker se află pe macOS cu `ipconfig getifaddr en0`, iar pe Windows cu `ipconfig` (linia *IPv4 Address*).

## Rulare

Lansatorul deschide o fereastră cu câte un buton pentru fiecare dintre cele 4 aplicații.

```bash
.venv/bin/python -m casa_sigura          # macOS
.venv\Scripts\python -m casa_sigura      # Windows
```

Fiecare aplicație poate fi pornită și direct (pe Windows înlocuiește `.venv/bin/python` cu `.venv\Scripts\python`):

```bash
.venv/bin/python -m casa_sigura.publisher              # Casa
.venv/bin/python -m casa_sigura.subscribers.usa        # Ușa
.venv/bin/python -m casa_sigura.subscribers.tablou     # Tablou electric
.venv/bin/python -m casa_sigura.subscribers.centrala   # Centrală
```

În fiecare fereastră scrie IP-ul brokerului (sau `localhost`) și apasă Conectare. Aplicațiile țin minte ultimele setări în `~/.casa_sigura.json`. Toate trebuie să folosească același prefix.

Comanda de mai jos afișează tot ce circulă pe topicurile proiectului și verifică brokerul fără să pornești vreo aplicație:
```bash
mosquitto_sub -h <IP_BROKER> -t "idi13/#" -v
```

### Testare individuală, de acasă
- Pe un singur laptop: pornește brokerul local, apoi toate cele 4 aplicații cu `localhost`.
- Fără Mosquitto instalat (e nevoie de internet): folosește brokerul public de test `test.mosquitto.org`, portul `1883`, cu un prefix unic, de exemplu `idi13/echipa-mea`, ca să nu primești datele altor utilizatori.

## Scenariu de demo (4 laptopuri)

1. Laptopul 1 pornește brokerul și Casa. Laptopurile 2, 3 și 4 pornesc câte un subscriber, din cod sau din [executabile](#demo-fără-instalare-executabile), și se conectează la IP-ul laptopului 1.
2. Casa pornește în modul Simulare: valorile se schimbă singure la fiecare interval, iar graficul Centralei le urmărește. Un buton de scenariu trece Casa în modul Buclă, ca valorile scenariului să rămână fixe.
3. Supraîncălzire (buton în Casa): Centrala trece pe OPRITĂ. După butonul Normal, repornește.
4. Plecat de acasă: Ușa se încuie, iar Tabloul deconectează tot ce e pornit în afară de frigider, adică televizorul în acest scenariu. Orice consumator pornit cât casa e goală este deconectat imediat.
5. Suprasarcină (fier de călcat, aragaz, aer condiționat și frigider: 4850 W, peste limita de 3500 W): Tabloul deconectează fierul de călcat, cel mai mare consumator, și rămân 2850 W.
6. Ușă lăsată deschisă: deschide ușa din Casa și așteaptă pragul de 30 s (se poate micșora din Ușa). Apare alarma.
7. Casa iese din rețea: închide fereastra Casa. Toți subscriberii afișează „Casa: DECONECTATĂ”, iar centrala se oprește preventiv.

Dacă rețeaua facultății blochează conexiunile între laptopuri, conectați toate laptopurile la hotspotul unui telefon.

## Probleme frecvente

| Simptom | Cauză și soluție |
|---|---|
| `No module named '_tkinter'` (macOS) | Python din Homebrew nu are Tk. Rulează `brew install python-tk@3.X` (cu versiunea ta) sau folosește Python de pe python.org. |
| „Nu mă pot conecta la …” doar de pe alte laptopuri | Brokerul nu a fost pornit cu `-c broker/mosquitto.conf`, firewall-ul Windows blochează portul 1883 sau rețeaua e setată Public. |
| „Nu mă pot conecta” nici local | Brokerul nu rulează. Pornește-l (pasul 3). |
| Subscriberul e conectat, dar nu primește nimic | Aplicațiile folosesc prefixe diferite. |
| Eroare la `Activate.ps1` | Activarea nu e necesară; folosește `.venv\Scripts\python ...`. |
| Pe Windows comanda `py` nu există | Folosește `python` în loc de `py` sau reinstalează Python cu opțiunea „Add to PATH” bifată. |

## Echipa

| Membru | Partea |
|---|---|
| _Student 1_ | modulul comun, publisher-ul „Casa” și brokerul |
| _Student 2_ | subscriber-ul „Ușa” |
| _Student 3_ | subscriber-ul „Tablou electric” |
| _Student 4_ | subscriber-ul „Centrală” |

## Structura proiectului

```
casa_sigura/
  __main__.py         lansatorul (python -m casa_sigura)
  common/             configurare, topicuri, mesaje, client MQTT, componente GUI comune,
                      LED-uri, pictograme și grafice (widgets.py, calculele în chart.py)
  publisher/          aplicația „Casa”: model.py (logica) + app.py (interfața)
  subscribers/
    usa/              logic.py (reguli) + app.py (interfața)
    tablou/           logic.py + app.py
    centrala/         logic.py + app.py
tests/                teste automate (logică, broker real, ferestre reale)
broker/               configurația Mosquitto pentru LAN
docs/superpowers/     design (specs/) și planul de implementare (plans/)
```

Regulile de siguranță din `logic.py` și `model.py` nu depind de interfață sau de rețea, așa că testele le apelează direct. Interfața afișează starea și transmite acțiunile utilizatorului.

## Tehnologii

Python 3.11+, [paho-mqtt](https://pypi.org/project/paho-mqtt/) 2.x, [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter), [Mosquitto](https://mosquitto.org/), pytest, ruff, mypy și GitHub Actions.

## Dezvoltare și teste

```bash
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m pytest          # 205 teste
.venv/bin/python -m ruff check .    # lint
.venv/bin/python -m ruff format .   # formatare
.venv/bin/python -m mypy            # verificare tipuri
```

Dacă Mosquitto e instalat, testele îl pornesc singure pe un port liber; altfel, testele de broker sunt sărite. Testele de interfață deschid ferestre reale pentru câteva secunde.
