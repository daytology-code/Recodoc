from __future__ import annotations

# Linear / Apple-inspired Restraint Dark Product Dashboard Palette
TOKENS: dict[str, str] = {
    "bg_charcoal": "#111318",
    "tab_strip": "#0D0F13",
    "tab_active": "#1C2028",
    "toolbar": "#14171D",
    "omnibox_bg": "#1C2028",
    "omnibox_hover": "#232833",
    "page_bg": "#111318",
    "surface": "#1C2028",
    "surface_solid": "#1C2028",
    "surface_alt": "#161920",
    "border": "#2A2F3A",
    "border_subtle": "#232833",
    "text_primary": "#FFFFFF",
    "text_secondary": "#A5A9B2",
    "text_muted": "#767C89",
    "mint": "#647FA8",          # Unified Muted Blue accent alias for compatibility
    "cyan": "#89A3CA",
    "amber": "#E5A00D",
    "primary": "#647FA8",
    "primary_hover": "#7893BC",
    "primary_soft": "rgba(100, 127, 168, 0.18)",
    "danger": "#E5484D",
    "danger_hover": "#F0565B",
    "danger_soft": "rgba(229, 72, 77, 0.16)",
    "success": "#46A758",
    "success_soft": "rgba(70, 167, 88, 0.16)",
    "warning": "#E5A00D",
    "warning_soft": "rgba(229, 160, 13, 0.16)",
}


def build_stylesheet() -> str:
    t = TOKENS
    return f"""
    QMainWindow {{
        background-color: transparent;
        color: {t["text_primary"]};
        font-family: "Inter", "Pretendard", "Malgun Gothic", "Segoe UI", sans-serif;
        font-size: 13px;
    }}

    /* Top Tab Strip */
    QFrame#TabStrip {{
        background-color: {t["tab_strip"]};
        border-top-left-radius: 14px;
        border-top-right-radius: 14px;
        border-bottom: 1px solid {t["border"]};
    }}
    QPushButton#TabActive {{
        background-color: {t["tab_active"]};
        color: {t["text_primary"]};
        border: 1px solid {t["border"]};
        border-bottom: none;
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
        border-bottom-left-radius: 0px;
        border-bottom-right-radius: 0px;
        padding: 6px 15px;
        font-weight: 600;
        font-size: 12px;
    }}
    QPushButton#TabInactive {{
        background-color: transparent;
        color: {t["text_secondary"]};
        border: none;
        border-top-left-radius: 8px;
        border-top-right-radius: 8px;
        padding: 6px 15px;
        font-weight: 500;
        font-size: 12px;
    }}
    QPushButton#TabInactive:hover {{
        background-color: rgba(255, 255, 255, 0.04);
        color: {t["text_primary"]};
    }}
    QLabel#ClockText {{
        color: {t["text_primary"]};
        font-family: "Consolas", "Inter", monospace;
        font-size: 13px;
        font-weight: 600;
    }}
    QLabel#DateText {{
        color: {t["text_secondary"]};
        font-size: 11px;
    }}

    /* Toolbar & Omnibox */
    QFrame#Toolbar {{
        background-color: {t["toolbar"]};
        border-bottom: 1px solid {t["border_subtle"]};
    }}
    QFrame#Omnibox {{
        background-color: {t["omnibox_bg"]};
        border: 1px solid {t["border"]};
        border-radius: 8px;
    }}
    QFrame#Omnibox:hover {{
        background-color: {t["omnibox_hover"]};
        border: 1px solid #3A4150;
    }}
    QLabel#OmniboxPath {{
        color: {t["text_primary"]};
        font-family: "Consolas", "Malgun Gothic", monospace;
        font-size: 12px;
    }}
    QLabel#SecurityChip {{
        color: {t["cyan"]};
        font-size: 11px;
        font-weight: 600;
    }}
    QPushButton#IconBtn {{
        background-color: transparent;
        border: none;
        border-radius: 6px;
        padding: 4px;
        min-width: 28px;
        min-height: 28px;
    }}
    QPushButton#IconBtn:hover {{
        background-color: rgba(255, 255, 255, 0.07);
    }}
    QPushButton#WinCtrlBtn, QPushButton#WinCloseBtn {{
        background-color: transparent;
        border: none;
        border-radius: 6px;
        min-width: 30px;
        max-width: 30px;
        min-height: 28px;
        max-height: 28px;
        padding: 0px;
    }}
    QPushButton#WinCtrlBtn:hover {{
        background-color: rgba(255, 255, 255, 0.08);
    }}
    QPushButton#WinCloseBtn:hover {{
        background-color: {t["danger"]};
    }}

    /* Restrained Dark Panels */
    QFrame#WorkPanel, QFrame#RailPanel {{
        background-color: {t["surface"]};
        border: 1px solid {t["border"]};
        border-radius: 10px;
    }}
    QFrame#ScheduleRow {{
        background-color: {t["surface_alt"]};
        border: 1px solid {t["border_subtle"]};
        border-radius: 8px;
    }}
    QFrame#StatusBar {{
        background-color: {t["tab_strip"]};
        border-top: 1px solid {t["border"]};
        border-bottom-left-radius: 14px;
        border-bottom-right-radius: 14px;
    }}
    QLabel#StatusBarText {{
        color: {t["text_secondary"]};
        font-size: 11px;
    }}
    QLabel#PanelHeading {{
        color: {t["text_primary"]};
        font-size: 13px;
        font-weight: 600;
        letter-spacing: -0.01em;
    }}
    QLabel#MutedLabel {{
        color: {t["text_secondary"]};
        font-size: 11px;
    }}
    QLabel#MintTelemetry {{
        color: {t["text_primary"]};
        font-family: "Consolas", "Inter", monospace;
        font-size: 18px;
        font-weight: 600;
        letter-spacing: 0.2px;
    }}
    QLabel#TelemetryDivider {{
        color: {t["border"]};
        font-size: 15px;
    }}

    /* Linear-inspired Crisp Buttons */
    QPushButton#PrimaryBtn, QPushButton#DangerBtn, QPushButton#TonalBtn {{
        border-radius: 8px;
        padding: 0px 14px;
        min-height: 32px;
        max-height: 32px;
        font-size: 12px;
        font-weight: 600;
    }}
    QPushButton#PrimaryBtn {{
        background-color: {t["primary"]};
        color: #FFFFFF;
        border: 1px solid {t["primary"]};
    }}
    QPushButton#PrimaryBtn:hover {{
        background-color: {t["primary_hover"]};
        border-color: {t["primary_hover"]};
    }}
    QPushButton#PrimaryBtn:disabled {{
        background-color: #262B36;
        color: #5C6370;
        border-color: #2A2F3A;
    }}
    QPushButton#DangerBtn {{
        background-color: {t["danger_soft"]};
        color: #FF8E91;
        border: 1px solid rgba(229, 72, 77, 0.45);
    }}
    QPushButton#DangerBtn:hover {{
        background-color: {t["danger"]};
        color: #FFFFFF;
        border-color: {t["danger"]};
    }}
    QPushButton#DangerBtn:disabled {{
        background-color: #1F232C;
        color: #555B66;
        border-color: #2A2F3A;
    }}
    QPushButton#TonalBtn {{
        background-color: #232833;
        color: {t["text_primary"]};
        border: 1px solid {t["border"]};
    }}
    QPushButton#TonalBtn:hover {{
        background-color: #2B313F;
        border-color: #3D4556;
    }}
    QPushButton#TonalBtn:disabled {{
        background-color: #1A1E26;
        color: #555B66;
        border-color: #232833;
    }}

    /* Inputs */
    QLineEdit {{
        background-color: {t["bg_charcoal"]};
        color: {t["text_primary"]};
        border: 1px solid {t["border"]};
        border-radius: 6px;
        padding: 4px 6px;
        font-family: "Consolas", monospace;
        font-size: 12px;
        selection-background-color: {t["primary_soft"]};
        selection-color: #FFFFFF;
    }}
    QLineEdit:focus {{
        border: 1.5px solid {t["primary"]};
    }}

    /* Lists & Logs */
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
        border: 1px solid {t["border_subtle"]};
        border-radius: 8px;
        padding: 8px;
        font-family: "Consolas", "Malgun Gothic", monospace;
        font-size: 12px;
        selection-background-color: {t["primary_soft"]};
        selection-color: #FFFFFF;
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
