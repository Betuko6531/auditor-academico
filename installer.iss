[Setup]
AppName=Auditor Academico Critico
AppVersion=1.0.0
DefaultDirName={localappdata}\AuditorAcademico
OutputDir=dist\installer
OutputBaseFilename=AuditorAcademico-Setup
SetupIconFile=assets\icon.ico
PrivilegesRequired=lowest
DisableWelcomePage=yes
DisableDirPage=yes
DisableReadyPage=yes
DisableFinishedPage=yes

[Files]
Source: "dist\AuditorAcademico\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autodesktop}\Auditor Academico"; Filename: "{app}\AuditorAcademico.exe"

[Run]
Filename: "{app}\AuditorAcademico.exe"; Flags: nowait skipifsilent