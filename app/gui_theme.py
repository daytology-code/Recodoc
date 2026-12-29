from __future__ import annotations

# Homepage-Matched Marketing Palette (mirrors web/styles.css :root)
# Warm White canvas + White elevated cards + Near Black ink + Muted Blue accent
TOKENS: dict[str, str] = {
    "bg_canvas": "#F5F5F3",           # Warm White page canvas (--bg)
    "bg_chrome": "#FFFFFF",           # Top frame chrome bar (white header)
    "bg_sidebar": "#F5F5F3",          # Left sidebar & right rail surface
    "surface": "#FFFFFF",             # Elevated card surface (--bg-elevated)
    "surface_solid": "#FFFFFF",       # Dialog & modal solid surface
    "surface_alt": "#FAFAF8",         # Recessed waveform / input / log surface
    "border": "#E4E4DF",              # Hairline border (--border)
    "border_strong": "#D4D4CE",       # Stronger border (--border-strong)
    "border_subtle": "#ECECE7",       # Subtle divider
    "text_primary": "#171717",        # Near Black primary ink (--text)
    "text_secondary": "#55554F",      # Secondary ink (WCAG AA 4.5:1+ on canvas/surface)
    "text_muted": "#6B6B66",          # Caption / metadata ink (WCAG AA 4.5:1+ on #F5F5F3)
    "primary": "#647FA8",             # Muted Blue accent (--accent)
    "primary_hover": "#536D96",       # Muted Blue hover (--accent-hover)
    "primary_soft": "rgba(100, 127, 168, 0.12)",
    "on_primary": "#FFFFFF",          # Ink on dark/accent buttons
    "amber": "#B27A32",               # Restrained warm warning (light-safe) — fills/borders
    "warning": "#B27A32",             # Warning accent (borders/dots); use warning_ink for text
    "warning_ink": "#8A5A1C",         # Readable warning text (WCAG AA on light surfaces)
    "warning_soft": "rgba(178, 122, 50, 0.12)",
    "danger": "#E5484D",              # Active recording / stop red
    "danger_ink": "#C62F35",          # Readable danger text on light surfaces
    "danger_soft": "rgba(229, 72, 77, 0.10)",
    "success": "#46A758",             # Verified green (web --dash-ok) — dots/borders
    "success_ink": "#2B7A3B",         # Readable success text (WCAG AA on light surfaces)
    "success_soft": "rgba(70, 167, 88, 0.12)",
}

# Deprecated: legacy dark-theme token names kept as aliases so existing references never break.
# New code should use the right-hand token names.
LEGACY_TOKEN_ALIASES: dict[str, str] = {
    "bg_charcoal": "bg_canvas",
    "mint": "primary",
    "cyan": "primary",
}
for _old, _new in LEGACY_TOKEN_ALIASES.items():
    TOKENS[_old] = TOKENS[_new]



def build_stylesheet() -> str:
    t = TOKENS
    return f"""
    QMainWindow {{
        background: transparent;
    }}
    QWidget {{
        font-family: "Pretendard", "Inter", "Segoe UI", "Malgun Gothic", sans-serif;
        color: {t["text_primary"]};
        font-size: 14px;
    }}

    /* 1. Homepage-Matched Top Frame Chrome (White header, 40px) */
    QFrame#FrameChrome {{
        background-color: {t["bg_chrome"]};
        border-bottom: 1px solid {t["border"]};
        border-top-left-radius: 12px;
        border-top-right-radius: 12px;
    }}
    QLabel#ChromeTitle {{
        color: {t["text_primary"]};
        font-size: 13px;
        font-weight: 600;
        letter-spacing: 0.2px;
    }}
    QLabel#DateText {{
        color: {t["text_muted"]};
        font-size: 12px;
        font-weight: 500;
    }}
    QLabel#ClockText {{
        color: {t["text_secondary"]};
        font-size: 12px;
        font-weight: 600;
    }}
    QPushButton#WinCtrlBtn {{
        background: transparent;
        border: none;
        border-radius: 6px;
        min-width: 28px;
        max-width: 28px;
        min-height: 24px;
        max-height: 24px;
        padding: 0px;
    }}
    QPushButton#WinCtrlBtn:hover {{
        background-color: rgba(23, 23, 23, 0.06);
    }}
    QPushButton#WinCloseBtn {{
        background: transparent;
        border: none;
        border-radius: 6px;
        min-width: 28px;
        max-width: 28px;
        min-height: 24px;
        max-height: 24px;
        padding: 0px;
    }}
    QPushButton#WinCloseBtn:hover {{
        background-color: {t["danger"]};
    }}

    /* 2. Left Sidebar (Warm White, 204px) — Mirrors web nav surface */
    QFrame#Sidebar {{
        background-color: {t["bg_sidebar"]};
        border-right: 1px solid {t["border"]};
    }}
    QPushButton#SideNavActive {{
        background-color: {t["surface"]};
        color: {t["text_primary"]};
        border: 1px solid {t["border"]};
        border-radius: 7px;
        padding: 8px 12px;
        font-size: 13px;
        font-weight: 600;
        text-align: left;
    }}
    QPushButton#SideNavInactive {{
        background-color: transparent;
        color: {t["text_secondary"]};
        border: 1px solid transparent;
        border-radius: 7px;
        padding: 8px 12px;
        font-size: 13px;
        font-weight: 500;
        text-align: left;
    }}
    QPushButton#SideNavInactive:hover {{
        background-color: rgba(23, 23, 23, 0.04);
        color: {t["text_primary"]};
    }}

    QFrame#StorageBox {{
        background-color: {t["surface"]};
        border: 1px solid {t["border"]};
        border-radius: 8px;
    }}
    QLabel#StorageTitle {{
        color: {t["text_primary"]};
        font-size: 12px;
        font-weight: 600;
    }}
    QLabel#OmniboxPath {{
        color: {t["text_secondary"]};
        font-size: 11px;
    }}
    QLabel#StorageVerified {{
        color: {t["primary"]};
        font-size: 11px;
        font-weight: 600;
    }}

    /* 3. Center Stage & Right Rail — Mirrors web page canvas + white cards */
    QFrame#CenterStage {{
        background-color: {t["bg_canvas"]};
        border: none;
    }}
    QFrame#RightRail {{
        background-color: {t["bg_sidebar"]};
        border-left: 1px solid {t["border"]};
    }}
    QFrame#WorkPanel, QFrame#RailPanel {{
        background-color: {t["surface"]};
        border: 1px solid {t["border"]};
        border-radius: 10px;
    }}
    QFrame#WaveBox {{
        background-color: {t["surface_alt"]};
        border: 1px solid {t["border"]};
        border-radius: 10px;
    }}
    QFrame#ScheduleRow {{
        background-color: {t["surface"]};
        border: 1px solid {t["border_subtle"]};
        border-radius: 8px;
    }}

    /* Typography */
    QLabel#HeroMeta {{
        color: {t["text_secondary"]};
        font-size: 12px;
        font-weight: 500;
        letter-spacing: 0.3px;
    }}
    QLabel#HeroTimer {{
        color: {t["text_primary"]};
        font-family: "Inter", "Segoe UI", "Consolas", sans-serif;
        font-size: 32px;
        font-weight: 700;
        letter-spacing: -0.6px;
    }}
    QLabel#PanelHeading {{
        color: {t["text_primary"]};
        font-size: 13px;
        font-weight: 600;
        letter-spacing: -0.1px;
    }}
    QLabel#MutedLabel {{
        color: {t["text_secondary"]};
        font-size: 12px;
    }}

    /* Inline info & warning banners (AI model tab) */
    QFrame#InfoBanner {{
        background-color: rgba(100, 127, 168, 0.08);
        border: 1px solid rgba(100, 127, 168, 0.24);
        border-radius: 8px;
    }}
    QLabel#InfoText {{
        color: #3D5478;
        font-size: 11px;
        font-weight: 500;
    }}
    QFrame#WarnBanner {{
        background-color: {t["warning_soft"]};
        border: 1px solid rgba(178, 122, 50, 0.38);
        border-radius: 8px;
    }}
    QLabel#WarnText {{
        color: {t["warning_ink"]};
        font-size: 11px;
        font-weight: 600;
    }}
    QToolTip {{
        background-color: {t["surface"]};
        color: {t["text_primary"]};
        border: 1px solid {t["border_strong"]};
        padding: 5px 7px;
        font-size: 11px;
    }}

    /* Buttons (mirrors web .btn-primary / .btn-secondary) */
    QPushButton#PrimaryBtn {{
        background-color: {t["text_primary"]};
        color: {t["on_primary"]};
        border: 1px solid {t["text_primary"]};
        border-radius: 7px;
        padding: 7px 14px;
        font-weight: 600;
        font-size: 13px;
    }}
    QPushButton#PrimaryBtn:hover {{
        background-color: #2E2E2E;
        border-color: #2E2E2E;
    }}
    QPushButton#PrimaryBtn:disabled {{
        background-color: {t["border"]};
        color: {t["text_muted"]};
        border-color: {t["border"]};
    }}

    QPushButton#TonalBtn {{
        background-color: {t["surface"]};
        color: {t["text_primary"]};
        border: 1px solid {t["border_strong"]};
        border-radius: 7px;
        padding: 7px 12px;
        font-weight: 500;
        font-size: 13px;
    }}
    QPushButton#TonalBtn:hover {{
        background-color: {t["bg_canvas"]};
        border-color: {t["text_primary"]};
    }}
    QPushButton#TonalBtn:disabled {{
        background-color: {t["surface_alt"]};
        color: {t["text_muted"]};
        border-color: {t["border_subtle"]};
    }}

    QPushButton#MiniBtn {{
        background-color: {t["surface_alt"]};
        color: {t["text_primary"]};
        border: 1px solid {t["border"]};
        border-radius: 6px;
        padding: 4px 8px;
        font-size: 12px;
        font-weight: 500;
    }}
    QPushButton#MiniBtn:hover {{
        background-color: {t["surface"]};
        border-color: {t["border_strong"]};
    }}

    QPushButton#DangerBtn {{
        background-color: {t["danger_soft"]};
        color: {t["danger_ink"]};
        border: 1px solid rgba(229, 72, 77, 0.30);
        border-radius: 7px;
        padding: 7px 13px;
        font-weight: 600;
        font-size: 13px;
    }}
    QPushButton#DangerBtn:hover {{
        background-color: rgba(229, 72, 77, 0.18);
        border-color: rgba(229, 72, 77, 0.55);
    }}
    QPushButton#DangerBtn:disabled {{
        background-color: {t["surface_alt"]};
        color: {t["text_muted"]};
        border-color: {t["border_subtle"]};
    }}

    /* Keyboard focus & pressed feedback (accessibility) */
    QPushButton#PrimaryBtn:focus {{
        border: 2px solid {t["primary"]};
    }}
    QPushButton#PrimaryBtn:pressed {{
        background-color: #000000;
        border-color: #000000;
    }}
    QPushButton#TonalBtn:focus, QPushButton#MiniBtn:focus {{
        border: 2px solid {t["primary"]};
    }}
    QPushButton#TonalBtn:pressed, QPushButton#MiniBtn:pressed {{
        background-color: {t["border"]};
        border-color: {t["text_primary"]};
    }}
    QPushButton#DangerBtn:focus {{
        border: 2px solid {t["danger_ink"]};
    }}
    QPushButton#DangerBtn:pressed {{
        background-color: rgba(229, 72, 77, 0.26);
        border-color: {t["danger_ink"]};
    }}
    QPushButton#SideNavInactive:focus, QPushButton#SideNavActive:focus {{
        border: 1px solid {t["primary"]};
    }}
    QPushButton#SideNavInactive:pressed {{
        background-color: rgba(23, 23, 23, 0.08);
    }}
    QPushButton#IconBtn:pressed, QPushButton#WinCtrlBtn:pressed {{
        background-color: rgba(23, 23, 23, 0.10);
    }}
    QPushButton#WinCloseBtn:pressed {{
        background-color: {t["danger_ink"]};
    }}

    QPushButton#IconBtn {{
        background: transparent;
        border: none;
        border-radius: 6px;
        min-width: 26px;
        max-width: 26px;
        min-height: 26px;
        max-height: 26px;
        padding: 0px;
    }}
    QPushButton#IconBtn:hover {{
        background-color: rgba(23, 23, 23, 0.05);
    }}

    /* Inputs, Lists & Logs */
    QLineEdit {{
        background-color: {t["surface"]};
        border: 1px solid {t["border"]};
        border-radius: 6px;
        padding: 4px 6px;
        font-weight: 600;
        font-size: 12px;
        color: {t["text_primary"]};
    }}
    QLineEdit:focus {{
        border: 1px solid {t["primary"]};
    }}
    QLineEdit:disabled {{
        background-color: {t["bg_canvas"]};
        color: {t["text_muted"]};
        border-color: {t["border_subtle"]};
    }}

    QListWidget#SessionList {{
        background-color: {t["surface_alt"]};
        border: 1px solid {t["border_subtle"]};
        border-radius: 8px;
        padding: 4px;
        font-size: 13px;
        color: {t["text_primary"]};
        outline: none;
    }}
    QListWidget#SessionList::item {{
        padding: 8px 10px;
        border-radius: 6px;
        color: {t["text_primary"]};
    }}
    QListWidget#SessionList::item:selected {{
        background-color: {t["primary_soft"]};
        color: {t["text_primary"]};
        font-weight: 600;
    }}
    QListWidget#SessionList::item:hover:!selected {{
        background-color: rgba(23, 23, 23, 0.04);
    }}
    QListWidget#SessionList:focus {{
        border: 1px solid {t["primary"]};
    }}
    QListWidget#SessionList::item:pressed {{
        background-color: rgba(100, 127, 168, 0.20);
    }}
    QPlainTextEdit#LogView {{
        background-color: {t["surface_alt"]};
        color: {t["text_primary"]};
        border: 1px solid {t["border"]};
        border-radius: 10px;
        padding: 10px 12px;
        font-family: "Consolas", "Pretendard", "Malgun Gothic", monospace;
        font-size: 12px;
        selection-background-color: {t["primary_soft"]};
        selection-color: {t["text_primary"]};
    }}

    /* Bottom Status Bar */
    QFrame#StatusBar {{
        background-color: {t["bg_chrome"]};
        border-top: 1px solid {t["border"]};
        border-bottom-left-radius: 12px;
        border-bottom-right-radius: 12px;
    }}
    QLabel#StatusBarText {{
        color: {t["text_muted"]};
        font-size: 12px;
    }}

    /* Slim Light Scrollbars */
    QScrollBar:vertical {{
        background: transparent;
        width: 7px;
        margin: 4px 2px;
    }}
    QScrollBar::handle:vertical {{
        background: #D4D4CE;
        border-radius: 3px;
        min-height: 24px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: #B9B9B1;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0px;
    }}
    QScrollBar:horizontal {{
        background: transparent;
        height: 7px;
        margin: 2px 4px;
    }}
    QScrollBar::handle:horizontal {{
        background: #D4D4CE;
        border-radius: 3px;
        min-width: 24px;
    }}
    QScrollBar::handle:horizontal:hover {{
        background: #B9B9B1;
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
        width: 0px;
    }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical,
    QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
        background: transparent;
    }}
    """