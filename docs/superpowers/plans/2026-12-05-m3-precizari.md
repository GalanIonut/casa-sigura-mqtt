# Plan M3: conformitate cu „Precizări proiect IDI”

Sursa: PDF-ul primit de la profesoară (`Precizari_proiect_IDI.pdf`, 6 pagini). Comparația cu v0.2.0 a arătat 7 lipsuri: date aleatoare, mod simulare cu actualizare ritmică, achiziție nouă la publicarea manuală, LED-uri, imagini pentru stare, waveform/bargraf, jurnal cu fiecare mesaj primit.

## Reguli de arhitectură (neschimbate)
- Logica nouă (generatorul de date, calculele pentru grafice, descrierea mesajelor) stă în module fără tkinter/paho și se testează direct.
- Widget-urile noi sunt desenate pe `tk.Canvas`, fără imagini externe și fără biblioteci noi. Fără emoticoane.
- Mesajele MQTT și topicurile rămân la fel, deci subscriberii vechi și noi sunt compatibili.

## Task-uri

### T-022 Publisher: moduri de lucru și achiziție aleatoare
- `publisher/model.py`: `SIM_AMBIENT_RANGE`, `SIM_WATER_RANGE`, `acquire(state, rng)`:
  temperaturi prin mers aleator mărginit (pas maxim 1,5 °C / 4 °C) pe domeniul măsurătorii;
  ușa (p=0,10), prezența (p=0,05) și consumatorii neesențiali (p=0,10) își schimbă starea aleator;
  frigiderul rămâne pornit. `MODES = ("Simulare", "Buclă", "Manual")`.
- `publisher/app.py`: comutator „Mod de lucru”:
  - **Simulare**: la fiecare interval, achiziție nouă aleatoare, apoi publicare.
  - **Buclă**: la fiecare interval se republică valorile curente (comportamentul din v0.2.0).
  - **Manual**: nimic periodic; modificările nu se publică singure; butoane „Achiziție nouă” și „Publică acum”.
  - Un scenariu demo trece aplicația din Simulare în Buclă, ca valorile scenariului să rămână fixe.
- Teste: `acquire` rămâne în domeniu, e determinist cu seed, frigiderul rămâne pornit; în GUI, Simulare publică valori noi, Manual nu publică singur, „Achiziție nouă” schimbă starea fără publicare.

### T-023 Widget-uri comune
- `common/chart.py` (logică): `TimeSeries` (buffer circular cu fereastră de timp), `scale_y`, `polyline` (puncte → pixeli).
- `common/widgets.py` (Tk): `Led`, `BarGraph` (valoare/maxim, linie de limită), `Waveform` (mai multe serii + praguri punctate), `StateIcon` (lacăt închis/deschis, ușă deschisă, flacără aprinsă/stinsă).
- Teste: logica direct; widget-urile se construiesc și își schimbă culoarea/forma.

### T-024 Subscriberi: LED-uri, imagini, grafice
- **Ușa**: `StateIcon` (lacăt închis / lacăt deschis / ușă deschisă) și LED-uri: Încuiată, Ușă deschisă, Alarmă, Casa online.
- **Tablou**: `BarGraph` cu puterea totală față de limită; LED-uri pe fiecare consumator (pornit în casă, releu conectat); LED Suprasarcină.
- **Centrală**: `Waveform` cu temperatura ambientală și a apei din ultimele 3 minute, cu pragurile desenate; `StateIcon` flacără; LED-uri: Arzător, Supraîncălzire, Date lipsă, Casa online.

### T-025 Jurnal cu fiecare mesaj primit
- `common/messages.py`: `describe_message(topic, payload, prefix)` → text scurt („temperatura/ambient = 23.5 °C”, „consum/aragaz: pornit, 1500 W”).
- `LogPanel`: comutator „Toate mesajele” (implicit pornit); mesajele primite apar cu altă culoare decât evenimentele.
- Toți subscriberii scriu o linie pentru fiecare mesaj primit.

### T-026 Documentație, verificare, review
- README și spec: modurile de lucru, elementele grafice, jurnalul; texte în stilul Humanizer, fără emoticoane.
- Teste + ruff + mypy; verificare vizuală pe Mac a celor 4 ferestre; review (opus); CI pe 3 OS.
- Versiunea 0.3.0, CHANGELOG. Merge și tag doar cu aprobarea utilizatorului.
