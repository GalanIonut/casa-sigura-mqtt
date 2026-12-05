# Casa Sigură MQTT — design

**Data:** 2026-12-05 · **Curs:** Internetul Dispozitivelor Inteligente (IDI) · **Tema:** 13
**Stare:** propus, așteaptă aprobarea echipei

## 1. Intenția

Tema 13 cere o aplicație IoT pentru siguranța locuinței. Exemplele din enunț: închiderea automată a ușii, deconectarea automată a consumatorilor casnici, oprirea centralei la depășirea temperaturii ambientale sau a apei calde.

Cerința profesorului:
- doar aplicații software;
- laptopuri în rețea locală;
- dialog **unidirecțional** prin MQTT între un publisher și un subscriber;
- fiecare aplicație are interfață grafică;
- testabil individual de fiecare echipă.

Echipa are 4 studenți și primește **notă comună**. Scopul este un sistem integrat care arată bine la demo, cu 4 laptopuri: o „casă” care publică date de la senzori și trei dispozitive de siguranță care reacționează. Fiecare student deține o aplicație.

## 2. Obiective, non-obiective, anti-obiective

**Obiective**
- 1 publisher („Casa”) și 3 subscriberi diferiți („Ușa”, „Tablou electric”, „Centrală”), fiecare cu GUI.
- Rulează identic pe **macOS** (1 student) și **Windows** (3 studenți).
- Merge pe 4 laptopuri prin broker în LAN, dar și pe un singur laptop cu broker local.
- Logica de siguranță e separată de GUI și acoperită de teste automate.
- Repo public pe GitHub, cu README care explică instalarea pe ambele sisteme.

**Non-obiective**
- Hardware real (senzori, relee): totul e simulat.
- Cloud, conturi, bază de date, aplicație mobilă.
- Comunicare inversă: subscriberii nu trimit comenzi înapoi la casă. Dialogul e unidirectional, cum cere enunțul.
- Securizarea brokerului (TLS, parole) e trecută la „Mai târziu”.

**Anti-obiective** (ar însemna eșec chiar dacă „merge”)
- Demo-ul pică din cauza rețelei sau a firewall-ului în ziua prezentării.
- Colegii pe Windows nu pot rula proiectul fără ajutor.
- Instalare complicată (mai mult de: Python, `pip install`, Mosquitto).
- Patru aplicații care arată și se comportă inconsistent.

## 3. Constrângeri
- Protocol MQTT, bibliotecă MQTT standard.
- Rețea locală; pe rețeaua facultății brokerul poate fi blocat, deci trebuie plan B (broker local sau hotspot).
- Laptopuri eterogene: macOS și Windows, versiuni diferite de Python.

## 4. Abordări considerate

| | Abordare | Avantaje | Dezavantaje |
|---|---|---|---|
| **A (aleasă)** | 1 publisher și 3 subscriberi **diferiți** (ușă, tablou, centrală), cu modul comun | demo clar, munca se împarte natural la 4, acoperă toate exemplele din enunț | puțin mai mult cod decât B |
| B | 1 publisher și 1 subscriber generic cu 3 tab-uri, rulat pe 3 laptopuri | cel mai puțin cod | trei laptopuri identice arată redundant; munca e greu de împărțit |
| C | fiecare student face o pereche completă publisher + subscriber | fiecare e independent | dublu de muncă; nu e un sistem integrat; nu se potrivește cu nota comună |

**Ales: A** (decizia echipei, 2026-12-05).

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

### 5.1 Stack (alegerea mea, propusă echipei)
- **Python 3.11+**, aceeași bază de cod pe macOS și Windows.
- **paho-mqtt 2.x** (`CallbackAPIVersion.VERSION2`) pentru MQTT.
- **CustomTkinter** pentru GUI. E construit peste Tkinter, care vine cu Python de pe python.org pe ambele sisteme, și arată modern fără efort.
- **Mosquitto** ca broker.
- **pytest** (teste), **ruff** (lint + format), **mypy** (typecheck).
- **CI GitHub Actions**: matrice `ubuntu`, `windows`, `macos`, care rulează lint, typecheck și teste pe logică. Matricea dovedește că proiectul e cross-platform.

### 5.2 Structura codului
```
casa_sigura/
  common/        config (broker, prefix), topicuri, format mesaje,
                 client MQTT comun, temă GUI comună (culori, fonturi, panou conexiune, jurnal)
  publisher/     aplicația „Casa”
  subscribers/
    usa/         logica (reguli pure) + GUI
    tablou/      logica + GUI
    centrala/    logica + GUI
tests/           teste pentru reguli și pentru formatul mesajelor (fără GUI, fără broker)
```
Pornire: `python -m casa_sigura.publisher`, `python -m casa_sigura.subscribers.usa` etc.

**Regulă:** modulele de logică nu importă Tkinter și nu depind de MQTT. Sunt funcții sau clase pure, testate direct. Thread-ul de rețea al paho nu atinge GUI-ul: mesajele trec printr-o coadă citită cu `after()` din Tk.

### 5.3 Topicuri și mesaje
Prefixul e configurabil. Implicit `idi13/casa1`, ca mai multe echipe să poată folosi același broker fără să se amestece.

| Topic | Payload JSON | Cine ascultă |
|---|---|---|
| `{p}/temperatura/ambient` | `{"valoare": 23.5, "unitate": "C", "ts": "...ISO..."}` | Centrală |
| `{p}/temperatura/apa_calda` | `{"valoare": 55.0, "unitate": "C", "ts": ...}` | Centrală |
| `{p}/usa/stare` | `{"valoare": "deschisa" \| "inchisa", "ts": ...}` | Ușa |
| `{p}/prezenta` | `{"valoare": true \| false, "ts": ...}` | Ușa, Tablou |
| `{p}/consum/<nume>` | `{"pornit": true, "putere_w": 2000, "ts": ...}` | Tablou |
| `{p}/status` | `"online"` / `"offline"` (Last Will) | toți |

- Valorile de stare se publică cu **retain**. Un subscriber pornit mai târziu primește imediat starea curentă.
- Publisher-ul setează **Last Will** pe `{p}/status = offline`. Când casa cade, subscriberii afișează „Casa deconectată”.
- Subscriberii folosesc wildcard-uri (`{p}/consum/+`, `{p}/temperatura/#`), util de arătat la prezentare.

### 5.4 Publisher „Casa”
Interfața are trei zone:
1. **Conexiune:** host și port broker, prefix, buton Conectare, indicator de stare.
2. **Senzori:**
   - slider temperatură ambientală (0–60 °C);
   - slider temperatură apă caldă (20–100 °C);
   - comutator ușă deschisă/închisă;
   - comutator „e cineva acasă”;
   - listă de consumatori, fiecare cu comutator: fier de călcat 2000 W, aragaz electric 1500 W, aer condiționat 1200 W, TV 150 W, frigider 150 W.
3. **„Specificul interogării”**, interpretarea mea pentru publisher:
   - interval de publicare periodică (1–30 s);
   - QoS (0/1/2);
   - retain on/off;
   - ce senzori sunt activi.

Publică la fiecare modificare și periodic. Are un jurnal cu ultimele mesaje trimise.

Butoane de **scenarii demo** cu un clic: „Supraîncălzire”, „Plecat de acasă”, „Suprasarcină”. Setează mai multe valori deodată, ca prezentarea să curgă repede.

### 5.5 Subscriberi
Fiecare subscriber are:
- același panou de conexiune;
- un panou de **praguri setabile** (valorile din enunț);
- valorile primite live;
- un **indicator mare** al stării elementului de execuție (verde/roșu);
- un jurnal de evenimente cu oră.

**Ușa**: ascultă `usa/stare` și `prezenta`. Stare proprie: `DESCUIATĂ` / `ÎNCUIATĂ`.
- Ușa e închisă și nu e nimeni acasă → se încuie automat.
- Ușa stă deschisă mai mult de *T* secunde (implicit 30) → alarmă „ușă lăsată deschisă”. Se încuie automat imediat ce se închide.
- Buton manual „Descuie”.

**Tablou electric**: ascultă `consum/+` și `prezenta`. Are un releu (pornit/tăiat) pentru fiecare consumator.
- Puterea totală a consumatorilor porniți depășește *Pmax* (implicit 3500 W) → taie consumatorii neesențiali, de la cel mai mare la cel mai mic, până se încadrează.
- Nu e nimeni acasă → taie toți consumatorii neesențiali porniți (ce pornește între timp e tăiat imediat).
- Lista de consumatori esențiali (implicit: frigider) se bifează din GUI.
- Reconectare: manuală, pe consumator. Alternativ, automată când cauza dispare (opțiune în GUI).

**Centrală**: ascultă `temperatura/ambient` și `temperatura/apa_calda`. Stare: `PORNITĂ` / `OPRITĂ (motiv)`.
- Temperatura ambientală > *Tamb_max* (implicit 30 °C) sau temperatura apei > *Tapa_max* (implicit 75 °C) → OPRITĂ.
- Repornește automat doar când ambele scad sub `prag − histerezis` (histerezis implicit 2 °C), ca să nu oscileze.
- Dacă nu mai primește date mai mult de *N* secunde (implicit 60), sau casa e `offline` → OPRITĂ din motive de siguranță (fail-safe).

### 5.6 Rulare în rețea
- Mosquitto 2.x ascultă implicit **doar pe localhost**. Pentru LAN e nevoie de un fișier de config cu `listener 1883` (toate interfețele, IPv4 + IPv6) și `allow_anonymous true`. Fișierul e livrat în repo.
- Pe Windows trebuie permis portul 1883 în firewall. README-ul conține pașii.
- **Plan B la demo:** hotspot de pe un telefon, cu toate laptopurile pe el. Plan C: totul pe un laptop cu broker local.

## 6. Împărțirea muncii (propusă)
| Student | Partea |
|---|---|
| 1 (macOS) | `common/` + publisher „Casa” + config broker |
| 2 | subscriber „Ușa” |
| 3 | subscriber „Tablou electric” |
| 4 | subscriber „Centrală” |

Fiecare student scrie și testele pentru regulile aplicației lui.

## 7. Lucruri de lămurit cu profesorul
- Enunțul pare să inverseze rolurile: „setare valori date transmise (subscriber)” și „specificul interogării (publisher)”. Am mers pe varianta standard: publisher-ul trimite datele senzorilor, subscriberii au praguri setabile. Întrebare la prima consultație.

## 8. Ce rămâne la latitudinea celui care implementează
- Aspectul exact al ferestrelor, în limitele temei comune.
- Detaliile clientului MQTT comun: reconectare automată, timeout-uri.
- Valorile implicite exacte ale pragurilor, dacă cele de mai sus nu arată bine în demo.
- Ordinea milestone-urilor (în `MILESTONES.md`). Primul milestone e un schelet cap-coadă: publisher minim → broker → un subscriber minim, rulat pe Mac **și** Windows.

## 9. Mai târziu (nu acum)
- Senzor de fum/gaz și un al 5-lea subscriber.
- Autentificare/TLS pe broker.
- Executabile `.exe`/`.app` cu PyInstaller.
- Istoric/grafice ale valorilor.
