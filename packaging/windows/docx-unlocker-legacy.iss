; Inno Setup script for the legacy Windows 7/8 installer (32-bit payload).
; Build with:
;   ISCC.exe /DMyAppVersion=0.2.0 /DRepoRoot=<repo> \
;       /DSourceExe=<repo>\dist\DocxUnlocker-windows7.exe \
;       /DOutputDir=<repo>\dist\installers packaging\windows\docx-unlocker-legacy.iss
;
; The payload is built with Python 3.8.10 (x86) so it runs on both 32-bit and
; 64-bit Windows 7 SP1, Windows 8, and Windows 8.1. Windows 10/11 use the
; modern installer in docx-unlocker.iss instead.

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
  #define SourceExe "dist\DocxUnlocker-windows7.exe"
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
OutputBaseFilename=DocxUnlocker-{#MyAppVersion}-windows7-setup
SetupIconFile={#RepoRoot}\assets\icon.ico
UninstallDisplayIcon={app}\DocxUnlocker.exe
UninstallDisplayName={#MyAppName}
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x86compatible x64compatible
MinVersion=6.1sp1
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
