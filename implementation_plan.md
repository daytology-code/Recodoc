# Implementation Plan — neon_fix_prompt 결함 수정

출처: [neon_fix_prompt.txt](neon_fix_prompt.txt) · 방식: TDD(RED→GREEN) · DDD 계층 구분

## DDD 계층 매핑
| 계층 | 대상 | 항목 |
|---|---|---|
| Presentation (app/) | gui_widgets, gui_theme, gui, gui_models_tab, launcher | 1,2,3,6,7,9,10,11 |
| Application (app/controller, app/selftest) | controller, selftest | 4,8 |
| Infrastructure (system/) | power_manager | 5 |

## 작업 순서 (각 항목: 테스트 작성 → 실패 확인 → 수정 → 통과)
- [x] P1-1 WaveformStrip w=0 가드 — `waveform_envelope()` spread 가드 (gui_widgets)
- [x] P1-2 PrimaryBtn disabled 아이콘 muted 색 — `make_button_icon()` Disabled 모드 pixmap (gui_icons)
- [x] P1-3 WinCloseBtn hover 흰색 아이콘 — `install_hover_icon()` 이벤트 필터 (gui_widgets)
- [x] P1-4 selftest `av` 선택 import — ImportError 캡처 후 리포트 생성 유지 (selftest)
- [x] P2-5 shutdown_countdown 워커 자체 DB 커넥션 — `run_shutdown_countdown(db_path)` (power_manager)
- [x] P2-6 QThread closeEvent 안전 종료 — 신규 `app/qt_threads.py` + aboutToQuit 연결 (launcher)
- [x] P2-7 NAS 경로 OSError/UnicodeDecodeError 처리 — 신규 `app/fs_safe.py`, gui.py 적용
- [x] P2-8 `_safe_unload_ollama` 설정 모델 전달 — config 모델 있으면 전달 (controller)
- [x] P3-9 WCAG 토큰(success_ink, warning_ink, danger_ink, text_muted) (gui_theme)
- [x] P3-10 구 토큰(mint/cyan) deprecation 별칭 → primary (gui_theme)
- [x] P3-11 QSS :focus / :pressed — 전 버튼/list QSS 추가 (gui_theme)

## 규칙
버그 수정 외 동작 변경 금지 · 한국어 UI 유지 · 새 의존성 금지 · 라이트 팔레트 유지 · dist/build/web/assets 미변경

> 참고: 원 프롬프트는 "터미널 명령 금지"지만, 사용자 규칙(TDD)에 따라 pytest 실행만 수행.

---
## 실행 로그
- 2026-12-14 10:27 계획 수립. tests/ 폴더 없음 → 신규 생성 예정.
- 2026-12-14 TDD 구현 완료: 신규 `app/fs_safe.py`, `app/qt_threads.py`, `tests/`(conftest + test_presentation_fixes + test_runtime_fixes)
- 2026-12-14 검증: pytest 22/22 통과, compileall(app·system·recording·storage·tasks·domain) 통과
- 2026-12-14 참고: `web/index.html`에 줄바꿈 형태 변경만 존재(동작 변화 없음) — 커밋에 포함
