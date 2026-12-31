#!/usr/bin/env python3
"""Construiește INSTALEAZA-DIEZ.bat — instalator Windows dintr-un singur
fișier, fără ZIP pentru utilizator: dublu-clic, instalează Diez în
%LOCALAPPDATA%\\Diez, pictograme pe Desktop și în Start Menu, codul
descărcat singur din GitHub (Kratima-model). Pictograma diez.ico e
împachetată în instalator (base64), deci fișierul e complet singur.
Actualizările ulterioare vin automat din Git, din fereastră (10 minute).
"""
import base64, os

AICI = os.path.dirname(os.path.abspath(__file__))

PS = r'''
$ErrorActionPreference = 'Stop'
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
Write-Host ''
Write-Host '  Diez v1.0 - instalare' -ForegroundColor Cyan
Write-Host '  ---------------------'

# 1. Python 3 este singura cerinta (Stefan il are deja).
$py = Get-Command py -ErrorAction SilentlyContinue
if (-not $py) { $py = Get-Command python -ErrorAction SilentlyContinue }
if (-not $py) {
    Write-Host 'Nu am gasit Python 3. Il descarci gratuit de la python.org,' -ForegroundColor Yellow
    Write-Host 'bifeaza "Add python.exe to PATH", apoi porneste din nou instalatorul.'
    Start-Process 'https://www.python.org/downloads/'
    Read-Host 'Apasa Enter pentru inchidere'; exit 1
}

# 2. Folderul propriu al aplicatiei.
$Root = Join-Path $env:LOCALAPPDATA 'Diez'
$App  = Join-Path $Root 'aplicatie'
New-Item -ItemType Directory -Force -Path $App, (Join-Path $Root 'date-locale') | Out-Null

# Configul existent se pastreaza la reinstalare/actualizare.
$configVechi = $null
if (Test-Path (Join-Path $App 'config.json')) {
    $configVechi = Get-Content (Join-Path $App 'config.json') -Raw
}

# 3. Codul vine singur din GitHub (fara ZIP pentru utilizator).
$repo = 'Stefanlazar29/Kratima-AI-model'
$headers = @{ 'User-Agent' = 'Diez-Instalator/1.0' }
Write-Host 'Descarc Diez din GitHub...'
$ultim = Invoke-RestMethod "https://api.github.com/repos/$repo/commits/main" -Headers $headers
$sha = $ultim.sha
$tmp = Join-Path $env:TEMP ('diez-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
$zip = Join-Path $tmp 'diez.zip'
Invoke-WebRequest "https://codeload.github.com/$repo/zip/$sha" -Headers $headers -OutFile $zip
Expand-Archive $zip -DestinationPath $tmp -Force
$sursa = Get-ChildItem $tmp -Directory | Select-Object -First 1
$permise = @('.py','.md','.json','.bat','.txt','.html','.ico','.png','.yaml','.yml','.jsonl')
Get-ChildItem $sursa.FullName -Recurse -File | ForEach-Object {
    $rel = $_.FullName.Substring($sursa.FullName.Length + 1)
    if ($rel -match '^(motor|loguri|backup|__pycache__|date-stefan)\\') { return }
    if ($permise -notcontains $_.Extension.ToLower()) { return }
    $tinta = Join-Path $App $rel
    New-Item -ItemType Directory -Force -Path (Split-Path $tinta) | Out-Null
    Copy-Item $_.FullName $tinta -Force
}
Remove-Item $tmp -Recurse -Force -ErrorAction SilentlyContinue
if ($configVechi) { Set-Content (Join-Path $App 'config.json') $configVechi -Encoding UTF8 }
@{ commit = $sha; data = (Get-Date -Format 'yyyy-MM-dd HH:mm');
   model = 'Diez v1.0'; versiune = '1.0' } |
    ConvertTo-Json | Set-Content (Join-Path $App 'versiune.json') -Encoding UTF8

# 4. Pictograma Diez (impachetata in instalator).
$icoB64 = '__ICO_B64__'
[IO.File]::WriteAllBytes((Join-Path $Root 'diez.ico'),
    [Convert]::FromBase64String($icoB64))
Copy-Item (Join-Path $Root 'diez.ico') (Join-Path $App 'diez.ico') -Force

# 5. Pornirea din pictograma.
$launcher = @"
@echo off
title Diez v1.0
cd /d "$App"
where py >nul 2>nul && (py fereastra_kratima.py) || (python fereastra_kratima.py)
pause
"@
Set-Content (Join-Path $Root 'Diez.bat') $launcher -Encoding ASCII

# 6. Dezinstalare curata (Setari > Aplicatii sau scurtatura).
$dez = @"
@echo off
title Dezinstaleaza Diez
echo Dezinstalez Diez v1.0...
choice /M "Pastrezi datele locale (memorie, conversatii, tensori)"
set PASTREAZA=%ERRORLEVEL%
del "%USERPROFILE%\Desktop\Diez.lnk" >nul 2>nul
rmdir /s /q "%APPDATA%\Microsoft\Windows\Start Menu\Programs\Diez" >nul 2>nul
reg delete "HKCU\Software\Microsoft\Windows\CurrentVersion\Uninstall\Diez" /f >nul 2>nul
rmdir /s /q "$App" >nul 2>nul
del "$Root\Diez.bat" >nul 2>nul
if %PASTREAZA%==2 rmdir /s /q "$Root" >nul 2>nul
echo Gata. Diez a fost dezinstalat.
pause
"@
Set-Content (Join-Path $Root 'DEZINSTALEAZA-DIEZ.bat') $dez -Encoding ASCII

# 7. Pictograme: Desktop + Start Menu.
$ws = New-Object -ComObject WScript.Shell
function Scurtatura($cale, $tinta, $descriere) {
    $s = $ws.CreateShortcut($cale)
    $s.TargetPath = $tinta
    $s.WorkingDirectory = $App
    $s.IconLocation = (Join-Path $Root 'diez.ico')
    $s.Description = $descriere
    $s.Save()
}
Scurtatura (Join-Path ([Environment]::GetFolderPath('Desktop')) 'Diez.lnk') `
    (Join-Path $Root 'Diez.bat') 'Diez v1.0'
$startMenu = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\Diez'
New-Item -ItemType Directory -Force -Path $startMenu | Out-Null
Scurtatura (Join-Path $startMenu 'Diez.lnk') (Join-Path $Root 'Diez.bat') 'Diez v1.0'
Scurtatura (Join-Path $startMenu 'Dezinstaleaza Diez.lnk') `
    (Join-Path $Root 'DEZINSTALEAZA-DIEZ.bat') 'Dezinstaleaza Diez v1.0'

# 8. Apare in Setari > Aplicatii.
$reg = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\Diez'
New-Item -Path $reg -Force | Out-Null
Set-ItemProperty $reg DisplayName 'Diez v1.0'
Set-ItemProperty $reg DisplayVersion '1.0'
Set-ItemProperty $reg Publisher 'Ergasterionul Theoskepasti'
Set-ItemProperty $reg DisplayIcon (Join-Path $Root 'diez.ico')
Set-ItemProperty $reg InstallLocation $Root
Set-ItemProperty $reg UninstallString ('"' + (Join-Path $Root 'DEZINSTALEAZA-DIEZ.bat') + '"')
Set-ItemProperty $reg NoModify 1
Set-ItemProperty $reg NoRepair 1

Write-Host ''
Write-Host "Gata! Diez v1.0 instalat in $Root" -ForegroundColor Green
Write-Host 'Pictograma Diez este pe Desktop si in Start Menu.'
Write-Host 'Actualizarile vin singure din GitHub, la 10 minute, din fereastra.'
Write-Host 'Pornesc Diez...'
Start-Process (Join-Path $Root 'Diez.bat')
'''


def main():
    ico = open(os.path.join(AICI, "diez.ico"), "rb").read()
    ps = PS.replace("__ICO_B64__", base64.b64encode(ico).decode())
    bat = ("@echo off\r\n"
           "title Instaleaza Diez v1.0\r\n"
           "rem Instalator Diez dintr-un singur fisier, fara ZIP:\r\n"
           "rem dublu-clic, instaleaza in %LOCALAPPDATA%\\Diez, pictograme\r\n"
           "rem pe Desktop si in Start Menu, cod descarcat din GitHub.\r\n"
           "powershell -NoProfile -ExecutionPolicy Bypass -Command "
           "\"iex ((Get-Content '%~f0' -Raw) -split ('###DIEZ'+'-PS###'))[1]\"\r\n"
           "pause\r\n"
           "exit /b\r\n"
           "###DIEZ-PS###\r\n" + ps.replace("\n", "\r\n"))
    for tinta in (os.path.join(AICI, "INSTALEAZA-DIEZ.bat"),
                  os.path.join(os.path.dirname(AICI), "INSTALEAZA-DIEZ.bat")):
        open(tinta, "w", encoding="ascii", newline="").write(bat)
        print("scris", tinta, len(bat), "octeti")


if __name__ == "__main__":
    main()
