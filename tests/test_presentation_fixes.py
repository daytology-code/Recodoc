"""Presentation 계층: 위젯·아이콘·테마 결함 회귀 테스트 (neon_fix P1-1~3, P3-9~11)."""
from __future__ import annotations

import math

import pytest


# ---------- P1-1 WaveformStrip w=0 ----------
def test_waveform_envelope_zero_width_is_safe():
    from app.gui_widgets import waveform_envelope

    value = waveform_envelope(0.0, 0.0, 0)
    assert math.isfinite(value)


def test_waveform_paint_zero_width_does_not_raise(qapp):
    from app.gui_widgets import WaveformStrip

    w = WaveformStrip()
    w.set_active(True)
    w.resize(0, 46)
    w.grab()  # 0폭 렌더 경로에서 예외가 없어야 함


# ---------- P1-2 / P1-3 아이콘 상태 ----------
def _has_color(icon, mode, hex_color, size=32, tol=24):
    from PySide6.QtCore import QSize
    from PySide6.QtGui import QColor

    target = QColor(hex_color)
    img = icon.pixmap(QSize(size, size), mode).toImage()
    for y in range(img.height()):
        for x in range(img.width()):
            c = img.pixelColor(x, y)
            if c.alpha() >= 128 and all(
                abs(a - b) <= tol for a, b in zip((c.red(), c.green(), c.blue()), (target.red(), target.green(), target.blue()))
            ):
                return True
    return False


def test_primary_icon_disabled_mode_uses_muted_color(qapp):
    from PySide6.QtGui import QIcon
    from app.gui_icons import make_button_icon
    from app.gui_theme import TOKENS

    icon = make_button_icon("mic", color="#FFFFFF", disabled_color=TOKENS["text_secondary"], size=16)
    assert _has_color(icon, QIcon.Mode.Disabled, TOKENS["text_secondary"])
    assert _has_color(icon, QIcon.Mode.Normal, "#FFFFFF")
    assert not _has_color(icon, QIcon.Mode.Disabled, "#FFFFFF", tol=8)


def test_hover_icon_swap_on_enter_leave(qapp):
    from PySide6.QtCore import QEvent
    from PySide6.QtWidgets import QApplication, QPushButton
    from app.gui_icons import make_icon
    from app.gui_widgets import install_hover_icon

    btn = QPushButton()
    normal = make_icon("close", color="#171717", size=13)
    hover = make_icon("close", color="#FFFFFF", size=13)
    install_hover_icon(btn, normal, hover)
    assert btn.icon().cacheKey() == normal.cacheKey()
    QApplication.sendEvent(btn, QEvent(QEvent.Type.Enter))
    assert btn.icon().cacheKey() == hover.cacheKey()
    QApplication.sendEvent(btn, QEvent(QEvent.Type.Leave))
    assert btn.icon().cacheKey() == normal.cacheKey()


# ---------- P3-9 WCAG 대비 ----------
def _lum(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a: str, b: str) -> float:
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


@pytest.mark.parametrize("token", ["text_muted", "success_ink", "warning_ink"])
def test_text_tokens_meet_wcag_aa_on_canvas(token):
    from app.gui_theme import TOKENS

    assert contrast(TOKENS[token], "#F5F5F3") >= 4.5


def test_light_palette_preserved():
    from app.gui_theme import TOKENS

    assert TOKENS["bg_canvas"] == "#F5F5F3"
    assert TOKENS["surface"] == "#FFFFFF"
    assert TOKENS["text_primary"] == "#171717"
    assert TOKENS["primary"] == "#647FA8"


def test_legacy_alias_tokens_still_resolve():
    from app.gui_theme import LEGACY_TOKEN_ALIASES, TOKENS

    for old, new in LEGACY_TOKEN_ALIASES.items():
        assert TOKENS[old] == TOKENS[new]


# ---------- P3-11 QSS focus/pressed ----------
@pytest.mark.parametrize("selector", [
    "QPushButton#PrimaryBtn:focus",
    "QPushButton#PrimaryBtn:pressed",
    "QPushButton#TonalBtn:focus",
    "QPushButton#TonalBtn:pressed",
    "QPushButton#DangerBtn:pressed",
    "QListWidget#SessionList:focus",
])
def test_stylesheet_has_focus_and_pressed_states(selector):
    from app.gui_theme import build_stylesheet

    assert selector in build_stylesheet()
