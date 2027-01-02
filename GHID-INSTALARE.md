# Diez — ghid de instalare pe laptop (Windows)

Program descărcabil, cu pictogramă în bara de activități, construit să nu se
altereze la descărcare: un singur fișier instalator, sume de control SHA256
pentru cod, datele tale separate și neatinse la actualizare.

## Ce primești

- **INSTALEAZA-DIEZ.exe** — instalatorul (Inno Setup). Se instalează fără
  drepturi de administrator, în `%LOCALAPPDATA%\Diez`, cu pictograma Diez.
- **Pictogramă lângă ceas** (system tray): clic = deschide fereastra Diez
  (`http://127.0.0.1:11435`); închizi fereastra din browser, motorul rămâne
  pornit în tray pentru VS Code. Ieșirea reală: clic-dreapta pe pictogramă →
  „Ieșire".
- **Scurtături** pe Desktop și în Start Menu; opțional, pornire cu Windows
  (bifă la instalare sau din meniul pictogramei).
- **Pin în bara de activități**: Windows nu lasă programele să se fixeze
  singure. Clic-dreapta pe scurtătura „Diez" de pe Desktop → „Fixare în bara
  de activități" (Pin to taskbar). O singură dată.

## Instalare

1. Ai nevoie de **Python 3** (gratuit, python.org, bifează „Add python.exe
   to PATH"). Dacă lipsește, instalatorul îți spune și deschide pagina.
2. Dublu-clic pe `INSTALEAZA-DIEZ.exe`. Fără semnătură digitală deocamdată,
   Windows poate arăta „Windows protected your PC" → „More info" →
   „Run anyway" (o singură dată).
3. La final, Diez pornește singur: pictogramă lângă ceas + fereastra deschisă.
   Prima pornire descarcă motorul/modelul local; după aceea merge offline.

## Cum nu se alterează

- `SHA256SUMS.txt` conține suma de control a fiecărui fișier de cod.
  Verifici oricând, din folderul `aplicatie`:
  `py verifica_integritate.py` → „Integritate OK" sau fișierul exact alterat.
- **Datele tale stau separat** în `%LOCALAPPDATA%\Diez\date-locale`
  (conversații, memorie activă, tensori). Instalarea și actualizarea ating
  doar `aplicatie\`; dezinstalarea întreabă înainte să șteargă datele.
- **Actualizarea din GitHub** rămâne cea existentă: verificare la 10 minute,
  banner „Actualizare nouă — Aplică și repornește", backup + rollback dacă
  ceva pică, codul nou doar cu apăsarea ta.

## Compilarea instalatorului (o dată, pe Windows)

`.exe`-ul se compilează pe Windows cu **Inno Setup 6** (gratuit,
jrsoftware.org):

```
py verifica_integritate.py --genereaza
ISCC.exe INSTALEAZA-DIEZ.iss
```

Rezultatul e `Output\INSTALEAZA-DIEZ.exe`, gata de descărcat/trimis.
Până la compilare, instalarea dintr-un singur fișier rămâne
`INSTALEAZA-DIEZ.bat` (același rezultat, fără .exe).

## Ce e verificat și ce rămâne de verificat

Verificat aici (Linux, fără Windows): sintaxa Python a tray-ului și a
verificatorului de integritate, testele automate (`test_pachet.py`):
manifestul SHA256 se generează și prinde un fișier alterat, scriptul
`.iss` conține instalarea în `%LOCALAPPDATA%\Diez`, scurtăturile,
pictograma și păstrarea datelor.

De verificat pe PC-ul lui Stefan (decisiv): compilarea `.exe` cu Inno
Setup, instalarea cu dublu-clic, pictograma lângă ceas (clic deschide,
clic-dreapta meniu, „Ieșire" oprește motorul), pin-ul în bara de
activități, pornirea cu Windows și dezinstalarea cu păstrarea datelor.
Semnătura digitală lipsește (certificat plătit anual) — până atunci,
avertismentul SmartScreen la prima rulare e normal.
