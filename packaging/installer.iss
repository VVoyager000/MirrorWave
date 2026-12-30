; MirrorWave Windows Installer Script (Inno Setup 6)
; Program directory vs. User Data Factory 100% separated — upgrades NEVER touch user data!

#ifndef DistDir
  #define DistDir "dist\MirrorWave"
#endif
#ifndef OutputDir
  #define OutputDir "release"
#endif

[Setup]
AppId={{8D6E1C4B-9B7A-4A2E-9F53-3A1B8E2C7F10}
AppName=MirrorWave
AppVersion=1.0.0
AppPublisher=MirrorWave Contributors
AppPublisherURL=https://github.com/VVoyager000/MirrorWave
DefaultDirName={localappdata}\Programs\MirrorWave
DefaultGroupName=MirrorWave
DisableProgramGroupPage=yes
LicenseFile={#DistDir}\LICENSE
OutputDir={#OutputDir}
OutputBaseFilename=MirrorWave-v1.0-Setup
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Types]
Name: "full"; Description: "Full Installation (Core + 6 One-Click Templates + Optional Plugins)"
Name: "compact"; Description: "Core Installation Only"
Name: "custom"; Description: "Custom Installation"; Flags: iscustom

[Components]
Name: "core"; Description: "MirrorWave Core Engine, 6 One-Click Templates, Portable FFmpeg & YuNet QA"; Types: full compact custom; Flags: fixed
Name: "desktopicon"; Description: "Create Desktop Shortcut"; Types: full custom
Name: "plugin_channels"; Description: "Optional External Plugin: WeChat Channels Playwright Uploader"; Types: full

[Files]
Source: "{#DistDir}\*"; DestDir: "{app}"; Excludes: "optional_plugins\*"; Flags: ignoreversion recursesubdirs createallsubdirs; Components: core
Source: "{#DistDir}\optional_plugins\channels-playwright\*"; DestDir: "{code:GetDataDir}\_runtime\plugins\channels-playwright"; Flags: ignoreversion recursesubdirs createallsubdirs skipifsourcedoesntexist; Components: plugin_channels

[Icons]
Name: "{group}\MirrorWave"; Filename: "{app}\MirrorWave.exe"
Name: "{autodesktop}\MirrorWave"; Filename: "{app}\MirrorWave.exe"; Components: desktopicon

[Run]
Filename: "{app}\MirrorWave.exe"; Description: "Launch MirrorWave now"; Flags: nowait postinstall skipifsilent

[Code]
var
  DataDirPage: TInputDirWizardPage;

procedure InitializeWizard;
begin
  DataDirPage := CreateInputDirPage(wpSelectDir,
    'Select User Data Factory Directory',
    'Where should MirrorWave store your 0-1-2-3-4-5-9 media factory and custom templates?',
    'Program upgrades only update the application folder and NEVER overwrite your works or user_config.yaml.',
    False, '');
  DataDirPage.Add('');
  DataDirPage.Values[0] := ExpandConstant('{userdocs}\MirrorWave_Data');
end;

function GetDataDir(Param: String): String;
begin
  Result := DataDirPage.Values[0];
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  StateDir, StateFile, JsonText, EscapedPath: String;
begin
  if CurStep = ssPostInstall then
  begin
    StateDir := ExpandConstant('{localappdata}\MirrorWave');
    ForceDirectories(StateDir);
    StateFile := StateDir + '\launcher_state.json';
    EscapedPath := DataDirPage.Values[0];
    StringChangeEx(EscapedPath, '\', '\\', True);
    JsonText := '{' + #13#10 + '  "data_root": "' + EscapedPath + '"' + #13#10 + '}' + #13#10;
    if not FileExists(StateFile) then
      SaveStringToFile(StateFile, JsonText, False);
  end;
end;
