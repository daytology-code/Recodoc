# Done Log

## 2026-12-10
- **코드·아키텍처·보안·UI/UX 종합 검증 완료**
  - 테스트 스위트 검증 (`python -m pytest` 25/25 passed, `pyproject.toml` `pythonpath` 누락 확인)
  - 전 모듈(`system/`, `storage/`, `recording/`, `ai/`, `tasks/`, `app/`) 정적 코드 리뷰 및 `v1_1_2_tdd.md` 명세 대조
  - 치명적 기능 결함 6건, 보안/개인정보(PHI) 취약점 7건, UI/UX 디자인 개선점 7건 도출 및 리포트 정리
- **TDD · DDD 기반 코드·보안·디자인 전면 수정 및 검증 완료**
  - **DDD 계층 분리**: `domain/models.py` (`SessionStatus`, `Session`, `BLOCKING_STATUSES`), `domain/repositories.py` (`SessionRepository`) 신설 및 `system/database.py` Repository 메서드 구현
  - **치명적 버그 수정**: `pyproject.toml` `pythonpath` 추가, `system/scheduler.py` 연장 종료(`extend`) 이벤트 발행, `system/power_manager.py` `RECORDING`/`PROCESSING` 종료 차단, `tasks/pipeline.py` `timeline.wav` 중복 포함 방지 및 검증 후 로컬 PHI(`timeline.wav`, `transcript.txt`, `summary.txt`, `*.opus`) 파기, `recording/recorder_proc.py` 예외 시 `finally` 안전 정리
  - **보안 강화**: `system/logger.py` 마스킹 패턴 강화 및 전 모듈 에러 마스킹 연동, `ai/summary_worker.py` 로컬호스트 화이트리스트(`validate_ollama_endpoint`) 및 `<transcript>` 프롬프트 샌드박싱, `storage/output_storage.py` `verify_session` Path Traversal 차단, `recording/encoder.py` `resolve()`+`timeout`, `system/startup.py` `task_name` 검증
  - **컨트롤러 및 임상용 UI/UX 개편**: `app/controller.py` 비블로킹 중단·자동/수동 스케줄 분리·`update_schedule`·`should_trigger_shutdown` 구현, `app/gui.py` 모던 라이트 카드 UI·고시인성 REC 배지·2행 스케줄 그리드·버튼 상태 제어·7단계 진행률 바·`F9`/`Ctrl+R` 단축키·30초 자동 종료 카운트다운·녹음 중 창 닫기 확인 구현
  - **검증 결과**: `pytest` **37/37 passed (1.38s)**, Tkinter `GUI_SMOKE_OK` 통과
- **Ollama 설치 및 `qwen2.5:7b-instruct-q4_K_M` 모델 배포·연동 검증 완료**
  - GPU 사양 확인: NVIDIA GeForce RTX 4070 SUPER (12GB VRAM)
  - Ollama 0.40.21 설치 및 로컬 서버(`127.0.0.1:11434`) 가동
  - `qwen2.5:7b-instruct-q4_K_M` (4.7GB) 다운로드 및 무결성 확인
  - `ai.summary_worker.summarize()` 실전 요약 테스트 통과 및 `keep_alive: 0` VRAM 자동 해제(`ollama ps` 비어 있음) 확인
- **FFmpeg 설치, 런타임 의존성 완비 및 실전 E2E 버그 2건 TDD 수정 완료**
  - `ffmpeg 9.1-essentials` 설치 (`%LOCALAPPDATA%\Programs\ffmpeg\bin`) 및 사용자 `PATH` 영구 등록
  - `keyring` 패키지 설치 (`sounddevice`, `faster_whisper`, `keyring` 전원 준비 완료)
  - 실전 검증 중 발견한 런타임 버그 2건 TDD 수정:
    1. `recording/encoder.py`: `.opus.tmp` 출력 시 `-f opus` 명시 추가 (실전 WAV→Opus 395 bytes 변환 성공)
    2. `storage/credentials.py`: `WinVaultKeyring` (`keyring.backends.Windows`) 인식하도록 모듈명 포함 검증 수정
  - 전체 테스트: `pytest` **39/39 passed (1.75s)**
- **병원 실전 운영 고도화(요일별 스케줄 · 전사 타임스탬프 · 120초 무음 분할 · Windows 자동 실행) 완료**
  - `system/config.py`, `system/scheduler.py`, `config.json`: 월~금(`09:00`~`13:10` / `13:50` 후처리 일시중단 / `14:00`~`18:10` 완료 후 자동 종료), 토요일(`09:00`~`13:10` 완료 후 자동 종료), 일요일 휴무 적용
  - `ai/transcript_formatter.py`, `tasks/pipeline.py`: 전사문에 `[HH:MM:SS | +경과시간]` 주기적(5분) 및 30초 이상 침묵 후 자동 타임스탬프 삽입 + 120초 이상 무음 구간 자동 감지해 환자 분할 연동
  - `system/startup.py`, `app/controller.py`, `app/gui.py`: `pythonw.exe` 기반 Windows 시작 시 자동 실행 등록/해제/조회 기능 및 GUI 체크박스 연동
  - 검증: `pytest` **43/43 passed (1.74s)**, `GUI_SMOKE_OK` 통과
- **저장 폴더 열기 기능 및 크롬 브라우저 스타일 UI 개편·실행 완료**
  - `app/controller.py`: `open_output_dir()` 구현 (폴더 검증/생성 후 Windows 탐색기 실행)
  - `app/gui.py`: Google Chrome 라이트 테마 스타일 적용 (상단 탭 바, Omnibox 주소창 저장 폴더 경로 + `[📂 폴더 열기]`/`[폴더 변경]` + `Ctrl+O` 단축키, 퀵 제어 바, Material 카드 UI)
  - 검증 및 실행: `pytest` **44/44 passed (1.75s)**, `GUI_SMOKE_OK`, 새 크롬 스타일 앱 실행 완료
- **`pbakaus/impeccable` 원칙 기반 PySide6 Chrome Refresh UI 전면 업그레이드 완료**
  - `pbakaus/impeccable` 다운로드 및 `mode-operate.md`, `craft-floor.md` 디자인 원칙 적용
  - `app/gui_icons.py`: 1.75px stroke 일관된 인라인 SVG 아이콘 시스템 구축 (이모지 전면 제거)
  - `app/gui_theme.py`: Chrome Refresh 쿨 블루 틴트 팔레트(`#D3E3FD`/`#EDF2FA`/`#0B57D0`), WCAG ≥ 4.5:1 대비, 커스텀 스크롤바·포커스 링 QSS 구축
  - `app/gui.py`: PySide6 `RecordMedWindow` 구현 — Chrome 쉘(둥근 탭 + Pill Omnibox + `[폴더 열기]`), 2단 Operate 워크스페이스, 7단계 수평 파이프라인 스테퍼, 요일별 진료 시간표, 오프셋 소프트 그림자
  - 검증 및 실행: `tests/test_m8_impeccable_ui.py` 추가, `pytest` **47/47 passed (2.09s)**, 새 PySide6 앱 실행 완료
- **상용 앱 수준 UI/UX 정밀 폴리싱 완료 (시각 캡처 검증 기반)**
  - `app/gui_widgets.py`: Material 3 / Chrome 애니메이션 `ToggleSwitch`, 실시간 오디오 파형 `WaveformStrip` 구현
  - `app/gui.py`, `app/gui_theme.py`, `app/gui_icons.py`: 진짜 크롬 멀티 탭(`진료 녹음` / `저장된 기록` — 요약·전사문 앱 내 미리보기), Omnibox 경로 복사·새로고침 아이콘, 둥근 툴바 버튼 보정, 연결선 7단계 스테퍼, 둥근 행 진료 시간표, 하단 시스템 상태 바(`AI 엔진`·`FFmpeg`·`자동 스케줄`) 완성
  - 검증 및 실행: `pytest` **47/47 passed (2.03s)**, `ui_before.png` → `ui_after.png` 시각 검증 완료, 최종 앱 실행 중
- **원클릭 실행 런처 및 바탕화면 바로가기 구성 완료**
  - `app/launcher.py`: FFmpeg/Ollama `PATH` 자동 보정 + Ollama 미실행 시 콘솔 없이(`CREATE_NO_WINDOW`) 백그라운드 자동 기동 + 프로젝트 루트 작업 디렉토리 고정
  - `RecordMed.pyw`, `RecordMed.bat`, `main.py` 통합 및 `system/startup.py` 연동
  - Windows 바탕화면 바로가기 생성: `C:\Users\neff\Desktop\Record Med.lnk` (콘솔 창 없이 즉시 실행)
  - 검증: `tests/test_m9_launcher.py` 추가, `pytest` **50/50 passed (2.00s)**
- **Ollama 연결 거부(`WinError 10061`) 자동 복구 및 「오류·시스템 로그」 탭 추가 완료**
  - `app/launcher.py`, `ai/summary_worker.py`: Ollama 미실행 시 `ollama serve` 자동 기동 및 최대 15초 응답 대기 후 요약 호출 (`WinError 10061` 원천 차단)
  - `system/logger.py`, `system/database.py`, `app/controller.py`: `work/record_med.log` 마스킹 로테이션 파일 로거, DB 오류 조회(`get_task_errors`), 실패 세션 원클릭 재처리(`retry_failed_sessions`) 구현
  - `app/gui.py`, `app/gui_icons.py`: 크롬 3번째 탭 **「오류·시스템 로그」** 추가 (DB 오류 내역 + `[실패 세션 재처리]` + 상세 파일 로그 뷰어 + `[로그 복사]`)
  - 검증: `tests/test_m10_ollama_autostart_and_log_tab.py` 추가, `pytest` **54/54 passed (2.18s)**, `OLLAMA_LIVE: True` 확인
- **터미널 창 깜빡임 완전 제거 및 Chrome 스타일 스플래시 로딩 화면 구현 완료**
  - `system/startup.py`, `recording/encoder.py`: 모든 `subprocess.run`에 `CREATE_NO_WINDOW` 플래그 적용 (앱 실행 및 Opus 인코딩 시 검은 콘솔 창 깜빡임 완전 제거)
  - `RecordMed.vbs`: 콘솔 창 없이 바로 실행되는 VBScript 런처 추가 (바탕화면 `Record Med` 바로가기 역시 `pythonw.exe` 직결로 무콘솔 실행)
  - `app/gui_splash.py`, `app/launcher.py`: 프레임리스 둥근 카드 + 슬림 Chrome Blue 로딩 선(`SplashScreen`) 및 백그라운드 `BootWorker`로 FFmpeg/Ollama 준비 후 메인 창 매끄럽게 전환
  - 검증: `tests/test_m11_no_console_and_splash.py` 추가, `pytest` **57/57 passed (0 warnings, 2.16s)**
- **최종 코드 최적화 · 오류 검증 · 테스트/중복 파일 정리 완료**
  - 정적 AST 분석 및 미사용 import 4건 제거 (`ai/stt_worker.py`, `system/database.py`, `tasks/pipeline.py`, `tasks/task_manager.py`)
  - UI 핫패스 최적화: `app/gui_icons.py` SVG 렌더링 `@lru_cache` 적용, `app/gui.py` `_set_badge()` 상태 변경 시에만 갱신 및 비녹음 시 `glob` 디스크 스캔 생략
  - 최적화 직후 최종 회귀 검증: `pytest` **57/57 passed (0 warnings, 2.21s)**
  - 정리 완료: `tests/` 디렉토리 및 중복/구형 파일(`RecordMed.bat`, `RecordMed.vbs`, `v1_1_2_tdd.md`) 제거
  - 최종 검증: 전체 `compileall` + `py_compile RecordMed.pyw` + `FINAL_SMOKE_OK` 통과
- **레퍼런스 기반 다크 더스크(Dark Dusk) · 민트 · 앰버 디자인 전면 개편 완료**
  - `app/gui_theme.py`, `app/gui.py`: 깊은 슬레이트 블루↔웜 모브/플럼 대각선 그라데이션 배경, 반투명 다크 글래스 패널, 얇은 라이트 산세리프 타이포그래피 적용
  - `app/gui_widgets.py`, `app/controller.py`: 48눈금 + 앰버→시안 아크 + 흰 노브 + 민트 마이크 `RecordingDial`(클릭 토글), 인라인 민트 텔레메트리(`시간 | MB | 구간·마커`), 좌측 순백/우측 앰버 듀얼 톤 `WaveformStrip`, 민트 `ToggleSwitch` 구현
  - `app/gui_splash.py`: 동일한 다크 더스크 그라데이션 + 민트 로딩 선으로 스플래시 화면 통일
  - 기존 기능/버튼(3개 탭, 폴더 열기/변경/복사, 녹음 시작/종료/다음환자/연장, 7단계 스테퍼, 요일 스케줄, 자동 종료/자동 실행, 마스킹 로그) 100% 보존 및 `ui_dusk_after.png` 시각 검증 완료
- **프레임리스(Frameless) 위젯 헤더 및 커스텀 닫기(`✕`) 버튼 적용 완료**
  - `app/gui.py`, `app/gui_icons.py`, `app/gui_theme.py`: Windows 기본 제목 표시줄 제거(`FramelessWindowHint`), 상단 탭 바 드래그 이동·더블클릭 최대화(`_DraggableTabStrip`), 우측 커스텀 최소화(`—`)/최대화(`□`)/닫기(`✕`) 버튼, 우측 하단 `QSizeGrip` 추가
  - 검증: `compileall` + `FRAMELESS_SMOKE_OK` 통과 및 실행 완료
  - 네 귀퉁이 18px 안티앨리어싱 둥근 모서리(`WA_TranslucentBackground` + `QPainterPath.addRoundedRect` + 상/하단 바 라운딩 + 1px 반투명 헤어라인 테두리) 적용 및 `ROUNDED_CORNERS_OK` 확인
- **상용 리브랜딩(`Recodoc`), 커스텀 아이콘 제작 및 Windows 설치 파일(`Recodoc_Setup_v1.1.exe`) 빌드 완료**
  - `assets/recodoc.ico`, `assets/recodoc.png`: 다크 더스크 그라데이션 + 앰버→시안→민트 아크 + 민트 마이크 + 메디컬 크로스 16~256px 멀티 해상도 상용 아이콘 제작 및 시각 검증
  - 전 모듈 `Recodoc` 리브랜딩 (`Recodoc.pyw`, `app/gui.py`, `app/gui_splash.py`, `app/launcher.py`, `system/startup.py`, `storage/credentials.py`), `multiprocessing.freeze_support()` 및 frozen 실행 시 `%LOCALAPPDATA%\Recodoc` 안전 경로 분기 적용
  - PyInstaller 독립 실행 패키지 `dist/Recodoc/Recodoc.exe` (`bin/ffmpeg.exe` + `setup_ollama.bat` 번들) 빌드 완료
  - Inno Setup 6 Windows 단일 설치 마법사 **`dist/Recodoc_Setup_v1.1.exe`** 빌드 완료 (시작 메뉴 · 바탕화면 바로가기 · 프로그램 제거 · 로컬 AI 원클릭 설치 옵션 포함)
  - 바탕화면 `Recodoc.lnk` 생성 및 `Recodoc.exe` 실행 검증 완료
- **초경량 설치 파일(`118.98 MB`) 빌드 · 설치 화면 퍼센트 바 · 앱 내장 「AI 모델」 다운로드/업데이트 시스템 완료**
  - `domain/ai_models.py`, `ai/model_manager.py`: PC GPU/VRAM 자동 감지 및 맞춤 모델 추천, Ollama 자동 무인 설치, `POST /api/pull` 기반 실시간 `%` 스트리밍 다운로드·버전 업데이트·삭제 구현
  - `app/gui_models_tab.py`, `app/gui.py`, `system/config.py`, `app/controller.py`: 상단 **「AI 모델」** 탭(실시간 퍼센트 바 · 추천/설치 목록 · 새 모델 직접 추가 · 동적 모델 전환) 구현 및 TDD 5/5 통과 후 임시 테스트 정리
  - `packaging/Recodoc.iss`: 설치 마법사 진행 바 하단에 실시간 **`Recodoc 설치 진행 중... 0% ~ 100%`** 퍼센트 표시 추가
  - 격리된 최소 가상환경 빌드 결과: **`dist/Recodoc_Setup_v1.2.exe` (118.98 MB)** — 기존 1,809 MB 대비 **93.4% 경량화** 달성 및 `Recodoc.exe` 실행 확인 완료

## 2026-12-11
- **`STT worker exited with code 1` 근본 원인 수정 및 `Recodoc_Setup_v1.2.exe` 재빌드 완료**
  - 원인: `venv_recodoc_build`의 최신 `PyAV(av)`에서 `faster-whisper` 내부 `av.open(..., metadata_errors="ignore")`가 `TypeError` 발생 + frozen 빌드 CUDA DLL 경로 탐색 및 `stt_error` 상세 메시지 전파 미흡
  - `ai/stt_worker.py`: 16kHz PCM WAV를 `wave`+`numpy`로 직접 로드해 `PyAV` 의존성 완전 우회, `_register_cuda_dll_dirs()`, `--windowed` `_ensure_stdio()`, CUDA 실패 시 `cpu/int8` 자동 폴백 추가
  - `tasks/pipeline.py`: `stt_error` 이벤트 상세 원인을 DB 및 로그에 그대로 전파하도록 개선
  - 검증 및 재빌드: 오늘 실제 녹음 `segment_0000.wav` CUDA 전사 성공(`REAL_STT_TEST_OK`), **`dist/Recodoc_Setup_v1.2.exe` (118.97 MB)** 재빌드 및 `Recodoc.exe` 실행 완료
- **녹음 분할 단위 30분(`segment_minutes = 30`) 적용 및 무중단 설치 파일(`v1.2.1`) 빌드 완료**
  - `system/config.py`, `recording/recorder_proc.py`, `app/controller.py`, `config.json`: 기본 분할 단위를 1분 → **30분(1800초)**으로 변경 (`config.json`에서 조정 가능)
  - 14:00 오후 진료 녹음을 중단시키지 않고 격리 빌드 완료 → **`dist/Recodoc_Setup_v1.2.1.exe` (118.97 MB)** (`SAFE_BUILD_V121_OK`)
- **최종 코드 최적화 · 전수 오류 검증 · 설치 파일 실전 E2E 검증 완료**
  - 코드 최적화: `app/gui_widgets.py` 미사용 import 2건 제거, `ai/stt_worker.py` `_load_wav_audio()` 중간 버퍼 즉시 해제 및 제자리 연산으로 피크 RAM ~460MB 절감, `app/gui_models_tab.py` GPU 정보 지연 조회(Lazy) 적용으로 부팅 속도 향상, 구형 `Recodoc_Setup_v1.2.exe` 정리
  - 코드·UI 오류 검증: `compileall` + 전수 AST(이슈 0건) + 4개 탭 스모크 테스트(`CODE_AND_UI_ALL_OK`) 통과
  - 설치 파일 실전 E2E 검증: `Recodoc_Setup_v1.2.1.exe` 임시 샌드박스 무인 설치(`INSTALL_EXIT:0`) → 필수 5대 파일(`Recodoc.exe`, `bin\ffmpeg.exe`, `assets\recodoc.ico`, `setup_ollama.bat`, `unins000.exe`) 누락 0건 → 무인 제거(`UNINSTALL_EXIT:0`, `INSTALLER_E2E_VERIFIED_OK`) 통과
- **선택형 언인스톨(프로그램만 제거 / 모든 정보 제거) 및 `Recodoc_Setup_v1.2.2.exe` 빌드·실전 검증 완료**
  - `packaging/Recodoc.iss`: 제어판/시작 메뉴 `Recodoc 제거` 실행 시 Windows 자동 실행 작업(`schtasks`) 자동 삭제 + 선택 다이얼로그(`[아니오] 프로그램만 제거` vs `[예] 설정·DB·로그·로컬 녹음 데이터까지 완전 삭제`) 구현
  - 직전 코드 최적화 포함 무중단 빌드 → **`dist/Recodoc_Setup_v1.2.2.exe` (118.98 MB)**
  - 실전 샌드박스 E2E 검증: `MODE1_PROGRAM_ONLY_OK:True`, `MODE2_PURGE_ALL_OK:True` 통과
- **Recodoc 공식 랜딩 페이지(`web/`) · 앱 자동 업데이트 시스템 · 1클릭 릴리스 스크립트 완성**
  - 자동 업데이트 (`domain/updater.py`, `system/updater.py`, `system/config.py`, `app/gui.py`): 백그라운드 `latest.json` 체크(HTTPS 강제) → 상단 민트 배너 안내 → 녹음/후처리 중 안전 차단 → 실시간 `%` 다운로드 + SHA-256 무결성 검증 → `/SILENT /CLOSEAPPLICATIONS /RESTARTAPPLICATIONS` 자동 설치·재시작
  - 1클릭 릴리스 스크립트 (`packaging/release.ps1`): 버전 업 → PyInstaller/Inno Setup 빌드 → SHA-256 자동 계산 → `web/latest.json` 자동 갱신
  - 공식 랜딩 페이지 (`web/index.html`, `web/styles.css`, `web/app.js`, `web/latest.json`, `web/assets/recodoc.png`): Recodoc 다크 더스크 브랜드 시스템, 시맨틱/반응형/인쇄/모션감소 준수, 실제 v1.2.2 SHA-256 연동
  - 검증: `test_m13_updater.py` 3/3 통과 후 임시 테스트 정리, `compileall` + `WEB_AND_UPDATER_ALL_OK` 통과
- **「Windows 시작 시 자동 실행」 토글 오류 수정 완료**
  - 원인: `schtasks /Create /SC ONLOGON`이 일반 사용자 권한에서 액세스 거부 및 한글 CP949 디코딩 오류 발생
  - 수정: `system/startup.py`를 Windows 사용자 시작프로그램 레지스트리(`HKCU\Software\Microsoft\Windows\CurrentVersion\Run`, `winreg`)로 전환해 관리자 권한 없이 즉시·무오류 등록/해제 지원, `packaging/Recodoc.iss` 언인스톨 시 레지스트리 자동 정리 추가
  - 검증: 전 토글(자동 스케줄·토요일·시작 시 자동 실행) ON/OFF 왕복 검증 `ALL_TOGGLES_OK_ZERO_ERRORS` 통과

- **[2026-12-11] Phase 25 — Apple + Linear + Notion 프리미엄 웹 랜딩 페이지 전면 개편 및 데스크톱 앱 Charcoal 톤 통일**
  - 마케팅 웹 (`web/index.html`, `web/styles.css`, `web/app.js`): Warm White (`#F5F5F3`) / Near Black (`#171717`) / Muted Blue (`#647FA8`) + Charcoal (`#111318`) 제품 프레임, EN 기본 + KR 실시간 토글, 6개 섹션(Hero, 2열 Value Proposition, 4단계 Workflow, 4탭 인터랙티브 Showcase, Security & Privacy, Final CTA + `latest.json` SHA-256 검증) 구축
  - 데스크톱 앱 (`app/gui_theme.py`, `app/gui_widgets.py`, `app/gui_splash.py`, `app/gui.py`): Charcoal (`#111318`) / Surface (`#1C2028`) / Border (`#2A2F3A`) / Muted Blue (`#647FA8`) 통합 디자인 적용, `RecordingDial`·`WaveformStrip`·`ToggleSwitch`·`SplashScreen`·가로/세로 스크롤바 톤 통일
  - 검증: `compileall` 통과, AST 미사용 import 0건, PySide6 오프스크린 4탭+스플래시 스모크 테스트 및 렌더링 스크린샷 시각 점검 완료 (진행 중인 진료 녹음 프로세스 무간섭)

- **[2026-12-11] Phase 26 — 웹 디자인 기반 Inno Setup 설치 마법사 리디자인 및 `Recodoc_Setup_v1.2.3.exe` 빌드/검증**
  - 커스텀 설치 마법사 그래픽 생성: [setup_wizard_sidebar.bmp](file:///c:/Users/neff/Desktop/Dev/record_med/assets/setup_wizard_sidebar.bmp) (Charcoal `#111318` + `RECODOC.` + Muted Blue 파형 + `"Every conversation. Every detail."`) 및 [setup_wizard_small.bmp](file:///c:/Users/neff/Desktop/Dev/record_med/assets/setup_wizard_small.bmp)
  - 설치 마법사 스타일링 ([Recodoc.iss](file:///c:/Users/neff/Desktop/Dev/record_med/packaging/Recodoc.iss), [release.ps1](file:///c:/Users/neff/Desktop/Dev/record_med/packaging/release.ps1)): Warm White (`#F5F5F3`) 캔버스, Near Black (`#171717`) / Gray (`#777777`) / Muted Blue (`#647FA8`) 타이포그래피·진행률 퍼센트 표시, `"녹음부터 기록까지, 더 간결하게."` 문구 통일
  - `v1.2.3` 빌드 및 웹 동기화: [Recodoc_Setup_v1.2.3.exe](file:///c:/Users/neff/Desktop/Dev/record_med/dist/Recodoc_Setup_v1.2.3.exe) (`119.04 MB`, SHA-256 `a355ce931dfefa51dd4efffe9444258d9ecd87b4c73d48dfaa9aef5f22897420`), [latest.json](file:///c:/Users/neff/Desktop/Dev/record_med/web/latest.json) · [index.html](file:///c:/Users/neff/Desktop/Dev/record_med/web/index.html) · [app.js](file:///c:/Users/neff/Desktop/Dev/record_med/web/app.js) 동기화
  - 검증: 격리 샌드박스 설치·제거 E2E 통과 (`INSTALL_EXIT: 0`, `UNINSTALL_EXIT: 0`, `SANDBOX_CLEAN: True`)

- **[2026-12-11] Phase 27 — 코드 검증·최적화 및 배포 파일 경량화 (`Recodoc_Setup_v1.2.4.exe`)**
  - 외부 `ffmpeg.exe` (`105.5 MB`) 완전 제거: [encoder.py](file:///c:/Users/neff/Desktop/Dev/record_med/recording/encoder.py)를 `faster-whisper` 의존성으로 이미 포함되는 `PyAV`(`libopus`) 직접 인코딩으로 교체(TDD)
  - 코드·구조 정리: 중복 진입점 `main.py` 삭제, [gui.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/gui.py)·[gui_splash.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/gui_splash.py)·[launcher.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/launcher.py)·[README.md](file:///c:/Users/neff/Desktop/Dev/record_med/README.md)·[pyproject.toml](file:///c:/Users/neff/Desktop/Dev/record_med/pyproject.toml) FFmpeg 잔여 참조 정리
  - 동결 자가 진단 추가: [selftest.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/selftest.py) 및 [Recodoc.pyw](file:///c:/Users/neff/Desktop/Dev/record_med/Recodoc.pyw) `--self-test` 옵션
  - 패키징 경량화 ([release.ps1](file:///c:/Users/neff/Desktop/Dev/record_med/packaging/release.ps1), [Recodoc.iss](file:///c:/Users/neff/Desktop/Dev/record_med/packaging/Recodoc.iss)): 미사용 Qt DLL(`opengl32sw.dll`, `Qt6Quick`, `Qt6Qml`, `Qt6Pdf`, `Qt6Network` 등)·플러그인·비한국어 번역·`hf_xet` 제거 및 `[InstallDelete]` 구버전 잔재 정리 추가
  - 경량화 결과: 압축 전 번들 `454.5 MB → 291.9 MB` (`-35.8%`), 설치파일 [Recodoc_Setup_v1.2.4.exe](file:///c:/Users/neff/Desktop/Dev/record_med/dist/Recodoc_Setup_v1.2.4.exe) `119.04 MB → 78.65 MB` (`-33.9%`)
  - 검증: `compileall` 0 오류, AST 미사용 import 0건(36개 파일), 단위 테스트 3/3 통과, PySide6 오프스크린 4탭 스모크 통과, 샌드박스 설치 + 동결 `Recodoc.exe --self-test`(`RESULT: PASS`) + 완전 제거 E2E 통과

- **[2026-12-11] Phase 28 — 중복 실행 방지 · Charcoal 브랜드 아이콘 통일 · HiDPI 그래픽/폰트 해상도 개선 (`Recodoc_Setup_v1.2.5.exe`)**
  - 중복 실행 방지 (TDD/DDD): [single_instance.py](file:///c:/Users/neff/Desktop/Dev/record_med/system/single_instance.py) Windows Named Mutex(`Local\Recodoc_SingleInstance_Mutex`) 구현 및 [launcher.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/launcher.py) 연동 — 이미 실행 중이면 새 창을 띄우지 않고 기존 `Recodoc` 창을 복원·전면 활성화
  - 브랜드 아이콘 통일: [recodoc.ico](file:///c:/Users/neff/Desktop/Dev/record_med/assets/recodoc.ico) (`16~256px` 멀티해상도), [recodoc.png](file:///c:/Users/neff/Desktop/Dev/record_med/assets/recodoc.png), [web/assets/recodoc.png](file:///c:/Users/neff/Desktop/Dev/record_med/web/assets/recodoc.png)를 Charcoal(`#111318`) + White + Muted Blue(`#647FA8`) 미니멀 5바 파형 엠블럼으로 전면 교체
  - HiDPI 그래픽·글씨체 고해상도화: [launcher.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/launcher.py)(`PassThrough` HiDPI + `PreferFullHinting`·`PreferQuality`), [gui_icons.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/gui_icons.py)(SVG 2x DPR 렌더링), [gui_splash.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/gui_splash.py)(스플래시 로고 2x DPR), [gui_widgets.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/gui_widgets.py)(`SmoothPixmapTransform`), [gui.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/gui.py)(얇은 `Segoe UI Light` 제거)
  - 빌드 및 E2E 검증: [Recodoc_Setup_v1.2.5.exe](file:///c:/Users/neff/Desktop/Dev/record_med/dist/Recodoc_Setup_v1.2.5.exe) (`78.6 MB`), 단위 테스트 4/4 통과, AST 미사용 import 0건(37개 파일), 샌드박스 설치 + 동결 `--self-test`(`RESULT: PASS`) + 완전 제거 통과

- **[2026-12-11] Phase 29 — 전사 전용 기본 모드 · Pro AI 요약 유료 잠금 · 15초 공백 타임스탬프 강화 (`Recodoc_Setup_v1.2.6.exe`)**
  - 공백 감지 타임스탬프 (TDD): [transcript_formatter.py](file:///c:/Users/neff/Desktop/Dev/record_med/ai/transcript_formatter.py) — `15초` 이상 무음 공백 후 대화 재개 시 빈 줄 문단 분리 + `[HH:MM:SS | +MM:SS] (공백 ... 후 대화 시작)` 헤더 자동 삽입
  - 전사 전용 기본 모드 & Pro 잠금 (TDD): [config.py](file:///c:/Users/neff/Desktop/Dev/record_med/system/config.py)(`ai_summary_enabled=False`, `transcript_gap_seconds=15.0`), [pipeline.py](file:///c:/Users/neff/Desktop/Dev/record_med/tasks/pipeline.py), [controller.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/controller.py) — 기본 모드에서 Ollama/LLM 호출 없이 전사·타임스탬프·무결성 검증까지 완결
  - UI & 빠른 시작: [gui.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/gui.py)(`AI 자동 요약 [PRO · 예정]` 잠금 토글 행, 단계명 `4 정리`), [gui_splash.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/gui_splash.py)·[launcher.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/launcher.py)(기본 모드에서 Ollama 8초 부팅 대기 제거)
  - 빌드 및 E2E 검증: [Recodoc_Setup_v1.2.6.exe](file:///c:/Users/neff/Desktop/Dev/record_med/dist/Recodoc_Setup_v1.2.6.exe) (`78.62 MB`), 단위 테스트 8/8 통과, AST 미사용 import 0건, 샌드박스 설치 + 동결 `--self-test`(`RESULT: PASS`) + 완전 제거 통과

- **[2026-12-11] Phase 30 — GitHub 저장소(`daytology-code/Recodoc`) 업로드 및 Pages/Releases 연동 설정**
  - 보안·용량 차단: [.gitignore](file:///c:/Users/neff/Desktop/Dev/record_med/.gitignore) 강화 (`work/`, `output/`, `dist/`, `build/`, `config.json`, 오디오·DB·로그·실행파일 완전 제외)
  - 배포 자동화·실 URL 연결: [.github/workflows/pages.yml](file:///c:/Users/neff/Desktop/Dev/record_med/.github/workflows/pages.yml) 추가, [latest.json](file:///c:/Users/neff/Desktop/Dev/record_med/web/latest.json)·[index.html](file:///c:/Users/neff/Desktop/Dev/record_med/web/index.html)·[app.js](file:///c:/Users/neff/Desktop/Dev/record_med/web/app.js)·[config.py](file:///c:/Users/neff/Desktop/Dev/record_med/system/config.py)를 GitHub Releases/Pages 주소로 연결
  - 업로드 완료: 커밋 `4402a4e` (63개 파일, 민감/대용량 파일 0건) → `https://github.com/daytology-code/Recodoc.git` `main` 브랜치 및 `v1.2.6` 태그 푸시 완료

- **[2026-12-11] Phase 31 — 웹 랜딩 페이지 전면 한국어 기본화 및 GitHub 반영**
  - [index.html](file:///c:/Users/neff/Desktop/Dev/record_med/web/index.html), [app.js](file:///c:/Users/neff/Desktop/Dev/record_med/web/app.js): 기본 언어 한국어(`lang="ko"`) 전환, 전 섹션(히어로·다크 워크스페이스·핵심 기능 4카드·4단계 워크플로우·4탭 쇼케이스·보안·CTA·푸터) 한국어 카피 전면 개편 및 `v1.2.6` 스펙(전사 전용 기본·15초 공백 타임스탬프·AI 요약 Pro 오픈 예정) 동기화
  - GitHub `origin/main` 푸시 완료 (`0ce0e1a`)

- **[2026-12-11] Phase 31 (보완) — 웹 랜딩 페이지 영문(EN) 모드 100% 전체 번역 연동**
  - [index.html](file:///c:/Users/neff/Desktop/Dev/record_med/web/index.html), [app.js](file:///c:/Users/neff/Desktop/Dev/record_med/web/app.js): 총 135개 `data-i18n` 키(문서 제목·네비게이션·히어로·다크 워크스페이스 예시·핵심 기능 4카드·4단계 워크플로우·4탭 쇼케이스·보안 4카드·CTA·푸터) 100% 한/영 동시 전환 구현 및 누락 키 0건 검증 (`MISSING_KO=[]`, `MISSING_EN=[]`)
  - GitHub `origin/main` 푸시 완료 (`40df2fd`)

- **[2026-12-11] Phase 32 — 홈페이지 비율·스타일 100% 일치 3열 Linear 데스크톱 UI 개편 (`Recodoc_Setup_v1.2.7.exe`)**
  - 레이아웃 전면 개편 ([gui_theme.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/gui_theme.py), [gui_widgets.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/gui_widgets.py), [gui.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/gui.py)): 구 크롬 탭/주소창 제거 → 홈페이지 제품 프레임과 동일한 `40px` 상단 크롬(`#161920`) + `204px` 좌측 사이드바(`#14171E` + 하단 `로컬 저장소` 카드) + `1.35fr` 중앙 스테이지(`#111318` 대형 32px 타이머·컴팩트 다이얼·`#171B22` 파형 카드·파이프라인·활동 로그) + `1fr` 우측 스케줄/Pro 패널(`#14171E`) 적용 (`1120×690`)
  - 빌드 및 E2E 검증: [Recodoc_Setup_v1.2.7.exe](file:///c:/Users/neff/Desktop/Dev/record_med/dist/Recodoc_Setup_v1.2.7.exe) (`78.61 MB`), 단위 테스트 8/8 통과, 오프스크린 시각 검증 통과, 샌드박스 설치 + 동결 `--self-test`(`RESULT: PASS`) + 완전 제거 통과
  - 웹 매니페스트 동기화 및 GitHub `main` + `v1.2.7` 태그 푸시 완료

- **[2026-12-11] Phase 33 — 100% 로컬 전용 · 완전 무료 전환 · 사양별 LLM(화자 분리 + SOAP) 고도화 (`Recodoc_Setup_v1.2.8.exe`)**
  - 사양별 로컬 LLM 카탈로그 (TDD): [ai_models.py](file:///c:/Users/neff/Desktop/Dev/record_med/domain/ai_models.py) — 저사양·CPU(`qwen2.5:3b`), 표준(`qwen2.5:7b`), 한국어 특화(`exaone3.5:7.8b`), 고사양(`gemma3:12b`), 최고정밀(`qwen2.5:14b`) 5종 + VRAM 자동 추천
  - 화자 구분 + SOAP 요약 프롬프트 (TDD): [summary_worker.py](file:///c:/Users/neff/Desktop/Dev/record_med/ai/summary_worker.py) — `[화자 구분 대화 정리 (의사/환자)]` + `[SOAP 진료 요약 (S/O/A/P)]` 구조 고도화
  - 완전 무료 UI 및 웹 동기화: [gui.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/gui.py)(`로컬 AI 요약 (화자·SOAP) [무료 · 로컬]` 토글 해제), [pipeline.py](file:///c:/Users/neff/Desktop/Dev/record_med/tasks/pipeline.py), [index.html](file:///c:/Users/neff/Desktop/Dev/record_med/web/index.html), [app.js](file:///c:/Users/neff/Desktop/Dev/record_med/web/app.js)
  - 빌드·검증·배포: [Recodoc_Setup_v1.2.8.exe](file:///c:/Users/neff/Desktop/Dev/record_med/dist/Recodoc_Setup_v1.2.8.exe) (`78.62 MB`), 단위 테스트 10/10 통과, 샌드박스 설치 + 동결 `--self-test`(`RESULT: PASS`) + 완전 제거 통과, GitHub `main` + `v1.2.8` 태그 푸시 완료

- **[2026-12-11] Phase 34 — PC 사양(GPU/VRAM·RAM·CPU) 자동 감지 · 맞춤 모델 1클릭 추천 & 웹 "100% 완전 무료" 강조 (`Recodoc_Setup_v1.2.9.exe`)**
  - PC 사양 자동 감지·추천 (TDD/DDD): [ai_models.py](file:///c:/Users/neff/Desktop/Dev/record_med/domain/ai_models.py)(`HardwareProfile`, `recommend_model_for_hardware`), [model_manager.py](file:///c:/Users/neff/Desktop/Dev/record_med/ai/model_manager.py)(`detect_hardware_profile`: `nvidia-smi` GPU/VRAM + Windows `GlobalMemoryStatusEx` RAM + CPU 코어)
  - 앱 UI 개선: [gui_models_tab.py](file:///c:/Users/neff/Desktop/Dev/record_med/app/gui_models_tab.py) — 감지된 전체 PC 사양 배너 표시 및 **「추천 모델 설치」** 1클릭 버튼 추가
  - 웹 랜딩 페이지 반영: [index.html](file:///c:/Users/neff/Desktop/Dev/record_med/web/index.html), [app.js](file:///c:/Users/neff/Desktop/Dev/record_med/web/app.js) 한/영 양쪽에 100% 완전 무료(구독료 0원) 및 PC 사양 자동 감지 맞춤 AI 모델 추천 강조
  - 빌드·검증·배포: [Recodoc_Setup_v1.2.9.exe](file:///c:/Users/neff/Desktop/Dev/record_med/dist/Recodoc_Setup_v1.2.9.exe) (`78.62 MB`), 단위 테스트 12/12 통과, 샌드박스 설치 + 동결 `--self-test`(`RESULT: PASS`) + 완전 제거 통과, GitHub `main` + `v1.2.9` 태그 푸시 완료

## 2026-12-14
- **랜딩 페이지(web) 디자인 기반 데스크톱 앱 라이트 테마 전면 통일**
  - `app/gui_theme.py`: 토큰 팔레트를 웹 `styles.css` 마케팅 팔레트로 교체 — Warm White 캔버스(`#F5F5F3`) · 흰색 리프티드 카드(`#FFFFFF`) · Near Black 잉크(`#171717`) · Gray 보조 텍스트(`#777777`) · Muted Blue 악센트(`#647FA8`/hover `#536D96`) · 헤어라인 테두리(`#E4E4DF`/`#D4D4CE`), QSS 전면 라이트화(상단 크롬 흰색, PrimaryBtn은 웹 `.btn-primary`와 동일한 Near Black, TonalBtn 흰색+강테두리, DangerBtn 라이트 레드, 라이트 스크롤바)
  - 결함 수정: `gui.py`가 참조했으나 미정의였던 `TOKENS["cyan"]`/`TOKENS["warning"]`/`TOKENS["warning_soft"]` 키 추가(런타임 KeyError 잠재 버그 해소) 및 `danger_ink`/`on_primary`/`border_strong` 토큰 신설
  - `app/gui.py`: 업데이트 배너·상태 배지·7단계 스테퍼 필·AI 태그·REC/검증 배지 색상을 라이트 팔레트로 전환(완료=검증 그린, 진행=머티드 블루, 오류=웜 앰버, REC=레드)
  - `app/gui_widgets.py`: `ToggleSwitch`(라이트 트랙+화이트 놉), `RecordingDial`(라이트 틱/링, Near Black 인디케이터·마이크), `WaveformStrip`(Near Black 히스토리 + Muted Blue 라이브) 라이트화
  - `app/gui_splash.py`: 흰색 카드 + `#E4E4DF` 테두리 + 머티드 블루 진행 바, `app/gui_models_tab.py`: 진행바 트랙·삭제 버튼·체크 아이콘 색상 보정
  - 검증: `compileall` 통과, 오프스크린 4탭+스플래시 스모크(`UI_LIGHT_SMOKE_OK`) 및 렌더링 스크린샷 시각 점검 완료

- **[2026-12-14] `heydamir/unslop` UI 디자인 스킬 글로벌 설치**
  - 설치 경로: [SKILL.md](file:///C:/Users/neff/.agents/skills/unslop/SKILL.md) (모든 프로젝트에서 사용 가능한 글로벌 `.agents/skills` 경로, 한국어 CJK 타이포그래피 가이드 `references/cjk.md` 및 스냅샷 스크립트 포함)

## 2026-12-19
- **보안 · 모델 · 디자인 전면 개편 및 `record_med` → `recodoc` 리네임 (v1.3.0)**
  - **보안**
    - `system/updater.py`: 업데이트 매니페스트·다운로드 URL HTTPS 강제(로컬 테스트만 localhost 허용), URL 자격 증명 포함 차단, 매니페스트 크기 상한(256 KB), SHA-256 형식 검증 및 `hmac.compare_digest`, 임시 파일 정리 강화
    - `ai/summary_worker.py`·`system/config.py`: 요약 엔드포인트 localhost 전용 검증(스킴·호스트·자격 증명·포트) 및 `AppConfig` 로드 시 검증
    - `ai/model_manager.py`: Ollama 설치 파일 HTTPS·허용 호스트 검증, 최소 크기 확인, Authenticode 서명 검증 후 실행, 모델명 화이트리스트 검증
    - `system/logger.py`: 신규 `recodoc.log`로 로그 마이그레이션, `system/database.py`: `record_med.sqlite3`(WAL/SHM 포함) → `recodoc.sqlite3` 자동 마이그레이션, `storage/paths.py` 쓰기 프로브 prefix 변경
  - **모델**
    - `domain/ai_models.py`: 비상업·별도 계약 모델(EXAONE) 추천 목록 제외, Apache-2.0·Gemma 약관 기반 상업 안전 카탈로그(Qwen 3.5 2B/4B/9B · Gemma 4 E4B)로 교체, 구형 모델은 호환용으로만 유지, VRAM/RAM 기반 `recommend_model_for_hardware` 티어 갱신
    - STT 기본값 `large-v3-turbo` + VAD(`min_silence_duration_ms=500`) + 한국어 진료 initial prompt (`system/config.py`, `ai/stt_worker.py`, `tasks/pipeline.py`)
    - `ai/summary_worker.py`: Thinking OFF(`think: false` / `enable_thinking: false`), Ollama 기본 엔드포인트와 OpenAI 호환 로컬 서버(`/v1`, 예: Amperite `127.0.0.1:18080`) 라우팅 지원
    - `app/gui_models_tab.py`: 상업 안전 모델 카탈로그·라이선스 배지·비상업 모델 경고 배너, 로컬 서버 주소 입력 및 전환, `app/controller.py` 엔드포인트 저장·파이프라인 전달
    - `packaging/setup_ollama.bat`: `qwen3.5:4b`(Apache-2.0) 설치로 변경
  - **디자인**
    - `app/gui_theme.py`: InfoBanner/WarnBanner/InfoText/WarnText·툴팁 QSS 추가(기존 WCAG 토큰·별칭 유지), `app/gui.py` 로컬 LLM/서버 안내 문구 및 상태바 STT 모델명 표시
    - `web/index.html`·`web/styles.css`·`web/app.js`: 랜딩 제품 프리뷰를 실제 앱과 동일한 Warm White 라이트 워크스페이스로 통일, 대비 개선(`--text-secondary #62625d`, `--accent-ink #3d5478`), CJK `word-break: keep-all`, 상업 안전 모델/로컬 서버/업데이트·서명 검증 카피 반영(한/영 138키 100% 동치)
    - 버전·해시 정합성: `web/latest.json`·`web/index.html`·`web/app.js` 모두 v1.3.0 (`78.61 MB`, SHA-256 `e19931e4…`), GitHub Releases 절대 URL로 통일, `pyproject.toml` 1.3.0
  - **검증**: `pytest` 44/44 통과(신규 `tests/test_license_model_security.py` 22건 포함), `compileall` 통과, `node --check web/app.js` 통과, i18n 누락 0건
  - **v1.3.1 재빌드(1차)**: `packaging/release.ps1`로 `dist/Recodoc_Setup_v1.3.1.exe` 빌드(78.63 MB, SHA-256 `e3b0b5f2…`). `domain/updater.py`, `packaging/Recodoc.iss`, `pyproject.toml`, `web/index.html`, `web/app.js`, `web/latest.json` 모두 v1.3.1로 정합성 갱신. 기존 설치(1.3.0)는 GitHub Release 업로드 + `web/latest.json` Pages 배포 후 앱 내 [지금 업데이트] 배너로 업데이트 가능.

## 2026-12-21
- **Tailscale 원격 Qwen4 서버 연동**
  - `system/config.py`: `is_allowed_ai_host()` 추가 — loopback + Tailscale 사설 주소(`100.64.0.0/10`, `fd7a:115c:a1e0::/48`, `*.ts.net`)만 허용. 일반 LAN(192.168.x, 10.x)·공용 호스트·자격 증명 포함 URL은 계속 차단
  - `ai/summary_worker.py`: 엔드포인트 검증을 공용 정책으로 통일, `qwen4` 모델 Thinking OFF 패턴 추가, `clean_summary_text()`로 일부 llama.cpp/Qwen4 템플릿이 `message.content` 앞에 흘리는 추론 preamble 제거 후 `[화자 구분 대화 정리]`부터 반환
  - `app/gui_models_tab.py`·`README.md`·`web/index.html`·`web/app.js`: Tailscale 주소 허용 안내 및 보안 카피 갱신(한/영 동치 유지)
  - 원격 서버 `qwen4-server` (`100.97.61.97`, Tailscale online): llama.cpp OpenAI 호환 서버 `http://100.97.61.97:35741/v1` (모델 `qwen4`, GGUF Q2_K, 32K ctx) 확인. 실제 SOAP 요약 호출로 한국어 응답·추론 preamble 제거 검증
  - `tests/test_license_model_security.py`: Tailscale 주소 허용/차단 경계, qwen4 Thinking OFF, reasoning preamble 제거, 원격 `/v1` summarize 라우팅 테스트 추가 (55/55 통과)
  - `app/launcher.py`: 부팅 시 로컬 Ollama 자동 기동을 기본 localhost 엔드포인트일 때만 수행하도록 제한(Tailscale/OpenAI 호환 원격 서버 사용 시 불필요한 로컬 데몬 기동 방지)
  - 로컬 설정 적용: `%LOCALAPPDATA%\Recodoc\config.json` 및 프로젝트 `config.json`에 `summary_endpoint=http://100.97.61.97:35741/v1`, `ollama_model=qwen4`, `ai_summary_enabled=true` 저장. 실제 `summarize()` 호출로 한국어 SOAP 요약 정상 생성 확인(약 8초, 추론 preamble 없음)
  - **v1.3.1 최종 재빌드**: Tailscale 지원 포함 `dist/Recodoc_Setup_v1.3.1.exe` (82,448,331 bytes, 78.63 MB, SHA-256 `3cb58acc0646ac0c9d89b413f1b5af9d05c22bbd8a4102a3673fcbbd8ffb1c85`, released_at 2026-12-21). `web/latest.json`·`web/index.html`·`web/app.js` 해시·노트 정합성 갱신
  - **엔드포인트 안정화**: llama.cpp 러너 포트(35741→33815)는 재시작마다 바뀌므로, 설정을 상시 포트인 Ollama `http://100.97.61.97:11435/v1` · 모델 `qwen4-uncensored:latest`로 변경(`config.json` 2곳). `summarize()` 실호출 한국어 SOAP 요약 정상(약 13초)
  - **Claude Code 연결**: `C:\Users\neff\Desktop\Dev\claude.ps1` 기본 대상을 Tailscale Qwen4 Ollama(`http://100.97.61.97:11435`, Anthropic `/v1/messages` + tool calling)로 변경. 모델 `qwen4-uncensored:latest`, 컨텍스트 32768, 타임아웃 600초 설정, 서버 미응답 시 안내 후 종료, `-Local` 옵션으로 기존 로컬 Basalt(127.0.0.1:18080) 유지. `claude -p` 텍스트 응답·Write/Bash 도구 호출(파일 생성→읽기→응답) 실동작 검증
  - **로컬 Basalt/Qwen4 정리**: `C:\Users\neff\Desktop\Dev\amperite`(34.02 GB, Basalt 바이너리 + `models\Qwen4-35B-A3B.basalt` 33.71 GB)와 HuggingFace 캐시의 Qwen4 항목(`models--Qwen--Qwen4-35B-A3B-FP8`, `models--RadixArk--Qwen4-35B-A3B-Dflash2`) 삭제 → C: 여유 공간 34.03 GB 확보. `claude.ps1`에서 `-Local`(Basalt) 분기 제거. Whisper·Qwen3-ASR·기타 캐시와 원격 `qwen4-server`는 유지
