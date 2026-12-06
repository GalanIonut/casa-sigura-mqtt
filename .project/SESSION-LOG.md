# SESSION-LOG

> O intrare pe sesiune, cea mai nouă sus.

## 2026-12-05 (M3)
- PDF-ul „Precizări proiect IDI” comparat cu v0.2.0: 7 lipsuri; M3 aprobat de utilizator și implementat pe `m3-precizari` (T-022…T-026).
- Casa: moduri Simulare (achiziție aleatoare la fiecare interval), Buclă, Manual („Achiziție nouă”, „Publică acum”). Subscriberi: LED-uri, pictograme desenate pe Canvas, bargraf (Tablou), grafic în timp (Centrală), jurnal cu fiecare mesaj primit.
- Verificare vizuală pe Mac: graficul Centralei cerea derulare și eticheta „acum” era tăiată; reparate.
- Review (opus): Manual publica singur la reconectare și la scenarii; o valoare finită dar uriașă (1.7e308) arunca NaN în desen și, pentru că graficul se desena înaintea `refresh()`, indicatorii rămâneau pe PORNITĂ. Reparate cu teste; re-review APROBAT.
- Merge `m3-precizari` → `main` (`--no-ff`) + tag v0.3.0, aprobat de utilizator (2026-12-06).
- Decizie: Manual păstrează două butoane („Achiziție nouă”, apoi „Publică acum”) pentru cerința „achiziție nouă la publicarea la cerere”.

## 2026-12-05
- Proiect creat din `_workflow` (v0.0.0).
- Brainstorming tema 13 IDI: ales varianta A (1 publisher + 3 subscriberi diferiți), notă comună, Mac + Windows.
- Spec propus, README, `broker/mosquitto.conf`, repo public (abatere cerută de utilizator de la „repo privat”).
- Implementare completă M1 pe `m1-aplicatii`: fundație, logică, MqttLink, GUI, lansator, teste, CI.
- Buguri găsite și reparate: `self.state` suprascria `Tk.state()` (CustomTkinter crăpa); butonul de conexiune pornea a doua conexiune în timpul reîncercărilor; crash Tk 9.1 la `tk.Tk()` + `CTk()` în același proces (doar în teste).
- Review final (opus): 6 constatări, toate reparate — Tablou tăia și consumatorii opriți la plecare (strica pasul 4 din demo, iar testul nu observa); `connected` înainte de SUBACK (test instabil pe Windows); blocare ~3,5 s la deconectare spre IP greșit; host ca `192.168.1..10` bloca silențios conectarea; `listener 1883` pentru IPv6; eveniment `connected` întârziat.
- CI: Python-ul din toolcache-ul Windows (3.11/3.12, Tcl 8.6) nu găsește uneori `tk.tcl` când se creează multe ferestre într-un proces → Windows testat pe 3.12/3.14, cu reluare (pytest-rerunfailures) DOAR pentru acea eroare; aplicațiile reale au o fereastră pe proces. Paho scrie acum în logging + `suppress_exceptions`. 3 rulări CI consecutive verzi (18/18 joburi).
- Nelămurit: 2 eșecuri izolate pe 3.11 (reconectare după restart broker, publisher) într-o singură rulare; nu s-au mai reprodus în 3 rulări; log-urile paho vor apărea dacă revin.
- Merge `m1-aplicatii` → `main` (`--no-ff`) + tag v0.1.0, aprobat de utilizator.
- Mediu Mac: instalat `python-tk@3.14`, `python-tk@3.15`, `mosquitto`; `python3` implicit este acum 3.15.2 (Homebrew).
- T-017: emoticoane scoase; README, spec și textele din interfață rescrise cu Humanizer; review (opus) APROBAT, 7 observații minore aplicate.
- CI pe `texte-profesionale`: `test_publisher_drives_all_three_controllers_end_to_end` a picat o dată pe Windows 3.12 (timeout 8 s la primul `feed_until`, fără legătură cu textele); verde la reluare. A doua apariție a instabilității publisher-ului în CI.
- T-018 (ramura `fix/test-e2e-instabil`): cauza instabilității testelor cu broker găsită cu bucle de diagnostic pe Windows (3.12 pica în 6/8 iterații; stive faulthandler + log Mosquitto `-v`). Nu era abonarea (SUBACK venea la timp) și nici timeout-ul: GC-ul finaliza fonturile CTk ale ferestrelor închise pe un thread paho, iar `Font.__del__` → Tcl dintr-un thread străin → `_tkinter` așteaptă ~1 s `mainloop()` per font. Reprodus și pe Mac (23,8 s pentru 2 ferestre). Reparat cu `gc.collect()` pe thread-ul principal după fiecare test GUI + test de regresie. După reparație: 0 blocaje MQTT în 16 iterații Windows. Rămâne separat bug-ul Tcl din toolcache 3.12 (`tcl_findLibrary` / `auto.tcl`), care nu e prins de filtrul de reluare.
- Explică și „eșecurile izolate pe 3.11” notate mai sus (același mecanism, dependent de momentul GC).
- M2: `build_tools/` + PyInstaller, workflow Release (Windows + macOS, fiecare executabil verificat că rămâne deschis 10 s), README „Demo fără instalare”, v0.2.0. Review final (opus): 0 critice, 2 importante reparate. Merge în `main` + tag v0.2.0 cu aprobarea utilizatorului; Release publicat cu 8 fișiere.
