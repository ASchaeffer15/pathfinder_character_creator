; Inno Setup Script for Pathfinder 2e Character Forge & AI Studio
; Compiles the entire project into a single-file Windows setup installer.
; Requires Inno Setup 6 (https://jrsoftware.org/isdl.php)

#define MyAppName "Pathfinder 2e Character Forge & AI Studio"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "Pathfinder AI Studio"
#define MyAppExeName "Launch_Pathfinder.exe"
#define MyAppInstallerName "Install_Prerequisites.exe"

[Setup]
AppId={{D37F2C0B-976E-4E61-8C1B-94738C2652B0}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={autopf}\Pathfinder 2e Character Forge
DefaultGroupName={#MyAppName}
AllowNoIcons=yes
OutputDir=..\dist_installer
OutputBaseFilename=Pathfinder2e_Full_Installer
SetupIconFile=app.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest
DisableProgramGroupPage=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; Copy project files excluding git, caches, virtualenvs, local model weights, and raw scraper dumps
Source: "..\\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: ".git\*,.github\*,venv\*,.venv\*,__pycache__\*,*.pyc,node_modules\*,frontend\node_modules\*,models\*,aon_scraper\raw\*,aon_scraper\sorted\*,aon_scraper\parsed\*,data\srd_vault\*,data\pfsrd2_cache\*,data\hf_token.json,data\compute_config.json,data\characters.db*,dist_installer\*,*.gguf,*.bin,*.safetensors,*.tmp,*.log"

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\installer\app.ico"
Name: "{group}\Prerequisites Setup & Repair"; Filename: "{app}\{#MyAppInstallerName}"; IconFilename: "{app}\installer\app.ico"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\installer\app.ico"; Tasks: desktopicon

[Run]
; Run prerequisite installer after extraction
Filename: "{app}\{#MyAppInstallerName}"; Description: "Install Python prerequisites and configure AI environment"; Flags: postinstall skipifsilent nowait
