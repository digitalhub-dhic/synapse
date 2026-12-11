"""Synapse Studio - Visual UI, Toolbar & Theme Customizer for Synapse Command."""

from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
from pathlib import Path
from typing import Any

from flask import Flask, jsonify, render_template, request

APP_PORT = 11420
DATA_DIR = Path(r"C:\ProgramData\DigiAgent")
PROG_DIR = Path(r"C:\Program Files\DigiAgent")
REPO_PATCH_DIR = Path(r"C:\synapse\core-patches")
PAYLOAD_DIR = Path(r"\\192.168.1.50\public\Synapse\4-Auto-Updater\Payload")

LIVE_QSS = DATA_DIR / "custom_theme.qss"
LIVE_LAYOUT = DATA_DIR / "toolbar_layout.json"

FEATURES_META: dict[str, dict[str, Any]] = {
    "ComputerMonitoring": {"label": "Monitor", "group": "mode", "role": "primary", "base_text_w": 40, "icon": "grid"},
    "RemoteAccess": {"label": "Remote", "group": "control", "role": "default", "base_text_w": 40, "icon": "monitor"},
    "FreezeScreen": {"label": "Freeze", "group": "control", "role": "default", "base_text_w": 36, "icon": "lock"},
    "TimedLock": {"label": "Timer", "group": "control", "role": "default", "base_text_w": 30, "icon": "timer"},
    "PowerOn": {"label": "Power on", "group": "power", "role": "default", "base_text_w": 46, "icon": "power"},
    "Reboot": {"label": "Reboot", "group": "power", "role": "default", "base_text_w": 40, "icon": "refresh"},
    "PowerDown": {"label": "Power off", "group": "power", "role": "danger", "base_text_w": 46, "icon": "poweroff"},
    "LogIn": {"label": "Log in", "group": "session", "role": "default", "base_text_w": 30, "icon": "login"},
    "LogOff": {"label": "Log off", "group": "session", "role": "default", "base_text_w": 36, "icon": "logoff"},
    "TextMessage": {"label": "Message", "group": "comms", "role": "default", "base_text_w": 46, "icon": "message"},
    "StartApplication": {"label": "Launch", "group": "tools", "role": "default", "base_text_w": 36, "icon": "app"},
    "Distribute": {"label": "Distribute", "group": "tools", "role": "default", "base_text_w": 52, "icon": "send"},
    "Demo": {"label": "Demo", "group": "extra", "role": "default", "base_text_w": 32, "icon": "cast"},
    "Collect": {"label": "Collect", "group": "extra", "role": "default", "base_text_w": 36, "icon": "download"},
    "Screenshot": {"label": "Screenshot", "group": "extra", "role": "default", "base_text_w": 56, "icon": "camera"},
    "OpenWebsite": {"label": "Website", "group": "extra", "role": "default", "base_text_w": 42, "icon": "globe"},
}

DEFAULT_SETTINGS: dict[str, Any] = {
    "btn_height": 28,
    "btn_width_scale": 100,
    "btn_uniform_width": 0,  # 0 = Fit to label cleanly, >0 = uniform width px
    "btn_radius": 7,
    "btn_font_size": 11,
    "btn_pad_x": 8,
    "bar_spacing": 4,
    "bar_pad_y": 4,
    "sep_height": 14,
    "glass_alpha": 72,
    "accent_hex": "#7CE01A",
    "highlight_hex": "#B7E34B",
    "danger_hex": "#FCA5A5",
    "danger_bg_hex": "#361014",
    "dialog_bg_hex": "#111518",
    "input_bg_hex": "#181D22",
    "border_hex": "#2A3139",
    "btn_text_hex": "#E4E8EE",
}

PRESETS: dict[str, dict[str, Any]] = {
    "synapse_slim": {
        "name": "Synapse Slim Glass",
        "desc": "Compact 28px fit-to-label glass capsules with Synapse lime highlights",
        **DEFAULT_SETTINGS,
    },
    "ultra_compact": {
        "name": "Ultra-Compact Micro",
        "desc": "Tightest 25px height and narrow width for maximum screen space",
        **DEFAULT_SETTINGS,
        "btn_height": 25,
        "btn_width_scale": 88,
        "btn_radius": 6,
        "btn_font_size": 10,
        "btn_pad_x": 6,
        "bar_spacing": 3,
        "bar_pad_y": 3,
        "sep_height": 12,
    },
    "balanced_pill": {
        "name": "Balanced Capsules",
        "desc": "Soft 32px rounded pills with subtle smoked-glass depth",
        **DEFAULT_SETTINGS,
        "btn_height": 32,
        "btn_width_scale": 108,
        "btn_radius": 16,
        "btn_font_size": 11,
        "btn_pad_x": 10,
        "bar_spacing": 5,
        "bar_pad_y": 5,
        "sep_height": 16,
        "glass_alpha": 82,
    },
    "uniform_grid": {
        "name": "Uniform Dock",
        "desc": "Equal-width 86px docked tiles with crisp 6px corners",
        **DEFAULT_SETTINGS,
        "btn_height": 30,
        "btn_uniform_width": 86,
        "btn_radius": 6,
        "btn_pad_x": 8,
        "glass_alpha": 78,
    },
}

app = Flask(__name__)
app.config["TEMPLATES_AUTO_RELOAD"] = True


def _hex_to_rgb(hx: str, fallback: tuple[int, int, int] = (124, 224, 26)) -> tuple[int, int, int]:
    hx = hx.strip().lstrip("#")
    if len(hx) == 6 and re.fullmatch(r"[0-9A-Fa-f]{6}", hx):
        return int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)
    return fallback


def _rgba(hx: str, alpha_0_1: float) -> str:
    r, g, b = _hex_to_rgb(hx)
    return f"rgba({r}, {g}, {b}, {alpha_0_1:.2f})"


def _normalize_hex(val: Any, default: str) -> str:
    if isinstance(val, str) and re.fullmatch(r"#[0-9A-Fa-f]{6}", val.strip()):
        return val.strip().upper()
    return default


def _clamp_int(val: Any, lo: int, hi: int, default: int) -> int:
    try:
        v = int(val)
        return max(lo, min(hi, v))
    except (TypeError, ValueError):
        return default


def _extract_block(qss: str, selector_start: str) -> str:
    idx = qss.find(selector_start)
    if idx < 0:
        return ""
    b_start = qss.find("{", idx)
    b_end = qss.find("}", b_start) if b_start >= 0 else -1
    if b_start < 0 or b_end < 0:
        return ""
    return qss[b_start + 1 : b_end]


def _extract_px(block: str, prop: str, default: int) -> int:
    m = re.search(rf"\b{re.escape(prop)}\s*:\s*(\d+)px", block)
    return int(m.group(1)) if m else default


def _extract_hex(block: str, prop: str, default: str) -> str:
    m = re.search(rf"\b{re.escape(prop)}\s*:\s*(#[0-9A-Fa-f]{{6}})", block)
    return m.group(1).upper() if m else default


def read_layout() -> dict[str, Any]:
    if LIVE_LAYOUT.exists():
        try:
            raw = json.loads(LIVE_LAYOUT.read_text(encoding="utf-8"))
            order = [str(x) for x in raw.get("order", [])]
            hidden = [str(x) for x in raw.get("hidden", [])]
            known = set(order) | set(hidden)
            for k in FEATURES_META:
                if k not in known:
                    hidden.append(k)
            return {"order": order, "hidden": hidden}
        except Exception:
            pass
    return {
        "order": [
            "ComputerMonitoring", "separator", "RemoteAccess", "FreezeScreen", "TimedLock",
            "separator", "PowerOn", "Reboot", "PowerDown", "separator", "LogIn", "LogOff",
            "separator", "TextMessage", "separator", "StartApplication", "Distribute",
        ],
        "hidden": ["Demo", "Collect", "Screenshot", "OpenWebsite"],
    }


def read_settings_from_qss() -> tuple[dict[str, Any], str]:
    s = dict(DEFAULT_SETTINGS)
    qss = LIVE_QSS.read_text(encoding="utf-8") if LIVE_QSS.exists() else ""
    if not qss:
        return s, ""

    tb = _extract_block(qss, "QToolBar {")
    btn = _extract_block(qss, "QToolBar#mainToolBar QToolButton, QToolBar#toolBar QToolButton {")
    chk = _extract_block(qss, "QToolBar#mainToolBar QToolButton:checked, QToolBar#toolBar QToolButton:checked {")
    dng = _extract_block(qss, 'QToolBar#mainToolBar QToolButton[role="dangerCommand"], QToolBar#toolBar QToolButton[role="dangerCommand"] {')
    sep = _extract_block(qss, "QToolBar::separator {")
    dlg = _extract_block(qss, "QDialog {")
    inp = _extract_block(qss, "QDialog QLineEdit {")

    s["btn_height"] = _extract_px(btn, "min-height", s["btn_height"])
    s["btn_radius"] = _extract_px(btn, "border-radius", s["btn_radius"])
    s["btn_font_size"] = _extract_px(btn, "font-size", s["btn_font_size"])
    m_pad = re.search(r"padding\s*:\s*\d+px\s+(\d+)px", btn)
    if m_pad:
        s["btn_pad_x"] = int(m_pad.group(1))
    s["bar_spacing"] = _extract_px(tb, "spacing", s["bar_spacing"])
    m_tbpad = re.search(r"padding\s*:\s*(\d+)px\s+\d+px", tb)
    if m_tbpad:
        s["bar_pad_y"] = int(m_tbpad.group(1))
    s["sep_height"] = _extract_px(sep, "height", s["sep_height"])

    m_alpha = re.search(r"rgba\(\s*\d+\s*,\s*\d+\s*,\s*\d+\s*,\s*([0-9.]+)\s*\)", btn)
    if m_alpha:
        s["glass_alpha"] = max(20, min(100, round(float(m_alpha.group(1)) * 100)))

    min_w = _extract_px(btn, "min-width", 66)
    max_w = _extract_px(btn, "max-width", 92)
    if min_w == max_w and min_w > 0:
        s["btn_uniform_width"] = min_w
    else:
        s["btn_uniform_width"] = 0
        # Infer width scale from Monitor rule if present
        mon = _extract_block(qss, 'QToolBar#mainToolBar QToolButton[text="Monitor"]')
        if mon:
            mw = _extract_px(mon, "max-width", 78)
            s["btn_width_scale"] = max(70, min(150, round((mw / 78.0) * 100)))

    s["btn_text_hex"] = _extract_hex(btn, "color", s["btn_text_hex"])
    s["accent_hex"] = _extract_hex(chk, "border", s["accent_hex"])
    if "border:" not in chk:
        m_chk_border = re.search(r"(#[0-9A-Fa-f]{6})", chk.split("color:")[0])
        if m_chk_border:
            s["accent_hex"] = m_chk_border.group(1).upper()
    s["highlight_hex"] = _extract_hex(chk, "color", s["highlight_hex"])
    s["danger_hex"] = _extract_hex(dng, "color", s["danger_hex"])
    s["dialog_bg_hex"] = _extract_hex(dlg, "background-color", s["dialog_bg_hex"])
    s["input_bg_hex"] = _extract_hex(inp, "background-color", s["input_bg_hex"])

    m_dborder = re.search(r"border\s*:\s*1px\s+solid\s+(#[0-9A-Fa-f]{6})", dlg)
    if m_dborder:
        s["border_hex"] = m_dborder.group(1).upper()

    return s, qss


def compute_button_width(feature_key: str, s: dict[str, Any]) -> int:
    uniform = s["btn_uniform_width"]
    if uniform > 0:
        return uniform
    base = FEATURES_META.get(feature_key, {}).get("base_text_w", 40)
    raw = round((base + s["btn_pad_x"] * 2 + 22) * (s["btn_width_scale"] / 100.0))
    return max(54, min(160, raw))


def build_toolbar_rules(s: dict[str, Any]) -> str:
    scale = s["btn_width_scale"] / 100.0
    uniform = s["btn_uniform_width"]
    h = s["btn_height"]
    rad = s["btn_radius"]
    fs = s["btn_font_size"]
    px = s["btn_pad_x"]
    sp = s["bar_spacing"]
    py = s["bar_pad_y"]
    bar_h = max(34, h + py * 2 + 4)
    sep_h = min(h - 4, s["sep_height"])
    sep_margin_y = max(2, (h - sep_h) // 2)
    alpha = s["glass_alpha"] / 100.0
    accent = s["accent_hex"]
    hi = s["highlight_hex"]
    danger = s["danger_hex"]
    txt = s["btn_text_hex"]
    d_r, d_g, d_b = _hex_to_rgb(s["danger_bg_hex"], (54, 16, 20))

    min_w = uniform if uniform > 0 else max(54, round(66 * scale))
    max_w = uniform if uniform > 0 else max(76, round(92 * scale))

    lines = [
        f"""QToolBar {{
    background-color: rgba(10, 14, 12, 0.22);
    border-bottom: 1px solid rgba(255, 255, 255, 0.06);
    padding: {py}px 14px;
    spacing: {sp}px;
}}
QToolBar#toolBar {{
    background-color: rgba(10, 14, 12, 0.22);
    border-bottom: 1px solid rgba(255, 255, 255, 0.06);
    min-height: {bar_h}px;
    max-height: {bar_h}px;
}}
QToolBar QToolButton#qt_toolbar_ext_button {{
    qproperty-visible: false;
    width: 0px;
    max-width: 0px;
    min-width: 0px;
    height: 0px;
    max-height: 0px;
    min-height: 0px;
    border: none;
    background: transparent;
    padding: 0px;
    margin: 0px;
}}

QToolBar#mainToolBar QToolButton, QToolBar#toolBar QToolButton {{
    background-color: rgba(16, 20, 24, {alpha:.2f});
    border: 1px solid rgba(255, 255, 255, 0.09);
    border-radius: {rad}px;
    color: {txt};
    font-weight: 600;
    font-size: {fs}px;
    padding: 0px {px}px;
    min-width: {min_w}px;
    max-width: {max_w}px;
    min-height: {h}px;
    max-height: {h}px;
}}"""
    ]

    if uniform == 0:
        w68 = compute_button_width("TimedLock", s)
        w74 = compute_button_width("FreezeScreen", s)
        w78 = compute_button_width("ComputerMonitoring", s)
        w84 = compute_button_width("PowerDown", s)
        w90 = compute_button_width("Distribute", s)
        lines.append(
            f"""QToolBar#mainToolBar QToolButton[text="Timer"], QToolBar#toolBar QToolButton[text="Timer"],
QToolBar#mainToolBar QToolButton[text="Log in"], QToolBar#toolBar QToolButton[text="Log in"] {{
    min-width: {w68}px;
    max-width: {w68}px;
}}
QToolBar#mainToolBar QToolButton[text="Log off"], QToolBar#toolBar QToolButton[text="Log off"],
QToolBar#mainToolBar QToolButton[text="Launch"], QToolBar#toolBar QToolButton[text="Launch"],
QToolBar#mainToolBar QToolButton[text="Freeze"], QToolBar#toolBar QToolButton[text="Freeze"] {{
    min-width: {w74}px;
    max-width: {w74}px;
}}
QToolBar#mainToolBar QToolButton[text="Reboot"], QToolBar#toolBar QToolButton[text="Reboot"],
QToolBar#mainToolBar QToolButton[text="Remote"], QToolBar#toolBar QToolButton[text="Remote"],
QToolBar#mainToolBar QToolButton[text="Monitor"], QToolBar#toolBar QToolButton[text="Monitor"] {{
    min-width: {w78}px;
    max-width: {w78}px;
}}
QToolBar#mainToolBar QToolButton[text="Power on"], QToolBar#toolBar QToolButton[text="Power on"],
QToolBar#mainToolBar QToolButton[text="Message"], QToolBar#toolBar QToolButton[text="Message"],
QToolBar#mainToolBar QToolButton[text="Power off"], QToolBar#toolBar QToolButton[text="Power off"] {{
    min-width: {w84}px;
    max-width: {w84}px;
}}
QToolBar#mainToolBar QToolButton[text="Distribute"], QToolBar#toolBar QToolButton[text="Distribute"] {{
    min-width: {w90}px;
    max-width: {w90}px;
}}"""
        )

    lines.append(
        f"""QToolBar#mainToolBar QToolButton:hover, QToolBar#toolBar QToolButton:hover {{
    background-color: rgba(28, 36, 42, 0.92);
    border: 1px solid {_rgba(accent, 0.52)};
    color: #FFFFFF;
}}
QToolBar#mainToolBar QToolButton:pressed, QToolBar#toolBar QToolButton:pressed {{
    background-color: rgba(14, 18, 22, 0.95);
    border: 1px solid {accent};
    color: #FFFFFF;
}}
QToolBar#mainToolBar QToolButton[role="dangerCommand"], QToolBar#toolBar QToolButton[role="dangerCommand"] {{
    background-color: rgba({d_r}, {d_g}, {d_b}, 0.65);
    border: 1px solid rgba(248, 113, 113, 0.30);
    color: {danger};
}}
QToolBar#mainToolBar QToolButton[role="dangerCommand"]:hover, QToolBar#toolBar QToolButton[role="dangerCommand"]:hover,
QToolBar#toolBar QToolButton[objectName*="powerDown"]:hover {{
    background-color: rgba(153, 27, 27, 0.85);
    border: 1px solid #F87171;
    color: #FFFFFF;
}}
QToolBar#toolBar QToolButton[objectName*="reboot"]:hover {{
    background-color: #38240D;
    border-color: #F59E0B;
    color: #FCD34D;
}}
QToolBar#mainToolBar QToolButton:checked, QToolBar#toolBar QToolButton:checked {{
    background: qlineargradient(x1:0, y1:0, x2:0, y2:1, stop:0 #233B14, stop:1 #16260C);
    border: 1px solid {accent};
    color: {hi};
    font-weight: 700;
}}
QToolBar#mainToolBar QToolButton:disabled, QToolBar#toolBar QToolButton:disabled {{
    background-color: rgba(14, 17, 21, 0.65);
    border: 1px solid rgba(255, 255, 255, 0.05);
    color: #4B5160;
}}
QToolBar::separator {{
    width: 1px;
    height: {sep_h}px;
    background-color: rgba(255, 255, 255, 0.08);
    border: none;
    margin: {sep_margin_y}px 3px;
}}
QToolBar::separator:horizontal {{
    width: 1px;
    height: {sep_h}px;
    background-color: rgba(255, 255, 255, 0.08);
    border: none;
    margin: {sep_margin_y}px 3px;
}}"""
    )
    return "\n".join(lines)


def build_dialog_rules(s: dict[str, Any]) -> str:
    dlg_bg = s["dialog_bg_hex"]
    inp_bg = s["input_bg_hex"]
    bdr = s["border_hex"]
    acc = s["accent_hex"]
    return f"""/* Universal Dark Modals, Dialogs, SpinBoxes & Buttons */
QDialog {{
    background-color: {dlg_bg};
    color: #FAFAFA;
    border: 1px solid {bdr};
    border-radius: 10px;
}}
QDialog QLabel {{
    color: #FAFAFA;
    font-size: 12px;
}}
QSpinBox, QDoubleSpinBox, QDialog QSpinBox, QDialog QDoubleSpinBox {{
    background-color: {inp_bg};
    color: #FAFAFA;
    border: 1px solid {bdr};
    border-radius: 7px;
    padding: 4px 8px;
    font-size: 13px;
    font-weight: bold;
    min-width: 54px;
}}
QSpinBox:focus, QDoubleSpinBox:focus {{
    border-color: {acc};
    background-color: #0C1013;
}}
QSpinBox::up-button, QSpinBox::down-button {{
    width: 0px;
    border: none;
    background: transparent;
}}
QDialog QPushButton, QDialog QDialogButtonBox QPushButton {{
    background-color: {acc};
    color: #090D07;
    font-weight: 700;
    border: 1px solid #9EF83C;
    border-radius: 6px;
    padding: 6px 16px;
    min-width: 75px;
}}
QDialog QPushButton:hover, QDialog QDialogButtonBox QPushButton:hover {{
    background-color: #8DF028;
    color: #090D07;
}}
QDialog QPushButton[text*="Cancel"], QDialog QDialogButtonBox QPushButton[text*="Cancel"] {{
    background-color: #1A1F24;
    color: #D4D4D8;
    border: 1px solid {bdr};
    font-weight: 600;
}}
QDialog QPushButton[text*="Cancel"]:hover, QDialog QDialogButtonBox QPushButton[text*="Cancel"]:hover {{
    background-color: #242B33;
    border-color: #3F4754;
    color: #FAFAFA;
}}
QDialog QLineEdit {{
    background-color: {inp_bg};
    color: #FAFAFA;
    border: 1px solid {bdr};
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
}}
QDialog QLineEdit:focus {{
    border-color: {acc};
    background-color: #0C1013;
}}
QDialog QTextEdit, QDialog QPlainTextEdit {{
    background-color: {inp_bg};
    color: #FAFAFA;
    border: 1px solid {bdr};
    border-radius: 6px;
    padding: 6px;
    font-size: 12px;
}}
QDialog QTextEdit:focus, QDialog QPlainTextEdit:focus {{
    border-color: {acc};
    background-color: #0C1013;
}}"""


def update_qss_document(qss: str, s: dict[str, Any]) -> str:
    # Replace toolbar section from "QToolBar {" up to just before "QToolBar::separator:vertical"
    m_tb = re.search(
        r"QToolBar\s*\{[\s\S]*?(?=QToolBar::separator:vertical\s*\{)",
        qss,
    )
    if not m_tb:
        raise ValueError("Could not locate QToolBar block in custom_theme.qss")
    updated = qss[: m_tb.start()] + build_toolbar_rules(s) + "\n" + qss[m_tb.end() :]

    # Replace dialog section from "/* Universal Dark Modals" up to before "/* Screenshot Management Panel */"
    m_dlg = re.search(
        r"/\*\s*Universal Dark Modals[\s\S]*?(?=/\*\s*Screenshot Management Panel\s*\*/)",
        updated,
    )
    if m_dlg:
        updated = updated[: m_dlg.start()] + build_dialog_rules(s) + "\n\n" + updated[m_dlg.end() :]

    if updated.count("{") != updated.count("}"):
        raise ValueError("Unbalanced braces detected while generating QSS")
    return updated


def sync_qss_everywhere(qss_text: str, include_payload: bool = True) -> list[str]:
    synced: list[str] = []
    if LIVE_QSS.exists():
        shutil.copy2(LIVE_QSS, DATA_DIR / "custom_theme.qss.bak_studio")
    LIVE_QSS.write_text(qss_text, encoding="utf-8")
    synced.append(str(LIVE_QSS))

    for dest in (PROG_DIR / "custom_theme.qss", REPO_PATCH_DIR / "custom_theme.qss"):
        if dest.parent.exists():
            shutil.copy2(LIVE_QSS, dest)
            synced.append(str(dest))

    if include_payload and PAYLOAD_DIR.exists():
        pdest = PAYLOAD_DIR / "custom_theme.qss"
        shutil.copy2(LIVE_QSS, pdest)
        synced.append(str(pdest))

    return synced


def check_runtime_status() -> dict[str, Any]:
    port_open = False
    try:
        with socket.create_connection(("127.0.0.1", 11410), timeout=0.4):
            port_open = True
    except OSError:
        port_open = False
    return {
        "synapse_running": port_open,
        "payload_reachable": PAYLOAD_DIR.exists(),
    }


@app.route("/")
def index():
    return render_template("studio.html")


@app.route("/api/state", methods=["GET"])
def api_state():
    settings, raw_qss = read_settings_from_qss()
    layout = read_layout()
    return jsonify(
        {
            "settings": settings,
            "layout": layout,
            "features": FEATURES_META,
            "presets": PRESETS,
            "raw_qss": raw_qss,
            "status": check_runtime_status(),
        }
    )


@app.route("/api/apply", methods=["POST"])
def api_apply():
    data = request.get_json(force=True) or {}
    in_s = data.get("settings") or {}
    in_layout = data.get("layout") or {}
    sync_payload = bool(data.get("sync_payload", True))
    restart_app = bool(data.get("restart_app", False))

    settings = {
        "btn_height": _clamp_int(in_s.get("btn_height"), 24, 46, 28),
        "btn_width_scale": _clamp_int(in_s.get("btn_width_scale"), 70, 150, 100),
        "btn_uniform_width": _clamp_int(in_s.get("btn_uniform_width"), 0, 160, 0),
        "btn_radius": _clamp_int(in_s.get("btn_radius"), 0, 20, 7),
        "btn_font_size": _clamp_int(in_s.get("btn_font_size"), 9, 15, 11),
        "btn_pad_x": _clamp_int(in_s.get("btn_pad_x"), 2, 20, 8),
        "bar_spacing": _clamp_int(in_s.get("bar_spacing"), 1, 14, 4),
        "bar_pad_y": _clamp_int(in_s.get("bar_pad_y"), 1, 14, 4),
        "sep_height": _clamp_int(in_s.get("sep_height"), 8, 36, 14),
        "glass_alpha": _clamp_int(in_s.get("glass_alpha"), 20, 100, 72),
        "accent_hex": _normalize_hex(in_s.get("accent_hex"), "#7CE01A"),
        "highlight_hex": _normalize_hex(in_s.get("highlight_hex"), "#B7E34B"),
        "danger_hex": _normalize_hex(in_s.get("danger_hex"), "#FCA5A5"),
        "danger_bg_hex": _normalize_hex(in_s.get("danger_bg_hex"), "#361014"),
        "dialog_bg_hex": _normalize_hex(in_s.get("dialog_bg_hex"), "#111518"),
        "input_bg_hex": _normalize_hex(in_s.get("input_bg_hex"), "#181D22"),
        "border_hex": _normalize_hex(in_s.get("border_hex"), "#2A3139"),
        "btn_text_hex": _normalize_hex(in_s.get("btn_text_hex"), "#E4E8EE"),
    }

    old_layout = read_layout()
    new_order = [str(x) for x in in_layout.get("order", old_layout["order"])]
    new_hidden = [str(x) for x in in_layout.get("hidden", old_layout["hidden"])]
    layout_changed = (new_order != old_layout["order"]) or (new_hidden != old_layout["hidden"])

    if LIVE_LAYOUT.exists():
        shutil.copy2(LIVE_LAYOUT, DATA_DIR / "toolbar_layout.json.bak_studio")
    LIVE_LAYOUT.write_text(
        json.dumps({"order": new_order, "hidden": new_hidden}, indent=2) + "\n",
        encoding="utf-8",
    )

    _, current_qss = read_settings_from_qss()
    new_qss = update_qss_document(current_qss, settings)
    synced_paths = sync_qss_everywhere(new_qss, include_payload=sync_payload)

    restarted = False
    if restart_app:
        subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                'Get-Process -Name "digiagent-master" -ErrorAction SilentlyContinue | Stop-Process -Force; Start-Sleep -Milliseconds 500; Start-ScheduledTask -TaskName "LaunchSynapseCommand"',
            ],
            check=False,
            creationflags=0x08000000,
        )
        restarted = True

    return jsonify(
        {
            "ok": True,
            "settings": settings,
            "layout_changed": layout_changed,
            "synced_paths": synced_paths,
            "restarted": restarted,
            "raw_qss": new_qss,
        }
    )


@app.route("/api/raw_qss", methods=["POST"])
def api_raw_qss():
    data = request.get_json(force=True) or {}
    qss_text = data.get("qss", "")
    sync_payload = bool(data.get("sync_payload", True))
    if qss_text.count("{") != qss_text.count("}"):
        return jsonify({"ok": False, "error": "Unbalanced curly braces { } in QSS."}), 400
    if "!important" in qss_text:
        return jsonify({"ok": False, "error": "Qt QSS does not support !important."}), 400
    synced = sync_qss_everywhere(qss_text, include_payload=sync_payload)
    settings, _ = read_settings_from_qss()
    return jsonify({"ok": True, "synced_paths": synced, "settings": settings})


@app.route("/api/restart", methods=["POST"])
def api_restart():
    subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-Command",
            'Get-Process -Name "digiagent-master" -ErrorAction SilentlyContinue | Stop-Process -Force; Start-Sleep -Milliseconds 500; Start-ScheduledTask -TaskName "LaunchSynapseCommand"',
        ],
        check=False,
        creationflags=0x08000000,
    )
    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=APP_PORT, debug=False, threaded=True)
