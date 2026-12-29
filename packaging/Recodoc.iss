[Setup]
AppId={{8F6E2A14-4C9B-4B73-A9D2-7E5C1B09F341}
AppName=Recodoc
AppVersion=1.3.2
AppVerName=Recodoc 1.3.2
AppPublisher=Recodoc
DefaultDirName={localappdata}\Programs\Recodoc
DefaultGroupName=Recodoc
DisableProgramGroupPage=yes
DisableWelcomePage=no
PrivilegesRequired=lowest
OutputDir=..\dist
OutputBaseFilename=Recodoc_Setup_v1.3.2
SetupIconFile=..\assets\recodoc.ico
UninstallDisplayIcon={app}\Recodoc.exe
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
WizardResizable=no
WizardImageStretch=yes
WizardImageFile=..\assets\setup_wizard_sidebar.bmp
WizardSmallImageFile=..\assets\setup_wizard_small.bmp
CloseApplications=yes
RestartApplications=yes
ArchitecturesInstallIn64BitMode=x64compatible

[Messages]
SetupWindowTitle=Recodoc 설치
WelcomeLabel1=Recodoc 설치를 시작합니다
WelcomeLabel2=녹음부터 기록까지, 더 간결하게.%n%n이 마법사는 로컬 AI 기반 진료 녹음·전사·요약 프로그램 Recodoc 1.3.2을 설치합니다.%n모든 음성과 기록 데이터는 외부 서버로 전송되지 않고 PC 내부에 안전하게 보관됩니다.
FinishedHeadingLabel=Recodoc 설치가 완료되었습니다
FinishedLabelNoIcons=Recodoc 1.3.2 설치를 마쳤습니다.%n지금 바로 로컬 진료 녹음과 AI 요약 워크플로를 시작할 수 있습니다.
FinishedLabel=Recodoc 1.3.2 설치를 마쳤습니다.%n지금 바로 실행하거나 바탕화면 바로가기로 시작할 수 있습니다.

[InstallDelete]
Type: files; Name: "{app}\bin\ffmpeg.exe"
Type: filesandordirs; Name: "{app}\_internal"

[Tasks]
Name: "desktopicon"; Description: "바탕화면에 Recodoc 바로가기 만들기"; GroupDescription: "추가 작업:"

[Files]
Source: "..\dist\Recodoc\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\Recodoc"; Filename: "{app}\Recodoc.exe"; IconFilename: "{app}\Recodoc.exe"
Name: "{group}\로컬 AI 자동 설치 (Ollama + Qwen 3.5)"; Filename: "{app}\setup_ollama.bat"
Name: "{group}\Recodoc 제거"; Filename: "{uninstallexe}"
Name: "{autodesktop}\Recodoc"; Filename: "{app}\Recodoc.exe"; IconFilename: "{app}\Recodoc.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\Recodoc.exe"; Description: "Recodoc 지금 실행 (앱 내 AI 모델 탭에서 LLM을 1클릭 다운로드/업데이트할 수 있습니다)"; Flags: nowait postinstall skipifsilent

[Code]
var
  PercentLabel: TNewStaticText;

procedure InitializeWizard();
var
  WarmWhite: TColor;
  NearBlack: TColor;
  MutedGray: TColor;
  MutedBlue: TColor;
begin
  // Web Landing Page Palette (BGR format for Delphi/Inno Setup)
  WarmWhite := $00F3F5F5;  // #F5F5F3
  NearBlack := $00171717;  // #171717
  MutedGray := $00777777;  // #777777
  MutedBlue := $00A87F64;  // #647FA8

  WizardForm.Color := WarmWhite;
  WizardForm.WelcomePage.Color := WarmWhite;
  WizardForm.FinishedPage.Color := WarmWhite;
  WizardForm.InnerPage.Color := WarmWhite;
  WizardForm.MainPanel.Color := WarmWhite;

  WizardForm.Font.Name := 'Malgun Gothic';
  WizardForm.Font.Color := NearBlack;

  WizardForm.WelcomeLabel1.Font.Name := 'Malgun Gothic';
  WizardForm.WelcomeLabel1.Font.Size := 13;
  WizardForm.WelcomeLabel1.Font.Style := [fsBold];
  WizardForm.WelcomeLabel1.Font.Color := NearBlack;

  WizardForm.WelcomeLabel2.Font.Name := 'Malgun Gothic';
  WizardForm.WelcomeLabel2.Font.Size := 9;
  WizardForm.WelcomeLabel2.Font.Color := MutedGray;

  WizardForm.FinishedHeadingLabel.Font.Name := 'Malgun Gothic';
  WizardForm.FinishedHeadingLabel.Font.Size := 13;
  WizardForm.FinishedHeadingLabel.Font.Style := [fsBold];
  WizardForm.FinishedHeadingLabel.Font.Color := NearBlack;

  WizardForm.FinishedLabel.Font.Name := 'Malgun Gothic';
  WizardForm.FinishedLabel.Font.Color := MutedGray;

  WizardForm.PageNameLabel.Font.Name := 'Malgun Gothic';
  WizardForm.PageNameLabel.Font.Style := [fsBold];
  WizardForm.PageNameLabel.Font.Color := NearBlack;

  WizardForm.PageDescriptionLabel.Font.Name := 'Malgun Gothic';
  WizardForm.PageDescriptionLabel.Font.Color := MutedGray;

  PercentLabel := TNewStaticText.Create(WizardForm.InstallingPage);
  PercentLabel.Parent := WizardForm.InstallingPage;
  PercentLabel.Top := WizardForm.ProgressGauge.Top + WizardForm.ProgressGauge.Height + ScaleY(10);
  PercentLabel.Left := WizardForm.ProgressGauge.Left;
  PercentLabel.Width := WizardForm.ProgressGauge.Width;
  PercentLabel.Font.Name := 'Malgun Gothic';
  PercentLabel.Font.Style := [fsBold];
  PercentLabel.Font.Color := MutedBlue;
  PercentLabel.Caption := '설치 준비 중... 0%';
end;

procedure CurInstallProgressChanged(CurProgress, MaxProgress: Integer);
var
  Pct: Integer;
begin
  if MaxProgress > 0 then
  begin
    Pct := (CurProgress * 100) div MaxProgress;
    if Pct > 100 then
      Pct := 100;
    PercentLabel.Caption := 'Recodoc 설치 진행 중... ' + IntToStr(Pct) + '%';
  end;
end;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if CurStep = ssPostInstall then
    PercentLabel.Caption := '설치 완료! 100%';
end;

function HasUninstallSwitch(const SwitchName: String): Boolean;
var
  I: Integer;
begin
  Result := False;
  for I := 1 to ParamCount do
  begin
    if CompareText(ParamStr(I), SwitchName) = 0 then
    begin
      Result := True;
      Exit;
    end;
  end;
end;

function GetCustomDataDir(): String;
var
  CustomDir: String;
begin
  CustomDir := ExpandConstant('{param:DATADIR|}');
  if CustomDir <> '' then
    Result := CustomDir
  else
    Result := ExpandConstant('{localappdata}\Recodoc');
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
var
  ResultCode: Integer;
  DataDir: String;
  PurgeAll: Boolean;
begin
  if CurUninstallStep = usUninstall then
  begin
    // Always remove Windows logon startup entry (HKCU Run + legacy schtasks)
    RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Recodoc');
    Exec('schtasks.exe', '/Delete /F /TN Recodoc', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);

    DataDir := GetCustomDataDir();
    if DirExists(DataDir) then
    begin
      if UninstallSilent() then
      begin
        PurgeAll := HasUninstallSwitch('/PURGEDATA');
      end
      else
      begin
        PurgeAll := (MsgBox(
          'Recodoc 제거 방식을 선택해 주세요.' + #13#10 + #13#10 +
          '• [예] 프로그램 + 모든 사용자 정보(설정, DB, 로그, 로컬 녹음)까지 완전 삭제' + #13#10 +
          '• [아니오] 프로그램만 제거 (사용자 설정과 로컬 데이터는 보존)' + #13#10 + #13#10 +
          '대상 데이터 폴더: ' + DataDir,
          mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES);
      end;

      if PurgeAll then
      begin
        DelTree(DataDir, True, True, True);
      end;
    end;
  end;
end;












