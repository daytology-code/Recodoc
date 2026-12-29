(() => {
  const FALLBACK_MANIFEST = {
    version: "1.3.1",
    released_at: "2026-12-21",
    size_mb: 78.63,
    download_url: "https://github.com/daytology-code/Recodoc/releases/download/v1.3.1/Recodoc_Setup_v1.3.1.exe",
    sha256: "3cb58acc0646ac0c9d89b413f1b5af9d05c22bbd8a4102a3673fcbbd8ffb1c85",
    notes:
      "보안·모델·디자인 릴리스: 비상업 모델(EXAONE) 추천 목록 제외 및 Apache-2.0 중심 상업 안전 카탈로그(Qwen 3.5 2B/4B/9B · Gemma 4 E4B), Whisper large-v3-turbo 전사, 로컬 OpenAI 호환 서버 및 Tailscale 원격 Qwen4 서버 지원, 업데이트·자격증명·엔드포인트 검증 강화, 라이트 테마 UI 정리",
  };

  const I18N = {
    ko: {
      page_title: "RECODOC. — 녹음부터 기록까지, 더 간결하게.",
      nav_features: "핵심 기능",
      nav_workflow: "워크플로우",
      nav_showcase: "화면 미리보기",
      nav_security: "보안·프라이버시",
      nav_download: "무료 다운로드",
      hero_title: "모든 진료 대화, 빠짐없는 기록.",
      hero_kr: "녹음부터 기록까지, 더 간결하게.",
      hero_sub:
        "구독료 0원, 100% 완전 무료. 진료실 대화를 외부 서버 전송 없이 내 PC에서 자동 녹음·전사하고, PC 사양을 자동 감지해 상업 안전 로컬 AI 요약 모델까지 추천하는 의료진 전용 플랫폼입니다.",
      cta_primary: "무료로 시작하기",
      cta_secondary: "기능 살펴보기",
      meta_os: "Windows 10 / 11 (64비트)",
      meta_stack: "100% 무료 · PC 사양 자동 감지 · 상업 안전 모델 · 외부 전송 0%",
      frame_title: "RECODOC. — 진료실 워크스페이스",
      frame_sched: "오전 진료 · 09:00 – 13:10 (KST) · 30분 자동 분할",
      dash_nav_rec: "진료 녹음",
      dash_nav_live: "진행 중",
      dash_nav_hist: "저장된 기록",
      dash_nav_cnt: "12건",
      dash_nav_ai: "AI 요약 · 모델",
      dash_nav_ai_tag: "로컬",
      dash_nav_log: "시스템 로그",
      dash_nav_err: "오류 0",
      dash_storage_title: "로컬 저장소",
      dash_storage_path: "\\\\원내-NAS\\진료기록",
      dash_storage_ver: "SHA-256 무결성 검증",
      dash_elapsed_meta: "녹음 경과 · 24.6 MB · 30분 단위 저장",
      dash_rec_badge: "녹음 중",
      hero_tr_1: '"어제 저녁부터 목이 따갑고 마른 기침이 이어집니다. 미열이 37.2도 정도 있었습니다."',
      hero_tr_2: '"편도 부종이 경미하게 확인됩니다. 급성 인후염 소견으로 3일분 처방해 드리겠습니다."',
      hero_tr_3: '(공백 4분 41초 후 대화 시작) "안녕하세요, 지난번 혈압약 처방받으러 왔습니다."',
      hero_sum_title: "로컬 AI 화자 구분 · SOAP 요약",
      hero_sum_preview: "100% 로컬",
      hero_soap_s_lbl: "S · 주요 호소",
      hero_soap_s_txt: "어제 저녁부터 발생한 인후통, 마른 기침 및 37.2°C 미열 호소.",
      hero_soap_o_lbl: "O · 진찰 및 평가",
      hero_soap_o_txt: "편도 경미한 부종 확인. 급성 인후염 소견.",
      hero_soap_p_lbl: "P · 처치 및 계획",
      hero_soap_p_txt: "소염진통제 3일분 처방, 수분 섭취 안내. 3일 후 증상 지속 시 재내원.",
      val_heading: "기록에 쓰는 시간은 줄이고, 환자에게 더 집중하세요.",
      val_sub: "진료 중에는 조용히 녹음하고, 진료가 끝나면 전사·타임스탬프 정리·검증까지 자동으로 완료합니다.",
      v1_title: "1. 자동 진료 녹음",
      v1_desc:
        "평일 오전·오후 및 토요일 진료 스케줄에 맞춰 자동으로 녹음합니다. 30분 단위 분할 저장과 5초 주기 디스크 동기화로 정전 시에도 녹음을 안전하게 보호합니다.",
      v1_r1_k: "평일 오전",
      v1_r1_v: "09:00 – 13:10 · 자동 녹음",
      v1_r2_k: "평일 오후",
      v1_r2_v: "14:00 – 18:10 · 완료 후 종료",
      v1_r3_k: "토요일 오전",
      v1_r3_v: "09:00 – 13:10 · 완료 후 종료",
      v2_title: "2. 로컬 고속 전사 · 공백 타임스탬프",
      v2_desc:
        "faster-whisper large-v3-turbo 로컬 음성인식에 Silero VAD 필터와 진료과 의학 용어 initial prompt를 적용해 정확하게 전사합니다. 15초 이상 공백 뒤 대화가 재개되면 문단을 나누고 실제 시각 타임스탬프를 자동 삽입합니다.",
      v2_r1_v: "공백 감지 문단 분리",
      v2_r2_k: "중단 복구",
      v2_r2_v: "문장 단위 SQLite WAL 체크포인트",
      v2_r3_k: "가속 엔진",
      v2_r3_v: "GPU(CUDA) float16 · CPU int8 폴백",
      v3_title: "3. 상업 안전 로컬 AI · 화자 분리 & SOAP",
      v3_badge: "(100% 무료 · 로컬)",
      v3_desc:
        "앱이 내 PC의 GPU·VRAM·RAM 사양을 자동 감지해 최적의 로컬 LLM(Qwen 3.5 2B·4B·9B, Gemma 4 E4B)을 추천합니다. 상업적 사용이 허용된 라이선스만 엄선하고 Thinking OFF로 고정해 외부 전송 없이 화자 구분과 SOAP 요약을 100% 무료로 제공합니다.",
      v3_r1_k: "저사양 · 8GB RAM",
      v3_r1_v: "Qwen 3.5 2B (1.6 GB · 4GB VRAM)",
      v3_r2_k: "표준 권장 · 16GB RAM",
      v3_r2_v: "Qwen 3.5 4B (Apache-2.0 · Thinking OFF)",
      v3_r3_k: "고사양 · 외장 GPU",
      v3_r3_v: "Qwen 3.5 9B / Gemma 4 E4B",
      v4_title: "4. 안전한 기록 보관 · 관리",
      v4_desc:
        "날짜별 세션 이력 조회, 내장 Opus 32kbps 경량 압축, 원내 NAS/공유폴더 원클릭 열기, 그리고 SHA-256 해시 검증 후 임시 파일 자동 정리를 지원합니다.",
      v4_r1_v: "검증 완료 (.verified)",
      v4_r2_k: "보관 형식",
      v4_r2_v: "Opus 32kbps + transcript.txt",
      v4_r3_k: "자동 정리",
      v4_r3_v: "해시 검증 통과 후 임시 WAV 삭제",
      wf_heading: "녹음에서 정리된 진료 기록까지.",
      wf_sub: "모든 처리가 외부 클라우드 업로드 없이 진료실 PC 내부에서 4단계로 자동 실행됩니다.",
      wf1_title: "녹음 · RECORD",
      wf1_desc: "WASAPI 기반 무중단 녹음. 30분 단위 분할과 5초 주기 디스크 동기화로 안전하게 기록합니다.",
      wf2_title: "전사 · TRANSCRIBE",
      wf2_desc:
        "Whisper large-v3-turbo 로컬 음성인식으로 전체 타임라인을 전사하고, 15초 이상 공백마다 문단과 시각을 표시합니다.",
      wf3_title: "요약 · SUMMARIZE",
      wf3_desc:
        "선택한 로컬 LLM(Ollama 또는 OpenAI 호환 로컬 서버)으로 의사/환자 화자 구분과 SOAP 4항목 요약을 외부 전송 없이 생성합니다.",
      wf4_title: "보관 · DOCUMENT",
      wf4_desc: "지정 폴더 또는 원내 NAS로 원자적 복사 후 SHA-256 무결성 검증을 거쳐 안전하게 보관합니다.",
      sc_heading: "실제 진료 환경에 맞춘 인터페이스.",
      sc_sub: "실시간 녹음 대시보드, 공백 타임스탬프 전사, 로컬 화자·SOAP 요약, 검증된 기록 이력까지 한눈에 확인하세요.",
      sc_tab_dash: "녹음 대시보드",
      sc_tab_tr: "타임스탬프 전사",
      sc_tab_soap: "로컬 화자·SOAP 요약",
      sc_tab_hist: "저장된 기록",
      sc_dash_c1_title: "세션 제어 및 상태",
      sc_dash_r1_k: "진행 세션",
      sc_dash_r2_k: "분할 저장",
      sc_dash_r2_v: "30분 단위 (5초 디스크 동기화)",
      sc_dash_r3_k: "환자 구분",
      sc_dash_r3_v: "F9 단축키 · 2분 무음 자동 감지",
      sc_dash_r4_k: "후처리 엔진",
      sc_dash_r4_v: "7단계 내구성 파이프라인",
      sc_dash_c2_title: "자동 진료 스케줄 (한국시간)",
      sc_sched_r1_k: "평일 오전",
      sc_sched_r1_v: "09:00 – 13:10 (13:50 후처리 중단)",
      sc_sched_r2_k: "평일 오후",
      sc_sched_r2_v: "14:00 – 18:10 (완료 후 PC 자동 종료)",
      sc_sched_r3_k: "토요일 오전",
      sc_sched_r3_v: "09:00 – 13:10 (완료 후 PC 자동 종료)",
      sc_sched_r4_k: "일요일",
      sc_sched_r4_v: "휴진 (꺼짐)",
      sc_tr_title: "공백 타임스탬프 전사 결과 (transcript.txt · 예시)",
      sc_tr_1: "안녕하세요, 어디가 불편해서 오셨나요?",
      sc_tr_2: "혈압약은 매일 아침 빠짐없이 드시고 계신가요? 어지러움은 없으셨고요?",
      sc_tr_3: "(공백 5분 20초 후 대화 시작) 다음 환자분 들어오세요. 목 감기 증상이 있으시다고요?",
      sc_soap_1_k: "1. 주요 호소 (Subjective)",
      sc_soap_1_v: "정기 고혈압 약물 처방 및 경과 확인을 위해 내원. 두통·어지러움 없음.",
      sc_soap_2_k: "2. 문진 내용 (History)",
      sc_soap_2_v: "기존 혈압약 매일 아침 규칙적 복용 중. 특이 부작용 호소 없음.",
      sc_soap_3_k: "3. 진찰 및 평가 (Assessment)",
      sc_soap_3_v: "금일 혈압 126/78 mmHg로 조절 양호.",
      sc_soap_4_k: "4. 처치 및 계획 (Plan)",
      sc_soap_4_v: "기존 혈압약 동일 용량 30일분 유지 처방. 한 달 후 재내원 안내.",
      sc_hist_title: "무결성 검증 보관함 (예시)",
      sc_hist_v: "Opus 8개 · transcript.txt · 검증 완료",
      sec_heading: "환자와의 대화는 가장 높은 수준의 보호가 필요합니다.",
      sec_sub:
        "외부 전송 없는 로컬 우선 아키텍처, 상업 안전 라이선스, SHA-256 무결성 검증, 개인정보 마스킹 로그를 기본으로 설계했습니다.",
      sec1_title: "100% 로컬 우선 처리",
      sec1_desc:
        "음성 녹음, Opus 압축, Whisper large-v3-turbo 전사, 로컬 LLM 요약이 모두 원내 PC 내부에서만 실행됩니다. 요약 서버 주소도 로컬호스트 또는 Tailscale 사설망(100.64.0.0/10, *.ts.net)만 허용해 외부 유출을 원천 차단합니다.",
      sec2_title: "개인정보 자동 마스킹 로그",
      sec2_desc:
        "시스템 진단 로그에 환자 성명, 전화번호, 주민등록번호 등 민감 식별자가 남지 않도록 기록 전 자동 마스킹 처리합니다.",
      sec3_title: "SHA-256 무결성 검증 후 정리",
      sec3_desc:
        "최종 저장 경로(로컬·NAS)의 파일 크기와 SHA-256 해시 검증을 통과한 경우에만 임시 WAV 파일을 안전하게 삭제합니다.",
      sec4_title: "접근 제어 · 업데이트 검증",
      sec4_desc:
        "자동 업데이트는 HTTPS와 SHA-256을 검증하고, Ollama 설치 파일은 Authenticode 서명을 확인한 뒤 실행합니다. Windows 자격 증명 관리자를 사용하며 제거 시 「프로그램만 제거」 또는 「사용자 데이터까지 완전 삭제」를 선택할 수 있습니다.",
      sec5_title: "상업 배포 안전 모델",
      sec5_desc:
        "Apache-2.0·Gemma 이용약관 등 상업적 사용이 허용된 모델만 추천하며, 비상업·별도 계약 모델(EXAONE 등)은 카탈로그에서 제외했습니다. Thinking OFF 고정으로 소형 PC에서도 빠르게 동작합니다.",
      final_heading: "모든 진료 기록을 가치 있게.",
      final_sub:
        "구독료 없이 100% 완전 무료. Windows 10/11용 경량 설치 파일로 PC 사양 자동 맞춤 상업 안전 AI 모델 추천과 자동 업데이트를 지원합니다.",
      final_cta: "지금 무료로 시작하기",
      ft_product: "제품 소개",
      ft_features: "핵심 기능",
      ft_workflow: "워크플로우",
      ft_showcase: "화면 미리보기",
      ft_security: "보안·프라이버시",
    },
    en: {
      page_title: "RECODOC. — Every conversation. Every detail.",
      nav_features: "Features",
      nav_workflow: "Workflow",
      nav_showcase: "Product",
      nav_security: "Security",
      nav_download: "Free Download",
      hero_title: "Every conversation. Every detail.",
      hero_kr: "From recording to documentation, simplified.",
      hero_sub:
        "100% free forever with zero subscription fees. Record and transcribe locally on your PC, with automatic hardware detection recommending a commercial-safe local AI summary model for your machine.",
      cta_primary: "Get Started Free",
      cta_secondary: "Explore Features",
      meta_os: "Windows 10 / 11 (64-bit)",
      meta_stack: "100% Free · Auto PC Spec Match · Commercial-Safe Models · Zero Upload",
      frame_title: "RECODOC. — Clinical Workspace",
      frame_sched: "AM Clinic · 09:00 – 13:10 · 30m Auto Segments",
      dash_nav_rec: "Recording",
      dash_nav_live: "Live",
      dash_nav_hist: "Saved History",
      dash_nav_cnt: "12",
      dash_nav_ai: "AI Models",
      dash_nav_ai_tag: "Local",
      dash_nav_log: "System Logs",
      dash_nav_err: "0 err",
      dash_storage_title: "Local Storage",
      dash_storage_path: "\\\\Clinic-NAS\\Records",
      dash_storage_ver: "SHA-256 Verified",
      dash_elapsed_meta: "ELAPSED · 24.6 MB · 30m SEGMENTS",
      dash_rec_badge: "REC ACTIVE",
      hero_tr_1: '"I\'ve had a sore throat and dry cough since last night, with a mild fever around 37.2°C."',
      hero_tr_2: '"Mild tonsillar swelling noted. Looks like acute pharyngitis—I\'ll prescribe a 3-day course."',
      hero_tr_3: '(Resumed after 4m 41s silence) "Hello, I\'m here for my regular blood pressure refill."',
      hero_sum_title: "Local AI Speaker & SOAP",
      hero_sum_preview: "100% Local",
      hero_soap_s_lbl: "S · Chief Complaint",
      hero_soap_s_txt: "Sore throat, dry cough, and 37.2°C low-grade fever since last evening.",
      hero_soap_o_lbl: "O · Assessment",
      hero_soap_o_txt: "Mild tonsillar swelling observed. Acute pharyngitis.",
      hero_soap_p_lbl: "P · Plan",
      hero_soap_p_txt: "3-day anti-inflammatory prescription, hydration advised. Follow up if symptoms persist.",
      val_heading: "Spend less time documenting. More time focusing.",
      val_sub:
        "Stay quiet during consultation and finish transcription, timestamping, and verification automatically.",
      v1_title: "1. Automatic Clinical Recording",
      v1_desc:
        "Schedule-driven capture for weekday AM/PM and Saturday clinics. 30-minute segmentation and 5-second disk fsync protect audio even during power loss.",
      v1_r1_k: "Weekday AM",
      v1_r1_v: "09:00 – 13:10 · Auto Record",
      v1_r2_k: "Weekday PM",
      v1_r2_v: "14:00 – 18:10 · Auto Shutdown",
      v1_r3_k: "Saturday AM",
      v1_r3_v: "09:00 – 13:10 · Auto Shutdown",
      v2_title: "2. Local STT & Pause Timestamps",
      v2_desc:
        "Accurate local transcription via faster-whisper large-v3-turbo with Silero VAD filtering and a clinical-terminology initial prompt. After 15+ seconds of silence, a new paragraph and wall-clock timestamp are inserted automatically.",
      v2_r1_v: "Silence-Aware Paragraphs",
      v2_r2_k: "Crash Recovery",
      v2_r2_v: "Sentence-level SQLite WAL Checkpoints",
      v2_r3_k: "Acceleration",
      v2_r3_v: "CUDA GPU float16 · CPU int8 Fallback",
      v3_title: "3. Commercial-Safe Local AI · Speaker & SOAP",
      v3_badge: "(100% Free · Local)",
      v3_desc:
        "Automatically detects your PC's GPU, VRAM, and RAM to recommend the ideal local LLM (Qwen 3.5 2B/4B/9B, Gemma 4 E4B). Only commercially usable licenses are included, with Thinking pinned OFF for free, fully local speaker separation and SOAP notes—zero cloud upload.",
      v3_r1_k: "Entry · 8GB RAM",
      v3_r1_v: "Qwen 3.5 2B (1.6 GB · 4GB VRAM)",
      v3_r2_k: "Standard · 16GB RAM",
      v3_r2_v: "Qwen 3.5 4B (Apache-2.0 · Thinking OFF)",
      v3_r3_k: "High-End / GPU",
      v3_r3_v: "Qwen 3.5 9B / Gemma 4 E4B",
      v4_title: "4. Verified Archiving & Management",
      v4_desc:
        "Browse sessions by date, compress audio with built-in 32kbps Opus, open local/NAS folders in one click, and auto-clean temporary WAVs after SHA-256 verification.",
      v4_r1_v: "Verified (.verified)",
      v4_r2_k: "Archive Format",
      v4_r2_v: "Opus 32kbps + transcript.txt",
      v4_r3_k: "Safe Cleanup",
      v4_r3_v: "Temp WAVs Purged Only After Hash Match",
      wf_heading: "From consultation to organized record.",
      wf_sub: "Four deterministic stages run locally on your clinic workstation without cloud audio upload.",
      wf1_title: "RECORD",
      wf1_desc: "Uninterrupted WASAPI capture split into 30-minute segments with 5-second disk sync.",
      wf2_title: "TRANSCRIBE",
      wf2_desc:
        "Full-timeline local speech-to-text with Whisper large-v3-turbo, inserting paragraph breaks and timestamps after every 15s+ pause.",
      wf3_title: "SUMMARIZE",
      wf3_desc:
        "Generates Doctor/Patient speaker separation and 4-part SOAP notes locally via Ollama or any OpenAI-compatible local server.",
      wf4_title: "DOCUMENT",
      wf4_desc: "Atomic transfer to local or NAS storage with SHA-256 integrity verification and safe cleanup.",
      sc_heading: "Built for real clinical sessions.",
      sc_sub:
        "Inspect the live recording dashboard, pause-aware transcripts, local speaker/SOAP summaries, and verified archives at a glance.",
      sc_tab_dash: "Recording Dashboard",
      sc_tab_tr: "Timestamped Transcript",
      sc_tab_soap: "Local Speaker & SOAP",
      sc_tab_hist: "Saved History",
      sc_dash_c1_title: "Session Control & Telemetry",
      sc_dash_r1_k: "Active Session",
      sc_dash_r2_k: "Segment Interval",
      sc_dash_r2_v: "30 minutes (5s disk fsync)",
      sc_dash_r3_k: "Patient Splitting",
      sc_dash_r3_v: "F9 Hotkey · 120s Silence Fallback",
      sc_dash_r4_k: "Post-Processing",
      sc_dash_r4_v: "7-Stage Durable Pipeline",
      sc_dash_c2_title: "Automated Clinic Schedule",
      sc_sched_r1_k: "Weekday AM",
      sc_sched_r1_v: "09:00 – 13:10 (Pause at 13:50)",
      sc_sched_r2_k: "Weekday PM",
      sc_sched_r2_v: "14:00 – 18:10 (Auto PC Shutdown)",
      sc_sched_r3_k: "Saturday AM",
      sc_sched_r3_v: "09:00 – 13:10 (Auto PC Shutdown)",
      sc_sched_r4_k: "Sunday",
      sc_sched_r4_v: "Off",
      sc_tr_title: "Pause-Aware Transcript Preview (transcript.txt · Sample)",
      sc_tr_1: "Hello, what brings you in today?",
      sc_tr_2: "Have you been taking your blood pressure medication every morning without dizziness?",
      sc_tr_3: "(Resumed after 5m 20s silence) Next patient, please come in. You've had throat symptoms?",
      sc_soap_1_k: "1. Chief Complaint (Subjective)",
      sc_soap_1_v: "Routine hypertension refill and checkup. Denies headache or dizziness.",
      sc_soap_2_k: "2. History",
      sc_soap_2_v: "Compliant with daily morning antihypertensive regimen. No adverse effects reported.",
      sc_soap_3_k: "3. Assessment",
      sc_soap_3_v: "Blood pressure well controlled at 126/78 mmHg today.",
      sc_soap_4_k: "4. Plan",
      sc_soap_4_v: "Continue current dosage for 30 days. Follow up in one month.",
      sc_hist_title: "Verified Output Archive (Sample)",
      sc_hist_v: "8 Opus · transcript.txt · Verified",
      sec_heading: "Your conversations deserve the highest level of care.",
      sec_sub:
        "Designed around local-first processing, commercial-safe licenses, SHA-256 integrity checks, and privacy-filtered logs.",
      sec1_title: "100% Local-First Processing",
      sec1_desc:
        "Audio capture, Opus compression, Whisper large-v3-turbo STT, and local LLM summaries run entirely on your workstation. Summary endpoints are restricted to localhost or Tailscale private addresses (100.64.0.0/10, *.ts.net) to block any external egress.",
      sec2_title: "Privacy-Filtered Logs",
      sec2_desc:
        "Sensitive identifiers such as patient names, phone numbers, and ID numbers are automatically masked before writing to logs.",
      sec3_title: "SHA-256 Verified Cleanup",
      sec3_desc:
        "Temporary WAV artifacts are purged only after destination files pass full size and SHA-256 hash verification.",
      sec4_title: "Controlled Access & Verified Updates",
      sec4_desc:
        "Auto-updates require HTTPS and SHA-256 verification, and the Ollama installer is checked for a valid Authenticode signature before running. Uses Windows Credential Manager and supports selective uninstall (program-only or complete local data wipe).",
      sec5_title: "Commercial-Safe by Design",
      sec5_desc:
        "Only models licensed for commercial use (Apache-2.0, Gemma Terms of Use) are recommended; non-commercial or separately contracted models such as EXAONE are excluded. Thinking is forced off so even small clinic PCs stay responsive.",
      final_heading: "Make every recording count.",
      final_sub:
        "100% free forever with no subscriptions. Lightweight Windows 10/11 installer with automatic hardware-matched commercial-safe AI model recommendations and updates.",
      final_cta: "Download for Windows",
      ft_product: "Product",
      ft_features: "Features",
      ft_workflow: "Workflow",
      ft_showcase: "Showcase",
      ft_security: "Security & Privacy",
    },
  };

  let currentLang = "ko";

  function applyLang(lang) {
    currentLang = lang;
    const dict = I18N[lang];
    document.documentElement.lang = lang;
    if (dict.page_title) document.title = dict.page_title;
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      const key = el.getAttribute("data-i18n");
      if (dict[key]) el.textContent = dict[key];
    });
    const toggle = document.getElementById("lang-toggle");
    if (toggle) toggle.textContent = lang === "ko" ? "EN" : "한국어";
    const copyBtn = document.getElementById("copy-sha256");
    if (copyBtn) copyBtn.textContent = lang === "ko" ? "해시 복사" : "Copy SHA-256";
  }

  function applyManifest(data) {
    const version = data.version || FALLBACK_MANIFEST.version;
    const sizeMb = data.size_mb ?? FALLBACK_MANIFEST.size_mb;
    const downloadUrl = data.download_url || FALLBACK_MANIFEST.download_url;
    const sha256 = data.sha256 || FALLBACK_MANIFEST.sha256;

    document.querySelectorAll("[data-version]").forEach((el) => {
      el.textContent = `v${version}`;
    });
    document.querySelectorAll("[data-size]").forEach((el) => {
      el.textContent = `${sizeMb} MB`;
    });
    document.querySelectorAll("[data-sha256]").forEach((el) => {
      el.textContent = sha256;
    });
    document.querySelectorAll("[data-download-link]").forEach((el) => {
      el.setAttribute("href", downloadUrl);
    });
  }

  async function loadLatest() {
    applyManifest(FALLBACK_MANIFEST);
    try {
      const resp = await fetch("./latest.json", { cache: "no-store" });
      if (resp.ok) applyManifest(await resp.json());
    } catch (_err) {
      // Offline / file:// fallback
    }
  }

  // Interactive Product Showcase Tabs
  document.querySelectorAll(".showcase-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-target");
      document.querySelectorAll(".showcase-tab").forEach((b) => {
        b.classList.toggle("active", b === btn);
        b.setAttribute("aria-selected", b === btn ? "true" : "false");
      });
      document.querySelectorAll(".showcase-panel").forEach((panel) => {
        panel.classList.toggle("active", panel.id === targetId);
      });
    });
  });

  // Language Toggle
  const langBtn = document.getElementById("lang-toggle");
  if (langBtn) {
    langBtn.addEventListener("click", () => {
      applyLang(currentLang === "ko" ? "en" : "ko");
    });
  }

  // SHA-256 Copy
  const copyBtn = document.getElementById("copy-sha256");
  if (copyBtn) {
    copyBtn.addEventListener("click", async () => {
      const el = document.querySelector("[data-sha256]");
      if (!el) return;
      try {
        await navigator.clipboard.writeText(el.textContent.trim());
        copyBtn.textContent = currentLang === "ko" ? "복사됨" : "Copied";
        setTimeout(() => {
          copyBtn.textContent = currentLang === "ko" ? "해시 복사" : "Copy SHA-256";
        }, 1800);
      } catch (_err) {
        // Ignore clipboard denial
      }
    });
  }

  applyLang("ko");
  loadLatest();
})();
