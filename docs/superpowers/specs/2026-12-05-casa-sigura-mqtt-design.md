# Casa Sigură MQTT: design

Data: 2026-12-05 · Curs: Internetul Dispozitivelor Inteligente (IDI) · Tema: 13
Stare: propus, așteaptă aprobarea echipei

## 1. Intenția

Tema 13 cere o aplicație IoT pentru siguranța locuinței. Enunțul dă ca exemple închiderea automată a ușii, deconectarea automată a consumatorilor casnici și oprirea centralei când temperatura ambientală sau cea a apei calde depășește un prag.

Cerințele profesorului:
- doar aplicații software;
- laptopuri într-o rețea locală;
- comunicare într-un singur sens prin MQTT, de la un publisher la un subscriber;
- interfață grafică pentru fiecare aplicație;
- fiecare echipă își poate testa singură aplicația.

Echipa are 4 studenți și primește notă comună. Vrem un sistem integrat, ușor de urmărit la un demo cu 4 laptopuri: o „casă” care publică datele senzorilor și trei dispozitive de siguranță care reacționează la ele. Fiecare student răspunde de o aplicație.

## 2. Obiective, non-obiective, anti-obiective

Obiective:
- Un publisher („Casa”) și trei subscriberi diferiți („Ușa”, „Tablou electric”, „Centrală”), fiecare cu interfață grafică.
- Același comportament pe macOS (1 student) și pe Windows (3 studenți).
- Rulare pe 4 laptopuri printr-un broker în LAN, dar și pe un singur laptop cu broker local.
- Logica de siguranță e separată de interfață și acoperită de teste automate.
- Repo public pe GitHub, cu un README care explică instalarea pe ambele sisteme.

Non-obiective:
- Hardware real (senzori, relee). Totul e simulat.
- Cloud, conturi, bază de date, aplicație mobilă.
- Comunicare inversă. Subscriberii nu trimit comenzi către casă, pentru că enunțul cere comunicare într-un singur sens.
- Securizarea brokerului (TLS, parole), amânată pentru „Mai târziu”.

Anti-obiective, adică situații care ar însemna eșec chiar dacă aplicațiile funcționează:
- Demo-ul nu merge în ziua prezentării din cauza rețelei sau a firewall-ului.
- Colegii cu Windows nu pot rula proiectul fără ajutor.
- Instalarea cere mai mult decât Python, `pip install` și Mosquitto.
- Cele patru aplicații nu au un aspect și un comportament unitar.

## 3. Constrângeri
- Protocolul MQTT, cu o bibliotecă MQTT standard.
- Rețea locală. Rețeaua facultății poate bloca brokerul, deci e nevoie de o variantă de rezervă (broker local sau hotspot).
- Laptopuri diferite: macOS și Windows, cu versiuni diferite de Python.

## 4. Abordări considerate

| | Abordare | Avantaje | Dezavantaje |
|---|---|---|---|
| A (aleasă) | Un publisher și trei subscriberi diferiți (ușă, tablou, centrală), cu un modul comun | demo clar; munca se împarte firesc la 4; acoperă toate exemplele din enunț | puțin mai mult cod decât B |
| B | Un publisher și un subscriber generic cu 3 tab-uri, rulat pe 3 laptopuri | cel mai puțin cod | trei laptopuri identice par redundante; munca e greu de împărțit |
| C | Fiecare student face o pereche completă publisher și subscriber | fiecare lucrează independent | dublu de muncă; nu rezultă un sistem integrat; nu se potrivește cu nota comună |

Echipa a ales varianta A pe 2026-12-05.

## 5. Arhitectura

```
 ┌──────────────────────┐         ┌───────────┐        ┌────────────────────┐
 │ PUBLISHER „Casa”     │──MQTT──►│  Broker   │──MQTT─►│ SUB 1 „Ușa”        │
 │ senzori simulați:    │         │ Mosquitto │──────► │ SUB 2 „Tablou el.” │
 │ temp. cameră/apă,    │         │ (LAN:1883)│──────► │ SUB 3 „Centrală”   │
 │ ușă, prezență,       │         └───────────┘        └────────────────────┘
 │ consumatori          │
 └──────────────────────┘
```

### 5.1 Stack (propunerea mea pentru echipă)
- Python 3.11+, cu aceeași bază de cod pe macOS și Windows.
- paho-mqtt 2.x (`CallbackAPIVersion.VERSION2`) pentru MQTT.
- CustomTkinter pentru interfață. Este construit peste Tkinter, care vine cu Python de pe python.org pe ambele sisteme, și are un aspect modern fără configurare suplimentară.
- Mosquitto ca broker.
- pytest pentru teste, ruff pentru lint și formatare, mypy pentru verificarea tipurilor.
- CI pe GitHub Actions, cu o matrice `ubuntu`, `windows`, `macos` care rulează lint, verificarea tipurilor și testele de logică. Matricea arată că proiectul rulează pe toate cele trei sisteme.

### 5.2 Structura codului
```
casa_sigura/
  common/        config (broker, prefix), topicuri, format mesaje,
                 client MQTT comun, temă GUI comună (culori, fonturi, panou conexiune, jurnal),
                 LED-uri, pictograme și grafice desenate pe Canvas (widgets.py; calculele în chart.py)
  publisher/     aplicația „Casa”
  subscribers/
    usa/         logica (reguli pure) + GUI
    tablou/      logica + GUI
    centrala/    logica + GUI
tests/           teste pentru reguli și pentru formatul mesajelor (fără GUI, fără broker)
```
Pornire: `python -m casa_sigura.publisher`, `python -m casa_sigura.subscribers.usa` etc.

Modulele de logică nu importă Tkinter și nu depind de MQTT. Sunt funcții sau clase pure, testate direct. Thread-ul de rețea al paho nu atinge interfața: mesajele trec printr-o coadă pe care Tk o citește cu `after()`.

### 5.3 Topicuri și mesaje
Prefixul se poate configura. Valoarea implicită este `idi13/casa1`, ca mai multe echipe să poată folosi același broker fără să-și amestece mesajele.

| Topic | Payload JSON | Cine ascultă |
|---|---|---|
| `{p}/temperatura/ambient` | `{"valoare": 23.5, "unitate": "C", "ts": "...ISO..."}` | Centrală |
| `{p}/temperatura/apa_calda` | `{"valoare": 55.0, "unitate": "C", "ts": ...}` | Centrală |
| `{p}/usa/stare` | `{"valoare": "deschisa" \| "inchisa", "ts": ...}` | Ușa |
| `{p}/prezenta` | `{"valoare": true \| false, "ts": ...}` | Ușa, Tablou |
| `{p}/consum/<nume>` | `{"pornit": true, "putere_w": 2000, "ts": ...}` | Tablou |
| `{p}/status` | `"online"` / `"offline"` (Last Will) | toți |

- Valorile de stare se publică cu retain, așa că un subscriber pornit mai târziu primește imediat starea curentă.
- Publisher-ul setează Last Will pe `{p}/status = offline`. Când casa se oprește brusc sau pierde conexiunea, subscriberii afișează „Casa deconectată”.
- Subscriberii folosesc wildcard-uri (`{p}/consum/+`, `{p}/temperatura/#`), care pot fi arătate la prezentare.

### 5.4 Publisher „Casa”
Interfața are trei zone:
1. Conexiune: host și port broker, prefix, butonul Conectare și un indicator de stare.
2. Senzori:
   - slider pentru temperatura ambientală (0-60 °C);
   - slider pentru temperatura apei calde (20-100 °C);
   - comutator ușă deschisă sau închisă;
   - comutator „e cineva acasă”;
   - lista consumatorilor, fiecare cu comutatorul lui: fier de călcat 2000 W, aragaz electric 1500 W, aer condiționat 1200 W, TV 150 W, frigider 150 W.
3. „Specificul interogării”, așa cum îl interpretez pentru publisher:
   - intervalul de publicare periodică (1-30 s);
   - QoS (0, 1 sau 2);
   - retain pornit sau oprit;
   - senzorii activi.
4. Modul de lucru, ales dintr-un comutator:
   - Simulare (implicit): la fiecare interval, Casa face o achiziție nouă și o publică. Temperaturile se schimbă aleator cu pași mici, de cel mult 1,5 °C pentru cameră și 4 °C pentru apă, și rămân în domeniul senzorului. Ușa, prezența și consumatorii neesențiali își schimbă din când în când starea, iar frigiderul rămâne pornit.
   - Buclă: la fiecare interval se republică valorile curente.
   - Manual: nu se publică nimic singur. „Achiziție nouă” citește senzorii (valori aleatoare noi), iar „Publică acum” le trimite.

În Simulare și Buclă, Casa publică și la fiecare modificare făcută din interfață. Jurnalul arată aceste publicări și achizițiile cerute de mână; publicările periodice nu apar, ca să nu-l umple.

Butoanele de scenarii demo („Supraîncălzire”, „Plecat de acasă”, „Suprasarcină”) setează mai multe valori dintr-un clic, ca prezentarea să meargă repede. Dacă aplicația e în Simulare, un scenariu o trece în Buclă, altfel achiziția următoare i-ar schimba valorile.

### 5.5 Subscriberi
Fiecare subscriber are:
- același panou de conexiune;
- un panou cu praguri reglabile (valorile din enunț);
- valorile primite, actualizate pe loc;
- un indicator mare, colorat după starea elementului de execuție;
- o pictogramă desenată care se schimbă cu starea: lacăt închis, lacăt deschis sau ușă deschisă la Ușa, flacără aprinsă sau tăiată la Centrală;
- LED-uri pentru stările importante (de exemplu Alarmă, Suprasarcină, Supraîncălzire, Date lipsă) și pentru legătura cu casa;
- grafice: la Tablou, un bargraf cu puterea totală față de limită; la Centrală, temperaturile din ultimele 3 minute, cu pragurile desenate punctat;
- un jurnal cu ora fiecărei linii: o linie pentru fiecare mesaj primit și una pentru fiecare eveniment. După scoaterea bifei „Toate mesajele primite”, jurnalul mai scrie doar evenimentele.

Ușa ascultă `usa/stare` și `prezenta`. Starea ei proprie este `DESCUIATĂ` sau `ÎNCUIATĂ`.
- Dacă ușa e închisă și nu e nimeni acasă, se încuie automat.
- Dacă ușa stă deschisă mai mult de *T* secunde (implicit 30), pornește alarma „ușă lăsată deschisă”, iar ușa se încuie automat imediat ce se închide.
- Butonul manual „Descuie”.

Tabloul electric ascultă `consum/+` și `prezenta` și are câte un releu (conectat sau tăiat) pentru fiecare consumator.
- Dacă puterea totală a consumatorilor porniți depășește *Pmax* (implicit 3500 W), tabloul taie consumatorii neesențiali, de la cel mai mare la cel mai mic, până când totalul se încadrează în limită.
- Dacă nu e nimeni acasă, tabloul taie toți consumatorii neesențiali porniți. Un consumator pornit cât casa e goală este tăiat imediat.
- Consumatorii esențiali (implicit frigiderul) se bifează din interfață.
- Reconectarea se face manual, pentru fiecare consumator, sau automat când cauza dispare, dacă opțiunea e bifată în interfață.

Centrala ascultă `temperatura/ambient` și `temperatura/apa_calda`. Starea ei este `PORNITĂ` sau `OPRITĂ (motiv)`.
- Centrala se oprește când temperatura ambientală depășește *Tamb_max* (implicit 30 °C) sau temperatura apei depășește *Tapa_max* (implicit 75 °C).
- Repornește automat doar după ce ambele scad sub `prag − histerezis` (histerezis implicit 2 °C), ca să nu pornească și să se oprească în buclă.
- Se oprește și din motive de siguranță (fail-safe), când nu mai primește date mai mult de *N* secunde (implicit 60) sau când casa trece pe `offline`.

### 5.6 Rulare în rețea
- Mosquitto 2.x ascultă implicit doar pe localhost. În LAN are nevoie de un fișier de configurare cu `listener 1883` (toate interfețele, IPv4 și IPv6) și `allow_anonymous true`. Fișierul se află în repo.
- Pe Windows portul 1883 trebuie deschis în firewall. Pașii sunt în README.
- Variante de rezervă la demo: un hotspot de pe telefon, cu toate laptopurile conectate la el, sau totul pe un singur laptop cu broker local.

## 6. Împărțirea muncii (propusă)
| Student | Partea |
|---|---|
| 1 (macOS) | `common/`, publisher-ul „Casa” și configurarea brokerului |
| 2 | subscriber-ul „Ușa” |
| 3 | subscriber-ul „Tablou electric” |
| 4 | subscriber-ul „Centrală” |

Fiecare student scrie și testele pentru regulile aplicației sale.

## 7. De lămurit cu profesorul
- Enunțul pare să inverseze rolurile: „setare valori date transmise (subscriber)” și „specificul interogării (publisher)”. Am ales varianta obișnuită, în care publisher-ul trimite datele senzorilor, iar subscriberii au praguri reglabile. Întrebăm la prima consultație.

## 8. Decizii lăsate celui care implementează
- Aspectul exact al ferestrelor, în limitele temei comune.
- Detaliile clientului MQTT comun, cum ar fi reconectarea automată și timeout-urile.
- Valorile implicite ale pragurilor, dacă cele de mai sus nu se potrivesc în demo.
- Ordinea milestone-urilor, în `MILESTONES.md`. Primul milestone este un schelet cap-coadă (publisher minim, broker, un subscriber minim) rulat atât pe Mac, cât și pe Windows.

## 9. Mai târziu
- Senzor de fum sau gaz și un al cincilea subscriber.
- Autentificare și TLS pe broker.
- Executabile `.exe` și `.app` făcute cu PyInstaller.
- Istoricul valorilor, cu grafice.
