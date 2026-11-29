#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif

[Setup]
AppId=VanijenAI.Desktop
AppName=Vanijen AI
AppVersion={#AppVersion}
AppPublisher=Aksh Soni
DefaultDirName={localappdata}\Programs\Vanijen AI
DefaultGroupName=Vanijen AI
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\dist\installer
OutputBaseFilename=Vanijen-AI-Setup-x64
SetupIconFile=..\assets\vanijen-icon.ico
UninstallDisplayIcon={app}\Vanijen AI.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "..\dist\Vanijen AI\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\Vanijen AI"; Filename: "{app}\Vanijen AI.exe"; WorkingDir: "{app}"
Name: "{autodesktop}\Vanijen AI"; Filename: "{app}\Vanijen AI.exe"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\Vanijen AI.exe"; Description: "Launch Vanijen AI"; Flags: nowait postinstall skipifsilent
