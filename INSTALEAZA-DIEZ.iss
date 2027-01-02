; INSTALEAZA-DIEZ.iss — script Inno Setup pentru INSTALEAZA-DIEZ.exe
; Compilare (pe Windows, cu Inno Setup 6 instalat gratuit de la jrsoftware.org):
;   ISCC.exe INSTALEAZA-DIEZ.iss
; Rezultatul: Output\INSTALEAZA-DIEZ.exe — un singur fișier descărcabil.
; Instalare fără drepturi de administrator, în %LOCALAPPDATA%\Diez.
; Datele lui Stefan (date-locale\) NU sunt atinse la instalare/actualizare
; și la dezinstalare se întreabă dacă rămân.

#define MyAppName "Diez"
#define MyAppVersion "1.0"
#define MyAppPublisher "Stefan Lazar / Ergasterionul Theoskepasti"

[Setup]
AppId={{7B91E68E-C656-4408-A0D8-FE06CE87208C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={localappdata}\Diez
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
OutputBaseFilename=INSTALEAZA-DIEZ
SetupIconFile=diez.ico
UninstallDisplayIcon={app}\aplicatie\diez.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
; Semnătura digitală lipsește deocamdată (certificat plătit, anual):
; Windows SmartScreen poate cere „More info -> Run anyway" la prima rulare.

[Tasks]
Name: "desktopicon"; Description: "Pictogramă pe Desktop"; GroupDescription: "Scurtături:"
Name: "startup"; Description: "Pornește Diez cu Windows (în bara de activități)"; GroupDescription: "Pornire:"; Flags: unchecked

[Files]
; Codul aplicației — niciodată date-locale, motor, loguri, backup, date-stefan.
Source: "*.py"; DestDir: "{app}\aplicatie"; Flags: ignoreversion
Source: "*.md"; DestDir: "{app}\aplicatie"; Flags: ignoreversion
Source: "*.json"; DestDir: "{app}\aplicatie"; Flags: ignoreversion skipifsourcedoesntexist
Source: "*.jsonl"; DestDir: "{app}\aplicatie"; Flags: ignoreversion skipifsourcedoesntexist
Source: "*.txt"; DestDir: "{app}\aplicatie"; Flags: ignoreversion skipifsourcedoesntexist
Source: "*.bat"; DestDir: "{app}\aplicatie"; Flags: ignoreversion skipifsourcedoesntexist
Source: "diez.ico"; DestDir: "{app}\aplicatie"; Flags: ignoreversion
Source: "diez.png"; DestDir: "{app}\aplicatie"; Flags: ignoreversion skipifsourcedoesntexist
Source: "nlp\*"; DestDir: "{app}\aplicatie\nlp"; Flags: ignoreversion recursesubdirs skipifsourcedoesntexist
Source: "vscode\*"; DestDir: "{app}\aplicatie\vscode"; Flags: ignoreversion recursesubdirs skipifsourcedoesntexist
Source: "SHA256SUMS.txt"; DestDir: "{app}\aplicatie"; Flags: ignoreversion skipifsourcedoesntexist

[Dirs]
Name: "{app}\date-locale"
Name: "{app}\aplicatie\motor"
Name: "{app}\aplicatie\loguri"

[Icons]
Name: "{userdesktop}\Diez"; Filename: "{code:GetPythonw}"; Parameters: """{app}\aplicatie\diez_tray.py"""; WorkingDir: "{app}\aplicatie"; IconFilename: "{app}\aplicatie\diez.ico"; Tasks: desktopicon
Name: "{userprograms}\Diez"; Filename: "{code:GetPythonw}"; Parameters: """{app}\aplicatie\diez_tray.py"""; WorkingDir: "{app}\aplicatie"; IconFilename: "{app}\aplicatie\diez.ico"
Name: "{userprograms}\Dezinstaleaza Diez"; Filename: "{uninstallexe}"; IconFilename: "{app}\aplicatie\diez.ico"
Name: "{userstartup}\Diez"; Filename: "{code:GetPythonw}"; Parameters: """{app}\aplicatie\diez_tray.py"""; WorkingDir: "{app}\aplicatie"; IconFilename: "{app}\aplicatie\diez.ico"; Tasks: startup

[Run]
Filename: "{code:GetPythonw}"; Parameters: """{app}\aplicatie\diez_tray.py"""; WorkingDir: "{app}\aplicatie"; Description: "Pornește Diez acum (pictogramă lângă ceas)"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
; Doar codul și urmele lui; date-locale se șterge doar cu acordul din [Code].
Type: filesandordirs; Name: "{app}\aplicatie\__pycache__"
Type: filesandordirs; Name: "{app}\aplicatie\loguri"

[Code]
var
  PythonwPath: String;

function GasestePythonw(): Boolean;
var
  ResultCode: Integer;
  TmpFile: String;
  Lines: TArrayOfString;
begin
  Result := False;
  PythonwPath := '';
  TmpFile := ExpandConstant('{tmp}\diez-python.txt');
  { py launcher știe unde e Python-ul instalat }
  if Exec('cmd.exe', '/c py -c "import sys,os;print(os.path.join(os.path.dirname(sys.executable),''pythonw.exe''))" > "' + TmpFile + '"',
          '', SW_HIDE, ewWaitUntilTerminated, ResultCode) and (ResultCode = 0) then
  begin
    if LoadStringsFromFile(TmpFile, Lines) and (GetArrayLength(Lines) > 0) then
    begin
      PythonwPath := Trim(Lines[0]);
      Result := FileExists(PythonwPath);
    end;
  end;
end;

function GetPythonw(Param: String): String;
begin
  if PythonwPath = '' then
    GasestePythonw();
  if PythonwPath <> '' then
    Result := PythonwPath
  else
    Result := 'pythonw.exe';
end;

function InitializeSetup(): Boolean;
var
  ErrorCode: Integer;
begin
  Result := True;
  if not GasestePythonw() then
  begin
    if MsgBox('Diez are nevoie de Python 3 (gratuit, de la python.org).' + #13#10 +
              'Bifează „Add python.exe to PATH" la instalarea Python, apoi pornește din nou INSTALEAZA-DIEZ.exe.' + #13#10#13#10 +
              'Deschid acum pagina de descărcare Python?',
              mbConfirmation, MB_YESNO) = IDYES then
      ShellExec('open', 'https://www.python.org/downloads/', '', '', SW_SHOW, ewNoWait, ErrorCode);
    Result := False;
  end;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usPostUninstall then
  begin
    if DirExists(ExpandConstant('{app}\date-locale')) then
    begin
      if MsgBox('Păstrezi datele locale Diez (conversații, memorie, tensori)?' + #13#10 +
                '„Da" = rămân în ' + ExpandConstant('{app}\date-locale') + ' pentru o instalare viitoare.' + #13#10 +
                '„Nu" = se șterg definitiv.',
                mbConfirmation, MB_YESNO) = IDNO then
        DelTree(ExpandConstant('{app}'), True, True, True);
    end;
  end;
end;
