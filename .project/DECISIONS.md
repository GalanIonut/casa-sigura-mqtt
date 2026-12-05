# DECISIONS — decizii de arhitectură

> Doar se adaugă. O decizie schimbată = decizie nouă care o înlocuiește pe cea veche.

## D-001 · 2026-12-05 · Stack: Python + paho-mqtt + CustomTkinter + Mosquitto
- **Context:** 1 student pe macOS, 3 pe Windows; cerința permite orice limbaj cu bibliotecă MQTT.
- **Decizie:** Python ≥3.11, paho-mqtt 2.x, CustomTkinter (peste Tkinter inclus în Python), Mosquitto ca broker.
- **Alternative respinse:** C/C++ (build diferit pe fiecare OS); PySide/Qt (instalare grea); aplicație web (nu cerută).
- **Consecințe:** pe macOS cu Python din Homebrew trebuie `python-tk@3.X`; documentat în README.

## D-002 · 2026-12-05 · Logică pură separată de GUI și MQTT
- **Context:** demo-ul trebuie să nu pice; logica de siguranță trebuie verificabilă.
- **Decizie:** `logic.py`/`model.py` fără Tk/paho; GUI subțire; evenimente MQTT trec prin coadă în thread-ul GUI.
- **Consecințe:** ~120 de teste rapide pe logică; teste GUI/broker separate.

## D-003 · 2026-12-05 · Repo public
- **Context:** standardul de lucru cere repo privat; utilizatorul a cerut explicit public (proiect de echipă, colegii clonează).
- **Decizie:** `GalanIonut/casa-sigura-mqtt` public.

## D-004 · 2026-12-05 · Gunoiul Tk se colectează pe thread-ul principal în teste
- **Context:** testele GUI creează multe ferestre într-un proces și folosesc `update()`, nu `mainloop()`. Fonturile CTk ale ferestrelor închise devin gunoi ciclic; GC-ul le finaliza pe un thread paho, unde `Font.__del__` blochează ~1 s per font (T-018).
- **Decizie:** fixture autouse în `tests/test_gui.py` care rulează `gc.collect()` după fiecare test, pe thread-ul Tcl. Codul aplicațiilor rămâne neschimbat.
- **Alternative respinse:** mărirea timeout-urilor (ascunde blocajul); `gc.disable()` în teste (schimbă comportamentul față de aplicația reală); un proces per test GUI (lent).
- **Consecințe:** aplicațiile reale (o fereastră pe proces, cu `mainloop()`) nu sunt afectate. Orice test nou cu ferestre beneficiază automat.
