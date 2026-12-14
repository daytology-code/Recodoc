from __future__ import annotations

from functools import lru_cache

from PySide6.QtCore import QByteArray, QSize, Qt
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

_SVG_PATHS: dict[str, str] = {
    "mic": (
        '<path d="M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3Z"/>'
        '<path d="M19 10v2a7 7 0 0 1-14 0v-2"/>'
        '<line x1="12" y1="19" x2="12" y2="22"/>'
        '<line x1="8" y1="22" x2="16" y2="22"/>'
    ),
    "stop": '<rect x="6" y="6" width="12" height="12" rx="2"/>',
    "user_plus": (
        '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/>'
        '<circle cx="9" cy="7" r="4"/>'
        '<line x1="19" y1="8" x2="19" y2="14"/>'
        '<line x1="16" y1="11" x2="22" y2="11"/>'
    ),
    "clock_plus": (
        '<circle cx="12" cy="12" r="9"/>'
        '<polyline points="12 7 12 12 15.5 14"/>'
    ),
    "folder_open": (
        '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v1"/>'
        '<path d="M3 10h18l-1.5 8a2 2 0 0 1-2 1.5H6.5a2 2 0 0 1-2-1.5L3 10Z"/>'
    ),
    "folder_edit": (
        '<path d="M3 6a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6Z"/>'
        '<line x1="9" y1="13" x2="15" y2="13"/>'
    ),
    "lock": (
        '<rect x="5" y="11" width="14" height="10" rx="2"/>'
        '<path d="M8 11V7a4 4 0 0 1 8 0v4"/>'
    ),
    "check": '<polyline points="20 6 9 17 4 12"/>',
    "plus": (
        '<line x1="12" y1="5" x2="12" y2="19"/>'
        '<line x1="5" y1="12" x2="19" y2="12"/>'
    ),
    "refresh": (
        '<path d="M21 12a9 9 0 1 1-2.64-6.36"/>'
        '<polyline points="21 3 21 9 15 9"/>'
    ),
    "copy": (
        '<rect x="9" y="9" width="13" height="13" rx="2"/>'
        '<path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/>'
    ),
    "file_text": (
        '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8Z"/>'
        '<polyline points="14 2 14 8 20 8"/>'
        '<line x1="8" y1="13" x2="16" y2="13"/>'
        '<line x1="8" y1="17" x2="13" y2="17"/>'
    ),
    "alert_triangle": (
        '<path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0Z"/>'
        '<line x1="12" y1="9" x2="12" y2="13"/>'
        '<line x1="12" y1="17" x2="12.01" y2="17"/>'
    ),
    "minimize": '<line x1="5" y1="12" x2="19" y2="12"/>',
    "maximize": '<rect x="5" y="5" width="14" height="14" rx="2"/>',
    "close": (
        '<line x1="6" y1="6" x2="18" y2="18"/>'
        '<line x1="18" y1="6" x2="6" y2="18"/>'
    ),
    "cpu": (
        '<rect x="6" y="6" width="12" height="12" rx="2"/>'
        '<rect x="9" y="9" width="6" height="6"/>'
        '<line x1="9" y1="2" x2="9" y2="6"/><line x1="15" y1="2" x2="15" y2="6"/>'
        '<line x1="9" y1="18" x2="9" y2="22"/><line x1="15" y1="18" x2="15" y2="22"/>'
        '<line x1="2" y1="9" x2="6" y2="9"/><line x1="2" y1="15" x2="6" y2="15"/>'
        '<line x1="18" y1="9" x2="22" y2="9"/><line x1="18" y1="15" x2="22" y2="15"/>'
    ),
    "download": (
        '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>'
        '<polyline points="7 10 12 15 17 10"/>'
        '<line x1="12" y1="15" x2="12" y2="3"/>'
    ),
    "trash": (
        '<polyline points="3 6 5 6 21 6"/>'
        '<path d="M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6"/>'
        '<path d="M10 11v6"/><path d="M14 11v6"/>'
    ),
}

ICON_NAMES: tuple[str, ...] = tuple(_SVG_PATHS.keys())


@lru_cache(maxsize=128)
def render_svg_bytes(name: str, *, color: str = "#1F1F1F", size: int = 16) -> bytes:
    if name not in _SVG_PATHS:
        raise KeyError(f"Unknown icon name: {name!r}")
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24" fill="none" stroke="{color}" stroke-width="1.75" '
        f'stroke-linecap="round" stroke-linejoin="round">'
        f'{_SVG_PATHS[name]}'
        "</svg>"
    )
    return svg.encode("utf-8")


@lru_cache(maxsize=128)
def make_pixmap(name: str, *, color: str = "#1F1F1F", size: int = 16, dpr: int = 2) -> QPixmap:
    """Render an SVG icon at HiDPI resolution (default 2x) for razor-sharp display."""
    scale = max(1, int(dpr))
    pixel_size = size * scale
    renderer = QSvgRenderer(QByteArray(render_svg_bytes(name, color=color, size=pixel_size)))
    pixmap = QPixmap(QSize(pixel_size, pixel_size))
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    renderer.render(painter)
    painter.end()
    pixmap.setDevicePixelRatio(float(scale))
    return pixmap


@lru_cache(maxsize=128)
def make_icon(name: str, *, color: str = "#1F1F1F", size: int = 16) -> QIcon:
    return QIcon(make_pixmap(name, color=color, size=size))


@lru_cache(maxsize=64)
def make_button_icon(name: str, *, color: str, disabled_color: str, size: int = 16) -> QIcon:
    """Icon whose Disabled mode is drawn in a muted color (keeps icons visible on disabled buttons)."""
    icon = QIcon()
    icon.addPixmap(make_pixmap(name, color=color, size=size), QIcon.Mode.Normal)
    icon.addPixmap(make_pixmap(name, color=disabled_color, size=size), QIcon.Mode.Disabled)
    return icon
