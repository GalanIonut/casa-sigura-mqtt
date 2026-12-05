# SESSION-LOG

> O intrare pe sesiune, cea mai nouă sus.

## 2026-12-05
- Proiect creat din `_workflow` (v0.0.0).
- Brainstorming tema 13 IDI: ales varianta A (1 publisher + 3 subscriberi diferiți), notă comună, Mac + Windows.
- Spec propus, README, `broker/mosquitto.conf`, repo public (abatere cerută de utilizator de la „repo privat”).
- Implementare completă M1 pe `m1-aplicatii`: fundație, logică, MqttLink, GUI, lansator, teste, CI.
- Buguri găsite și reparate: `self.state` suprascria `Tk.state()` (CustomTkinter crăpa); butonul de conexiune pornea a doua conexiune în timpul reîncercărilor; crash Tk 9.1 la `tk.Tk()` + `CTk()` în același proces (doar în teste).
- Mediu Mac: instalat `python-tk@3.14`, `python-tk@3.15`, `mosquitto`; `python3` implicit este acum 3.15.2 (Homebrew).
