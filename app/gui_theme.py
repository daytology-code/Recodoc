from __future__ import annotations

# Homepage-Matched Linear / Apple Product Dashboard Palette
# Mirrors web/styles.css (.product-frame, .frame-chrome, .dash-sidebar, .dash-main, .dash-summary)
TOKENS: dict[str, str] = {
    "bg_canvas": "#111318",           # Charcoal primary background
    "bg_charcoal": "#111318",         # Alias for Charcoal background
    "bg_chrome": "#161920",           # Top frame chrome bar
    "bg_sidebar": "#14171E",          # Left sidebar & right rail surface
    "surface": "#1C2028",             # Elevated card surface
    "surface_solid": "#1C2028",       # Dialog & modal solid surface
    "surface_alt": "#171B22",         # Recessed waveform / input / log surface
    "border": "#2A2F3A",              # Crisp 1px architectural hairline
    "border_subtle": "#232833",       # Subtle divider
    "text_primary": "#FFFFFF",        # Pure white primary ink
    "text_secondary": "#A5A9B2",      # Restrained cool gray
    "text_muted": "#6E7482",          # Subtle caption / metadata ink
    "primary": "#647FA8",             # Muted Blue accent
    "primary_hover": "#7490BA",       # Muted Blue hover
    "primary_soft": "rgba(100, 127, 168, 0.16)",
    "mint": "#647FA8",                # Alias for accent compatibility
    "amber": "#D49B54",               # Restrained warm warning
    "danger": "#E5484D",              # Active recording / stop red
    "danger_soft": "rgba(229, 72, 77, 0.14)",
    "success": "#46A758",             # Verified green
    "success_soft": "rgba(70, 167, 88, 0.14)",
}


def build_stylesheet() -> str:
    t = TOKENS
    return f"""
    QMainWindow {{
        background: transparent;
    }}
    QWidget {{
        font-family: "Pretendard", "Inter", "Segoe UI", "Malgun Gothic", sans-serif;
        color: {t["text_primary"]};
        font-size: 13px;
    }}

    /* 1. Homepage-Matched Top Frame Chrome (#161920, 40px) */
    QFrame#FrameChrome {{
        background-color: {t["bg_chrome"]};
        border-bottom: 1px solid {t["border"]};
        border-top-left-radius: 12px;
        border-top-right-radius: 12px;
    }}
    QLabel#ChromeTitle {{
        color: {t["text_primary"]};
        font-size: 12px;
        font-weight: 600;
        letter-spacing: 0.2px;
    }}
    QLabel#DateText {{
        color: {t["text_muted"]};
        font-size: 11px;
        font-weight: 500;
    }}
    QLabel#ClockText {{
        color: {t["text_secondary"]};
        font-size: 11px;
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
        background-color: rgba(255, 255, 255, 0.08);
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

    /* 2. Left Sidebar (#14171E, 204px) — Mirrors .dash-sidebar */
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
        font-size: 12px;
        font-weight: 600;
        text-align: left;
    }}
    QPushButton#SideNavInactive {{
        background-color: transparent;
        color: {t["text_secondary"]};
        border: 1px solid transparent;
        border-radius: 7px;
        padding: 8px 12px;
        font-size: 12px;
        font-weight: 500;
        text-align: left;
    }}
    QPushButton#SideNavInactive:hover {{
        background-color: rgba(255, 255, 255, 0.04);
        color: {t["text_primary"]};
    }}

    QFrame#StorageBox {{
        background-color: {t["surface"]};
        border: 1px solid {t["border"]};
        border-radius: 8px;
    }}
    QLabel#StorageTitle {{
        color: {t["text_primary"]};
        font-size: 11px;
        font-weight: 600;
    }}
    QLabel#OmniboxPath {{
        color: {t["text_secondary"]};
        font-size: 10px;
    }}
    QLabel#StorageVerified {{
        color: {t["primary"]};
        font-size: 10px;
        font-weight: 600;
    }}

    /* 3. Center Stage & Right Rail — Mirrors .dash-main & .dash-summary */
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
        background-color: {t["surface_alt"]};
        border: 1px solid {t["border_subtle"]};
        border-radius: 8px;
    }}

    /* Typography */
    QLabel#HeroMeta {{
        color: {t["text_secondary"]};
        font-size: 11px;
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
        font-size: 12px;
        font-weight: 600;
        letter-spacing: -0.1px;
    }}
    QLabel#MutedLabel {{
        color: {t["text_secondary"]};
        font-size: 11px;
    }}

    /* Buttons (Crisp Linear Style) */
    QPushButton#PrimaryBtn {{
        background-color: {t["primary"]};
        color: #FFFFFF;
        border: 1px solid {t["primary"]};
        border-radius: 7px;
        padding: 7px 14px;
        font-weight: 600;
        font-size: 12px;
    }}
    QPushButton#PrimaryBtn:hover {{
        background-color: {t["primary_hover"]};
        border-color: {t["primary_hover"]};
    }}
    QPushButton#PrimaryBtn:disabled {{
        background-color: #262C38;
        color: {t["text_muted"]};
        border-color: {t["border_subtle"]};
    }}

    QPushButton#TonalBtn {{
        background-color: {t["surface"]};
        color: {t["text_primary"]};
        border: 1px solid {t["border"]};
        border-radius: 7px;
        padding: 7px 12px;
        font-weight: 500;
        font-size: 12px;
    }}
    QPushButton#TonalBtn:hover {{
        background-color: #242A35;
        border-color: #3A4252;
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
        font-size: 11px;
        font-weight: 500;
    }}
    QPushButton#MiniBtn:hover {{
        background-color: #242A35;
        border-color: #3A4252;
    }}

    QPushButton#DangerBtn {{
        background-color: {t["danger_soft"]};
        color: #FCA5A5;
        border: 1px solid rgba(229, 72, 77, 0.35);
        border-radius: 7px;
        padding: 7px 13px;
        font-weight: 600;
        font-size: 12px;
    }}
    QPushButton#DangerBtn:hover {{
        background-color: rgba(229, 72, 77, 0.24);
        border-color: rgba(229, 72, 77, 0.60);
    }}
    QPushButton#DangerBtn:disabled {{
        background-color: {t["surface_alt"]};
        color: {t["text_muted"]};
        border-color: {t["border_subtle"]};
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
        background-color: rgba(255, 255, 255, 0.07);
    }}

    /* Inputs, Lists & Logs */
    QLineEdit {{
        background-color: {t["bg_canvas"]};
        border: 1px solid {t["border"]};
        border-radius: 6px;
        padding: 4px 6px;
        font-weight: 600;
        font-size: 11px;
        color: {t["text_primary"]};
    }}
    QLineEdit:focus {{
        border: 1px solid {t["primary"]};
    }}
    QLineEdit:disabled {{
        background-color: #14171E;
        color: {t["text_muted"]};
        border-color: {t["border_subtle"]};
    }}

    QListWidget#SessionList {{
        background-color: {t["surface_alt"]};
        border: 1px solid {t["border_subtle"]};
        border-radius: 8px;
        padding: 4px;
        font-size: 12px;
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
        color: #FFFFFF;
        font-weight: 600;
    }}
    QListWidget#SessionList::item:hover:!selected {{
        background-color: rgba(255, 255, 255, 0.04);
    }}
    QPlainTextEdit#LogView {{
        background-color: {t["surface_alt"]};
        color: {t["text_primary"]};
        border: 1px solid {t["border"]};
        border-radius: 10px;
        padding: 10px 12px;
        font-family: "Consolas", "Pretendard", "Malgun Gothic", monospace;
        font-size: 11px;
        selection-background-color: {t["primary_soft"]};
        selection-color: #FFFFFF;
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
        font-size: 11px;
    }}

    /* Slim Dark Scrollbars */
    QScrollBar:vertical {{
        background: transparent;
        width: 7px;
        margin: 4px 2px;
    }}
    QScrollBar::handle:vertical {{
        background: #343B49;
        border-radius: 3px;
        min-height: 24px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: #4B5568;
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
        background: #343B49;
        border-radius: 3px;
        min-width: 24px;
    }}
    QScrollBar::handle:horizontal:hover {{
        background: #4B5568;
    }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
        width: 0px;
    }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical,
    QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{
        background: transparent;
    }}
    """
