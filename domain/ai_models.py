from __future__ import annotations

from dataclasses import dataclass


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
        display_name="Qwen 2.5 3B (경량)",
        size_gb=2.0,
        min_vram_gb=4,
        description="노트북·저사양 PC용 (빠른 속도, 4~6GB VRAM)",
    ),
    ModelSpec(
        name="qwen2.5:7b-instruct-q4_K_M",
        display_name="Qwen 2.5 7B (표준 권장)",
        size_gb=4.7,
        min_vram_gb=8,
        description="한국어 진료 요약 최적 균형 (8~12GB VRAM 권장)",
    ),
    ModelSpec(
        name="qwen2.5:14b-instruct-q4_K_M",
        display_name="Qwen 2.5 14B (고정밀)",
        size_gb=9.0,
        min_vram_gb=16,
        description="복잡한 진료 요약 고품질 (16GB+ VRAM 권장)",
    ),
    ModelSpec(
        name="gemma3:12b",
        display_name="Gemma 3 12B (최신 대안)",
        size_gb=8.1,
        min_vram_gb=12,
        description="Google 최신 다국어 요약 모델 (12~16GB VRAM)",
    ),
)


def recommend_model_for_vram(vram_gb: float | None) -> str:
    if vram_gb is None:
        return "qwen2.5:7b-instruct-q4_K_M"
    if vram_gb < 7.0:
        return "qwen2.5:3b-instruct-q4_K_M"
    if vram_gb >= 15.5:
        return "qwen2.5:14b-instruct-q4_K_M"
    return "qwen2.5:7b-instruct-q4_K_M"
