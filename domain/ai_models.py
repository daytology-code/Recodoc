from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class HardwareProfile:
    gpu_name: str
    vram_gb: float | None
    ram_gb: float | None
    cpu_cores: int


@dataclass(frozen=True)
class ModelSpec:
    name: str
    display_name: str
    size_gb: float
    min_vram_gb: int
    description: str
    license: str = "Apache-2.0"
    commercial_ok: bool = True
    min_ram_gb: int = 8
    tier: str = "표준"


# Recommended catalog is limited to licenses that allow commercial use.
# EXAONE 3.5/4.x is intentionally excluded: its model license is research /
# non-commercial oriented or requires a separate commercial agreement.
EXCLUDED_NON_COMMERCIAL_FAMILIES: tuple[str, ...] = ("exaone",)

LICENSE_SAFE_NOTE = (
    "추천 모델은 상업적 사용이 허용된 라이선스(Apache-2.0 · Gemma Terms of Use)만 포함합니다. "
    "EXAONE 계열은 비상업·별도 계약 조건 때문에 추천 목록에서 제외했습니다."
)

RECOMMENDED_MODELS: tuple[ModelSpec, ...] = (
    ModelSpec(
        name="qwen3.5:2b",
        display_name="[저사양·8GB RAM] Qwen 3.5 2B",
        size_gb=1.6,
        min_vram_gb=4,
        min_ram_gb=8,
        tier="저사양",
        license="Apache-2.0",
        description="외장 GPU 없는 진료실 PC용 · Q4_K_M · 빠른 SOAP 틀 정리 (Thinking OFF)",
    ),
    ModelSpec(
        name="qwen3.5:4b",
        display_name="[표준 권장·16GB RAM] Qwen 3.5 4B",
        size_gb=2.8,
        min_vram_gb=6,
        min_ram_gb=16,
        tier="표준",
        license="Apache-2.0",
        description="한국어 지시 이행·구조화 SOAP 안정적 · 상업 배포 안전 (Thinking OFF 고정)",
    ),
    ModelSpec(
        name="gemma4:e4b",
        display_name="[대안·16GB RAM] Gemma 4 E4B",
        size_gb=4.8,
        min_vram_gb=8,
        min_ram_gb=16,
        tier="표준",
        license="Gemma Terms of Use",
        description="에지 기기 최적화 · 한국어 및 긴 문맥 처리 우수 · 상업적 사용 허용(정책 준수)",
    ),
    ModelSpec(
        name="qwen3.5:9b",
        display_name="[고급·외장 GPU] Qwen 3.5 9B",
        size_gb=5.8,
        min_vram_gb=12,
        min_ram_gb=16,
        tier="고급",
        license="Apache-2.0",
        description="고사양 진료실용 · 복합 질환·장시간 상담 정밀 화자 분리 및 SOAP (Thinking OFF)",
    ),
)

# Older catalog entries remain selectable for existing installs (all license-safe).
LEGACY_MODELS: tuple[ModelSpec, ...] = (
    ModelSpec(
        name="qwen2.5:3b-instruct-q4_K_M",
        display_name="[구형·저사양] Qwen 2.5 3B",
        size_gb=2.0,
        min_vram_gb=4,
        min_ram_gb=8,
        tier="구형",
        license="Apache-2.0",
        description="이전 버전 기본 모델 · 기존 설치 호환용",
    ),
    ModelSpec(
        name="qwen2.5:7b-instruct-q4_K_M",
        display_name="[구형·표준] Qwen 2.5 7B",
        size_gb=4.7,
        min_vram_gb=8,
        min_ram_gb=16,
        tier="구형",
        license="Apache-2.0",
        description="이전 버전 기본 모델 · 기존 설치 호환용",
    ),
    ModelSpec(
        name="gemma3:12b",
        display_name="[구형·고사양] Gemma 3 12B",
        size_gb=8.1,
        min_vram_gb=12,
        min_ram_gb=16,
        tier="구형",
        license="Gemma Terms of Use",
        description="이전 버전 고사양 모델 · 기존 설치 호환용",
    ),
    ModelSpec(
        name="qwen2.5:14b-instruct-q4_K_M",
        display_name="[구형·최고정밀] Qwen 2.5 14B",
        size_gb=9.0,
        min_vram_gb=16,
        min_ram_gb=16,
        tier="구형",
        license="Apache-2.0",
        description="이전 버전 워크스테이션 모델 · 기존 설치 호환용",
    ),
)


def all_catalog_models() -> tuple[ModelSpec, ...]:
    return RECOMMENDED_MODELS + LEGACY_MODELS


def spec_for_model(name: str) -> ModelSpec | None:
    target = (name or "").strip().lower()
    for spec in all_catalog_models():
        if spec.name.lower() == target:
            return spec
    return None


def is_non_commercial_model(name: str) -> bool:
    cleaned = (name or "").strip().lower()
    return any(cleaned.startswith(prefix) or f"/{prefix}" in cleaned or f":{prefix}" in cleaned
               for prefix in EXCLUDED_NON_COMMERCIAL_FAMILIES)


def recommend_model_for_vram(vram_gb: float | None) -> str:
    return recommend_model_for_hardware(vram_gb=vram_gb, ram_gb=None)


def recommend_model_for_hardware(*, vram_gb: float | None, ram_gb: float | None) -> str:
    """Pick the license-safe local LLM tier that fits the clinic PC."""
    if vram_gb is not None:
        if vram_gb >= 11.5:
            return "qwen3.5:9b"
        if vram_gb >= 6.5:
            return "qwen3.5:4b"
        # Small / integrated GPU: system RAM decides between 2B and 4B.
        if ram_gb is not None and ram_gb < 15.0:
            return "qwen3.5:2b"
        return "qwen3.5:4b"
    # CPU-only fallback using total system RAM.
    if ram_gb is not None and ram_gb < 15.0:
        return "qwen3.5:2b"
    return "qwen3.5:4b"
