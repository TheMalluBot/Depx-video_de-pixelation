# Inno Setup Script for Depx Professional Windows Installer
# Creates a professional Windows installer with all features

[Setup]
AppName=Depx Professional
AppVersion=2.0
AppPublisher=Depx Technologies
AppPublisherURL=https://depx.io
AppSupportURL=https://support.depx.io
AppUpdatesURL=https://depx.io/updates
DefaultDirName={autopf}\Depx Professional
DefaultGroupName=Depx Professional
AllowNoIcons=yes
LicenseFile=LICENSE.txt
OutputDir=installer_output
OutputBaseFilename=DepxProfessional_Setup_v2.0
SetupIconFile=assets\icon.ico
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesAllowed=x64
ArchitecturesInstallIn64BitMode=x64
UninstallDisplayIcon={app}\Depx.exe
UninstallDisplayName=Depx Professional Video De-Pixelation
VersionInfoVersion=2.0.0.0
VersionInfoCompany=Depx Technologies
VersionInfoDescription=Professional Video De-Pixelation Suite
VersionInfoCopyright=CC0 Public Domain
DisableWelcomePage=no
DisableDirPage=no
DisableProgramGroupPage=no
DisableReadyPage=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked
Name: "quicklaunchicon"; Description: "{cm:CreateQuickLaunchIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked; OnlyBelowVersion: 6.1; Check: not IsAdminInstallMode
Name: "startup"; Description: "Start Depx Professional when Windows starts"; GroupDescription: "Startup Options:"; Flags: unchecked
Name: "fileassoc"; Description: "Associate video files with Depx Professional"; GroupDescription: "File Associations:"; Flags: unchecked

[Files]
; Main executable
Source: "dist\Depx.exe"; DestDir: "{app}"; Flags: ignoreversion

; FFmpeg
Source: "ffmpeg_bin\ffmpeg.exe"; DestDir: "{app}"; Flags: ignoreversion

; Python runtime and libraries (if not bundled in exe)
Source: "dist\*.dll"; DestDir: "{app}"; Flags: ignoreversion
Source: "dist\*.pyd"; DestDir: "{app}"; Flags: ignoreversion

; Assets
Source: "assets\*"; DestDir: "{app}\assets"; Flags: ignoreversion recursesubdirs createallsubdirs

; Models (for neural network)
Source: "models\*"; DestDir: "{app}\models"; Flags: ignoreversion recursesubdirs createallsubdirs

; Documentation
Source: "README_ENHANCED.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE.txt"; DestDir: "{app}"; Flags: ignoreversion

; CUDA libraries (optional, for GPU support)
Source: "cuda\*"; DestDir: "{app}\cuda"; Flags: ignoreversion recursesubdirs createallsubdirs; Check: IsGPUSelected

[Icons]
Name: "{group}\Depx Professional"; Filename: "{app}\Depx.exe"
Name: "{group}\Documentation"; Filename: "{app}\README_ENHANCED.md"
Name: "{group}\Uninstall Depx Professional"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Depx Professional"; Filename: "{app}\Depx.exe"; Tasks: desktopicon
Name: "{userappdata}\Microsoft\Internet Explorer\Quick Launch\Depx Professional"; Filename: "{app}\Depx.exe"; Tasks: quicklaunchicon

[Registry]
; File associations
Root: HKCR; Subkey: ".mp4"; ValueType: string; ValueName: ""; ValueData: "DepxVideoFile"; Flags: uninsdeletevalue; Tasks: fileassoc
Root: HKCR; Subkey: ".webm"; ValueType: string; ValueName: ""; ValueData: "DepxVideoFile"; Flags: uninsdeletevalue; Tasks: fileassoc
Root: HKCR; Subkey: ".avi"; ValueType: string; ValueName: ""; ValueData: "DepxVideoFile"; Flags: uninsdeletevalue; Tasks: fileassoc
Root: HKCR; Subkey: ".mov"; ValueType: string; ValueName: ""; ValueData: "DepxVideoFile"; Flags: uninsdeletevalue; Tasks: fileassoc
Root: HKCR; Subkey: ".mkv"; ValueType: string; ValueName: ""; ValueData: "DepxVideoFile"; Flags: uninsdeletevalue; Tasks: fileassoc

Root: HKCR; Subkey: "DepxVideoFile"; ValueType: string; ValueName: ""; ValueData: "Video File"; Flags: uninsdeletekey
Root: HKCR; Subkey: "DepxVideoFile\DefaultIcon"; ValueType: string; ValueName: ""; ValueData: "{app}\Depx.exe,0"
Root: HKCR; Subkey: "DepxVideoFile\shell\open\command"; ValueType: string; ValueName: ""; ValueData: """{app}\Depx.exe"" ""%1"""

; Startup
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "DepxProfessional"; ValueData: "{app}\Depx.exe --minimized"; Flags: uninsdeletevalue; Tasks: startup

; App paths
Root: HKLM; Subkey: "SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\Depx.exe"; ValueType: string; ValueName: ""; ValueData: "{app}\Depx.exe"; Flags: uninsdeletekey
Root: HKLM; Subkey: "SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\Depx.exe"; ValueType: string; ValueName: "Path"; ValueData: "{app}"

[Run]
Filename: "{app}\Depx.exe"; Description: "{cm:LaunchProgram,Depx Professional}"; Flags: nowait postinstall skipifsilent
Filename: "https://depx.io/quickstart"; Description: "View Quick Start Guide"; Flags: shellexec postinstall skipifsilent unchecked

[UninstallRun]
Filename: "{cmd}"; Parameters: "/C ""taskkill /im Depx.exe /f /t"""; Flags: runhidden

[Code]
var
  GPUPage: TInputOptionWizardPage;

function IsGPUSelected: Boolean;
begin
  Result := GPUPage.Values[0];
end;

procedure InitializeWizard;
begin
  // Create custom page for GPU selection
  GPUPage := CreateInputOptionPage(wpSelectTasks,
    'GPU Acceleration', 'Select GPU support options',
    'Do you want to install CUDA libraries for GPU acceleration?',
    True, False);
  GPUPage.Add('Install CUDA support (requires NVIDIA GPU)');
  GPUPage.Values[0] := True;
end;

function InitializeSetup: Boolean;
var
  ResultCode: Integer;
begin
  Result := True;
  
  // Check for .NET Framework
  if not RegKeyExists(HKEY_LOCAL_MACHINE, 'SOFTWARE\Microsoft\NET Framework Setup\NDP\v4\Full') then
  begin
    if MsgBox('.NET Framework 4.5 or later is required. Do you want to download it now?', mbConfirmation, MB_YESNO) = IDYES then
    begin
      ShellExec('open', 'https://dotnet.microsoft.com/download/dotnet-framework', '', '', SW_SHOW, ewNoWait, ResultCode);
      Result := False;
    end;
  end;
  
  // Check for Visual C++ Redistributables
  if not RegKeyExists(HKEY_LOCAL_MACHINE, 'SOFTWARE\Microsoft\VisualStudio\14.0\VC\Runtimes\x64') then
  begin
    if MsgBox('Visual C++ Redistributables are required. Do you want to download them now?', mbConfirmation, MB_YESNO) = IDYES then
    begin
      ShellExec('open', 'https://aka.ms/vs/17/release/vc_redist.x64.exe', '', '', SW_SHOW, ewNoWait, ResultCode);
      Result := False;
    end;
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
  begin
    // Create default directories
    ForceDirectories(ExpandConstant('{userappdata}\Depx\presets'));
    ForceDirectories(ExpandConstant('{userappdata}\Depx\temp'));
  end;
end;
