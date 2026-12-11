(() => {
  const FALLBACK_MANIFEST = {
    version: "1.2.6",
    released_at: "2026-12-11",
    size_mb: 78.62,
    download_url: "https://github.com/daytology-code/Recodoc/releases/download/v1.2.6/Recodoc_Setup_v1.2.6.exe",
    sha256: "96e729a736c0d9e4bce10024c988589361d13fd09f89480d3a5bfe100abf2aed",
    notes: "전사 전용 기본 모드(무설치 즉시 실행), 15초 공백 문단 타임스탬프, AI 요약 Pro 유료 기능 잠금",
  };

  const I18N = {
    ko: {
      nav_features: "핵심 기능",
      nav_workflow: "워크플로우",
      nav_showcase: "화면 미리보기",
      nav_security: "보안·프라이버시",
      nav_download: "무료 다운로드",
      hero_title: "모든 진료 대화, 빠짐없는 기록.",
      hero_kr: "녹음부터 기록까지, 더 간결하게.",
      hero_sub: "진료실 대화를 외부 서버 전송 없이 내 PC에서 자동 녹음·고속 전사하고, 공백 시점 타임스탬프로 정리하는 의료진 전용 로컬 기록 플랫폼입니다.",
      cta_primary: "무료로 시작하기",
      cta_secondary: "기능 살펴보기",
      val_heading: "기록에 쓰는 시간은 줄이고, 환자에게 더 집중하세요.",
      val_sub: "진료 중에는 조용히 녹음하고, 진료가 끝나면 전사·타임스탬프 정리·검증까지 자동으로 완료합니다.",
      wf_heading: "녹음에서 정리된 진료 기록까지.",
      wf_sub: "모든 처리가 외부 클라우드 업로드 없이 진료실 PC 내부에서 4단계로 자동 실행됩니다.",
      sc_heading: "실제 진료 환경에 맞춘 인터페이스.",
      sc_sub: "실시간 녹음 대시보드, 공백 타임스탬프 전사, Pro 요약 미리보기, 검증된 기록 이력까지 한눈에 확인하세요.",
      sec_heading: "환자와의 대화는 가장 높은 수준의 보호가 필요합니다.",
      sec_sub: "외부 전송 없는 로컬 우선 아키텍처, SHA-256 무결성 검증, 개인정보 마스킹 로그를 기본으로 설계했습니다.",
      final_heading: "모든 진료 기록을 가치 있게.",
      final_sub: "Windows 10/11용 Recodoc 경량 설치 파일. Opus 인코더 내장, 중복 실행 방지 및 자동 업데이트를 지원합니다.",
      final_cta: "지금 무료로 시작하기",
    },
    en: {
      nav_features: "Features",
      nav_workflow: "Workflow",
      nav_showcase: "Product",
      nav_security: "Security",
      nav_download: "Download",
      hero_title: "Every conversation. Every detail.",
      hero_kr: "녹음부터 기록까지, 더 간결하게.",
      hero_sub: "Local-first clinical recording and fast speech-to-text platform with pause-aware timestamps—built for doctors and clinics.",
      cta_primary: "Get Started Free",
      cta_secondary: "Explore Features",
      val_heading: "Spend less time documenting. More time focusing.",
      val_sub: "Stay quiet during consultation and finish transcription, timestamping, and verification automatically.",
      wf_heading: "From consultation to organized record.",
      wf_sub: "Four deterministic stages run locally on your clinic workstation without cloud audio upload.",
      sc_heading: "Built for real clinical sessions.",
      sc_sub: "Inspect every stage of the desktop interface—from live 30-minute segmented recording to timestamped transcripts.",
      sec_heading: "Your conversations deserve the highest level of care.",
      sec_sub: "Designed around local-first processing, SHA-256 integrity checks, and privacy-filtered logs.",
      final_heading: "Make every recording count.",
      final_sub: "Lightweight Windows 10/11 installer with built-in Opus encoding, single-instance guard, and automatic updates.",
      final_cta: "Download for Windows",
    },
  };

  let currentLang = "ko";

  function applyLang(lang) {
    currentLang = lang;
    const dict = I18N[lang];
    document.documentElement.lang = lang;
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
