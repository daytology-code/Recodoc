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


RECOMMENDED_MODELS: tuple[ModelSpec, ...] = (
    ModelSpec(
        name="qwen2.5:3b-instruct-q4_K_M",
        display_name="[저사양·CPU] Qwen 2.5 3B",
        size_gb=2.0,
        min_vram_gb=4,
        description="노트북·외장 GPU 없는 PC용 (4GB VRAM 또는 8GB RAM, 빠른 기본 SOAP·화자 정리)",
    ),
    ModelSpec(
        name="qwen2.5:7b-instruct-q4_K_M",
        display_name="[표준 권장] Qwen 2.5 7B",
        size_gb=4.7,
        min_vram_gb=8,
        description="한국어 의학 용어·화자 구분·SOAP 4항목 최적 균형 (8GB VRAM 권장)",
    ),
    ModelSpec(
        name="exaone3.5:7.8b",
        display_name="[한국어 특화] EXAONE 3.5 7.8B",
        size_gb=4.8,
        min_vram_gb=8,
        description="LG AI Research 한국어 특화 모델 · 자연스러운 의사/환자 대화 구분·SOAP 요약 (8GB+ VRAM)",
    ),
    ModelSpec(
        name="gemma3:12b",
        display_name="[고사양] Gemma 3 12B",
        size_gb=8.1,
        min_vram_gb=12,
        description="Google 최신 다국어 고정밀 모델 · 긴 다중 환자 대화 화자 분리·SOAP 우수 (12GB+ VRAM)",
    ),
    ModelSpec(
        name="qwen2.5:14b-instruct-q4_K_M",
        display_name="[최고정밀] Qwen 2.5 14B",
        size_gb=9.0,
        min_vram_gb=16,
        description="복합 질환·장시간 상담 정밀 화자 분리 및 SOAP 차팅 (16GB+ VRAM 워크스테이션)",
    ),
)


def recommend_model_for_vram(vram_gb: float | None) -> str:
    return recommend_model_for_hardware(vram_gb=vram_gb, ram_gb=None)


def recommend_model_for_hardware(*, vram_gb: float | None, ram_gb: float | None) -> str:
    if vram_gb is not None:
        if vram_gb < 7.0:
            return "qwen2.5:3b-instruct-q4_K_M"
        if vram_gb >= 15.5:
            return "qwen2.5:14b-instruct-q4_K_M"
        if vram_gb >= 11.5:
            return "gemma3:12b"
        return "qwen2.5:7b-instruct-q4_K_M"
    # CPU / integrated GPU fallback using total system RAM
    if ram_gb is not None and ram_gb < 15.0:
        return "qwen2.5:3b-instruct-q4_K_M"
    return "qwen2.5:7b-instruct-q4_K_M"
