; Inno Setup script for Secure Print Service
; Generates a standard Windows installer (Setup.exe)
; Requires Inno Setup (https://jrsoftware.org/isinfo.php)

[Setup]
AppName=Secure Print Service
AppVersion=1.0.0
AppPublisher=Eyone
DefaultDirName={pf}\Secure Print Service
DefaultGroupName=Secure Print Service
DisableDirPage=no
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=SecurePrintServiceSetup
Compression=lzma
SolidCompression=yes
PrivilegesRequired=admin

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "Créer un &raccourci sur le bureau"; GroupDescription: "Icônes supplémentaires:"; Flags: unchecked
Name: "autostart"; Description: "Démarrer Secure Print Service automatiquement (tâche planifiée, privilèges élevés)"; GroupDescription: "Démarrage automatique:"; Flags: checkedonce

[Files]
; Main application executable built by PyInstaller
Source: "..\dist\SecurePrintService.exe"; DestDir: "{app}"; Flags: ignoreversion

; Installation helper scripts (auto-start configuration)
Source: "..\scripts\install_windows.ps1"; DestDir: "{app}\scripts"; Flags: ignoreversion

[Icons]
; Start Menu shortcut
Name: "{group}\Secure Print Service"; Filename: "{app}\SecurePrintService.exe"

; Optional desktop shortcut
Name: "{userdesktop}\Secure Print Service"; Filename: "{app}\SecurePrintService.exe"; Tasks: desktopicon

[Run]
; Configure Windows Scheduled Task for automatic startup (admin, elevated)
Filename: "{sys}\WindowsPowerShell\v1.0\powershell.exe"; \
    Parameters: "-NoProfile -ExecutionPolicy Bypass -File ""{app}\scripts\install_windows.ps1"""; \
    WorkingDir: "{app}"; \
    Flags: runhidden waituntilterminated; \
    Tasks: autostart; \
    StatusMsg: "Configuration du démarrage automatique de Secure Print Service..."

; Optionally start the application immediately after installation
Filename: "{app}\SecurePrintService.exe"; Description: "Lancer Secure Print Service maintenant"; Flags: nowait postinstall skipifsilent
