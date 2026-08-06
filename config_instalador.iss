; Script do Inno Setup para o Fiscore ERP & Sicoob (Modo OneFile)
#define MyAppName "Fiscore"
#define MyAppVersion "1.0"
#define MyAppPublisher "Yunorats"
#define MyAppExeName "fiscore.exe"

[Setup]
AppId={{8A7E39B2-39C1-4B9F-9D4D-6C6D6864C8D1}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName=C:\Fiscore
DefaultGroupName={#MyAppName}
AllowNoIcons=yes

; Ícones e Imagens do Instalador (Certifique-se de que estão na mesma pasta do .iss)
SetupIconFile=fiscore.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
WizardImageFile=fiscore.bmp
WizardSmallImageFile=fiscore.bmp

PrivilegesRequired=admin
OutputBaseFilename=Fiscore_Setup
Compression=lzma
SolidCompression=yes
WizardStyle=modern

[Languages]
Name: "brazilianportuguese"; MessagesFile: "compiler:Languages\BrazilianPortuguese.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
; 1. Copia o executável único gerado pelo seu PyInstaller (--onefile)
Source: "dist\fiscore.exe"; DestDir: "{app}"; Flags: ignoreversion

; 2. Copia os diretórios essenciais para dentro do C:\Fiscore para o app achar os certificados e configs
Source: "certificados\*"; DestDir: "{app}\certificados"; Flags: ignoreversion recursesubdirs createallsubdirs; Check: DirExists(ExpandConstant('{src}\certificados'))
Source: "config\*"; DestDir: "{app}\config"; Flags: ignoreversion recursesubdirs createallsubdirs; Check: DirExists(ExpandConstant('{src}\config'))

[Dirs]
Name: "{app}\certificados"
Name: "{app}\logs"
Name: "{app}\config"

[Icons]
; Atalhos apontando para o executável com WorkingDir definido (essencial para caminhos relativos funcionarem)
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent