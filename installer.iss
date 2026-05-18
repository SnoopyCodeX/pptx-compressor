[Setup]
AppName=PPTX Compressor
AppVersion=1.0.4
AppPublisher=SnoopyCodeX
AppPublisherURL=https://pptx-compressor.snoopycodex.ph
AppCopyright=Copyright (C) 2025 SnoopyCodeX
DefaultDirName={autopf}\PPTX Compressor
DefaultGroupName=PPTX Compressor
OutputBaseFilename=pptx-compressor-setup
Compression=lzma2/ultra
SolidCompression=yes
WizardStyle=modern
UninstallDisplayIcon={app}\pptx_compressor.exe
LicenseFile=cx_freeze_build\frozen_application_license.txt
MinVersion=10.0
SetupIconFile=cx_freeze_build\assets\icon.ico

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional shortcuts:"; Flags: unchecked

[Files]
Source: "cx_freeze_build\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\PPTX Compressor"; Filename: "{app}\pptx_compressor.exe"
Name: "{commondesktop}\PPTX Compressor"; Filename: "{app}\pptx_compressor.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\pptx_compressor.exe"; Description: "Launch PPTX Compressor"; Flags: nowait postinstall skipifsilent