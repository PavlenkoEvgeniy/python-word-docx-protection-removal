; Inno Setup script for the DOCX Unlocker Windows installer.
; Build with:
;   ISCC.exe /DMyAppVersion=0.1.0 /DRepoRoot=<repo> \
;       /DSourceExe=<repo>\dist\DocxUnlocker-windows.exe \
;       /DOutputDir=<repo>\dist\installers packaging\windows\docx-unlocker.iss

#define MyAppName "DOCX Unlocker"
#define MyAppPublisher "Pavlenko Evgeniy"
#define MyAppURL "https://github.com/PavlenkoEvgeniy/python-word-docx-protection-removal"

#ifndef MyAppVersion
  #define MyAppVersion "0.0.0"
#endif
#ifndef RepoRoot
  #define RepoRoot "."
#endif
#ifndef SourceExe
  #define SourceExe "dist\DocxUnlocker-windows.exe"
#endif
#ifndef OutputDir
  #define OutputDir "dist\installers"
#endif

[Setup]
AppId={{D4E6A1F9-7C2B-4B8E-A3D5-9F1C8E2A6B47}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}/issues
AppUpdatesURL={#MyAppURL}/releases
DefaultDirName={autopf}\DOCX Unlocker
DefaultGroupName=DOCX Unlocker
DisableProgramGroupPage=yes
PrivilegesRequired=admin
OutputDir={#OutputDir}
OutputBaseFilename=DocxUnlocker-{#MyAppVersion}-windows-setup
SetupIconFile={#RepoRoot}\assets\icon.ico
UninstallDisplayIcon={app}\DocxUnlocker.exe
UninstallDisplayName={#MyAppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0
VersionInfoVersion={#MyAppVersion}.0

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Additional icons:"; Flags: unchecked

[Files]
Source: "{#SourceExe}"; DestDir: "{app}"; DestName: "DocxUnlocker.exe"; Flags: ignoreversion
Source: "{#RepoRoot}\LICENSE.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "{#RepoRoot}\README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{autoprograms}\DOCX Unlocker"; Filename: "{app}\DocxUnlocker.exe"
Name: "{autodesktop}\DOCX Unlocker"; Filename: "{app}\DocxUnlocker.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\DocxUnlocker.exe"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent
