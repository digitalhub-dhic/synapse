"""Synapse Studio — Pro Photoshop-style Theme, Toolbar & Client UI Customizer."""

from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import sys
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
LIVE_CLIENT_CFG = DATA_DIR / "client_config.json"
DIGICLIENT_EXE = PROG_DIR / "DigiClient.exe"
DIGICLI_EXE = PROG_DIR / "digiagent-cli.exe"
PUB_KEY_FILE = DATA_DIR / "keys" / "public" / "Digihub" / "key"
VERSION_TXT = DATA_DIR / "installed_version.txt"
PAYLOAD_VER_JSON = PAYLOAD_DIR / "client_version.json"

TEXTMESSAGE_DLL = PROG_DIR / "plugins" / "textmessage.dll"
POWERCONTROL_DLL = PROG_DIR / "plugins" / "powercontrol.dll"
SCREENLOCK_DLL = PROG_DIR / "plugins" / "screenlock.dll"

DLL_SLOTS = {
    "client_msg_box": (TEXTMESSAGE_DLL, 30912, "QMessageBox"),
    "teacher_msg_body": (TEXTMESSAGE_DLL, 31888, "QDialog"),
    "teacher_msg_send": (TEXTMESSAGE_DLL, 33056, "QPushButton"),
    "client_shutdown": (POWERCONTROL_DLL, 89264, "QDialog"),
    "power_down_modal": (POWERCONTROL_DLL, 93224, "QDialog"),
    "power_down_count": (POWERCONTROL_DLL, 96320, "font-size:"),
    "timed_lock_modal": (SCREENLOCK_DLL, 62304, "QDialog"),
}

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
    "btn_uniform_width": 0,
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

DEFAULT_CLIENT: dict[str, Any] = {
    "lock_title": "DIGIHUB LAB",
    "lock_message": "Screen locked by instructor. Please pay attention to the front.",
    "lock_timer_min": 15,
    "lock_timer_enabled": False,
    # Student Message Box (textmessage.dll @30912)
    "msg_bg_hex": "#111518",
    "msg_border_hex": "#2A3139",
    "msg_text_hex": "#FAFAFA",
    "msg_font_size": 13,
    "msg_btn_bg_hex": "#7CE01A",
    "msg_btn_text_hex": "#090D07",
    "msg_btn_hover_hex": "#8DF028",
    "msg_btn_radius": 6,
    # Student Shutdown Countdown (powercontrol.dll @89264)
    "sd_bg_hex": "#111518",
    "sd_border_hex": "#7F2D36",
    "sd_text_hex": "#FAFAFA",
    "sd_font_size": 13,
    "sd_track_hex": "#181D22",
    "sd_chunk_hex": "#EF4444",
    "sd_radius": 12,
}

PRESETS: dict[str, dict[str, Any]] = {
    "synapse_slim": {
        "name": "Synapse Slim Glass",
        "desc": "Compact 28px fit-to-label capsules with lime highlights",
        **DEFAULT_SETTINGS,
    },
    "ultra_compact": {
        "name": "Ultra-Compact Micro",
        "desc": "Tightest 25px height and narrow pill length",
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
        "desc": "Soft 32px rounded pills with smoked-glass depth",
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
        "desc": "Equal-width 86px docked tiles",
        **DEFAULT_SETTINGS,
        "btn_height": 30,
        "btn_uniform_width": 86,
        "btn_radius": 6,
        "btn_pad_x": 8,
        "glass_alpha": 78,
    },
}

BASE_BUNDLE_DIR = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
app = Flask(__name__, template_folder=str(BASE_BUNDLE_DIR / "templates"))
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
        return max(lo, min(hi, int(val)))
    except (TypeError, ValueError):
        return default


def _read_dll_slot(path: Path, off: int, prefix: str) -> tuple[int, str]:
    if not path.exists():
        return 0, ""
    data = path.read_bytes()
    end = off
    while end + 1 < len(data) and not (data[end] == 0 and data[end + 1] == 0):
        end += 2
    txt = data[off:end].decode("utf-16le", errors="ignore").strip()
    if not txt.startswith(prefix):
        return 0, ""
    return (end - off) // 2, txt


def _patch_dll_slot(buf: bytearray, off: int, prefix: str, new_str: str) -> None:
    if new_str.count("{") != new_str.count("}"):
        raise ValueError(f"Unbalanced braces in DLL string starting with {prefix}")
    end = off
    while end + 1 < len(buf) and not (buf[end] == 0 and buf[end + 1] == 0):
        end += 2
    slot_chars = (end - off) // 2
    curr = buf[off:end].decode("utf-16le", errors="ignore").strip()
    if not curr.startswith(prefix):
        raise ValueError(f"Unexpected prefix at offset {off} (expected {prefix})")
    if len(new_str) > slot_chars:
        raise ValueError(f"CSS length {len(new_str)} exceeds slot capacity {slot_chars} for {prefix}")
    raw = new_str.ljust(slot_chars).encode("utf-16le")
    buf[off : off + len(raw)] = raw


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


def read_client_state() -> dict[str, Any]:
    c = dict(DEFAULT_CLIENT)
    if LIVE_CLIENT_CFG.exists():
        try:
            raw = json.loads(LIVE_CLIENT_CFG.read_text(encoding="utf-8"))
            c["lock_title"] = str(raw.get("title", c["lock_title"]))[:60]
            c["lock_message"] = str(raw.get("message", c["lock_message"]))[:240]
            c["lock_timer_min"] = _clamp_int(raw.get("timerDuration"), 1, 240, 15)
            c["lock_timer_enabled"] = bool(raw.get("timerEnabled", False))
        except Exception:
            pass

    # Parse Student Message Box CSS from textmessage.dll
    _, tm_css = _read_dll_slot(*DLL_SLOTS["client_msg_box"])
    if tm_css:
        qmb = _extract_block(tm_css, "QMessageBox")
        qlb = _extract_block(tm_css, "QLabel")
        qpb = _extract_block(tm_css, "QPushButton{") or _extract_block(tm_css, "QPushButton {")
        qph = _extract_block(tm_css, "QPushButton:hover")
        c["msg_bg_hex"] = _extract_hex(qmb, "background", c["msg_bg_hex"])
        m_b = re.search(r"border\s*:[^;}]*?(#[0-9A-Fa-f]{6})", qmb)
        if m_b:
            c["msg_border_hex"] = m_b.group(1).upper()
        c["msg_text_hex"] = _extract_hex(qlb, "color", c["msg_text_hex"])
        c["msg_font_size"] = _extract_px(qlb, "font-size", c["msg_font_size"])
        c["msg_btn_bg_hex"] = _extract_hex(qpb, "background", c["msg_btn_bg_hex"])
        c["msg_btn_text_hex"] = _extract_hex(qpb, "color", c["msg_btn_text_hex"])
        c["msg_btn_radius"] = _extract_px(qpb, "border-radius", c["msg_btn_radius"])
        c["msg_btn_hover_hex"] = _extract_hex(qph, "background", c["msg_btn_hover_hex"])

    # Parse Student Shutdown Dialog CSS from powercontrol.dll
    _, sd_css = _read_dll_slot(*DLL_SLOTS["client_shutdown"])
    if sd_css:
        qd = _extract_block(sd_css, "QDialog")
        ql = _extract_block(sd_css, "QLabel")
        qp = _extract_block(sd_css, "QProgressBar{") or _extract_block(sd_css, "QProgressBar {")
        qc = _extract_block(sd_css, "QProgressBar::chunk")
        c["sd_bg_hex"] = _extract_hex(qd, "background-color", c["sd_bg_hex"])
        m_b = re.search(r"border\s*:[^;}]*?(#[0-9A-Fa-f]{6})", qd)
        if m_b:
            c["sd_border_hex"] = m_b.group(1).upper()
        c["sd_radius"] = _extract_px(qd, "border-radius", c["sd_radius"])
        c["sd_text_hex"] = _extract_hex(ql, "color", c["sd_text_hex"])
        c["sd_font_size"] = _extract_px(ql, "font-size", c["sd_font_size"])
        c["sd_track_hex"] = _extract_hex(qp, "background-color", c["sd_track_hex"])
        c["sd_chunk_hex"] = _extract_hex(qc, "background-color", c["sd_chunk_hex"])

    return c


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
        mon = _extract_block(qss, 'QToolBar#mainToolBar QToolButton[text="Monitor"]')
        if mon:
            mw = _extract_px(mon, "max-width", 78)
            s["btn_width_scale"] = max(70, min(150, round((mw / 78.0) * 100)))

    s["btn_text_hex"] = _extract_hex(btn, "color", s["btn_text_hex"])
    if "border:" in chk:
        m_chk_b = re.search(r"border\s*:[^;}]*?(#[0-9A-Fa-f]{6})", chk)
        if m_chk_b:
            s["accent_hex"] = m_chk_b.group(1).upper()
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


def build_client_msgbox_css(c: dict[str, Any]) -> str:
    return (
        f"QMessageBox{{background:{c['msg_bg_hex']};color:{c['msg_text_hex']};border:1px solid {c['msg_border_hex']};}}"
        f"QLabel{{color:{c['msg_text_hex']};font-size:{c['msg_font_size']}px;}}"
        f"QPushButton{{background:{c['msg_btn_bg_hex']};color:{c['msg_btn_text_hex']};border:1px solid {c['msg_btn_hover_hex']};border-radius:{c['msg_btn_radius']}px;padding:6px 18px;font-weight:700;min-width:72px;}}"
        f"QPushButton:hover{{background:{c['msg_btn_hover_hex']};}}"
    )


def build_client_shutdown_css(c: dict[str, Any]) -> str:
    return (
        f"QDialog{{background-color:{c['sd_bg_hex']};border:1px solid {c['sd_border_hex']};border-radius:{c['sd_radius']}px;}}"
        f"QLabel{{color:{c['sd_text_hex']};font-size:{c['sd_font_size']}px;font-weight:500;font-family:'Segoe UI',Arial,sans-serif;}}"
        f"QProgressBar{{background-color:{c['sd_track_hex']};border:1px solid #2A3139;border-radius:4px;}}"
        f"QProgressBar::chunk{{background-color:{c['sd_chunk_hex']};border-radius:3px;}}"
    )


def build_powerdown_modal_css(s: dict[str, Any]) -> str:
    return (
        f"QDialog{{background-color:{s['dialog_bg_hex']};color:#FAFAFA;border:1px solid {s['border_hex']};border-radius:12px;}}"
        "QLabel{border:none;background:transparent;}"
        "QLabel#label,QLabel#label_2{color:#D4D4D8;font-size:12px;font-weight:500;margin-left:4px;margin-right:12px;}"
        f"QSpinBox{{background-color:{s['input_bg_hex']};color:#FAFAFA;border:1px solid {s['border_hex']};border-radius:7px;padding:2px 8px;font-size:13px;font-weight:600;min-width:54px;max-width:64px;min-height:30px;max-height:32px;}}"
        f"QSpinBox:focus{{border-color:{s['accent_hex']};background-color:#0C1013;}}"
        "QSpinBox::up-button,QSpinBox::down-button{width:0px;border:none;background:transparent;}"
        "QPushButton{background-color:#B91C1C;color:#FFFFFF;font-weight:600;font-size:12px;border:1px solid #EF4444;border-radius:7px;padding:6px 18px;min-width:92px;min-height:28px;}"
        "QPushButton:hover{background-color:#DC2626;border-color:#F87171;}"
        "QPushButton:disabled{background-color:#2D1619;color:#7F4449;border-color:#451A1A;}"
        f'QPushButton[text*="Cancel"]{{background-color:#1A1F24;color:#D4D4D8;border:1px solid {s["border_hex"]};font-weight:500;min-width:80px;}}'
        'QPushButton[text*="Cancel"]:hover{background-color:#242B33;border-color:#3F4754;color:#FAFAFA;}'
    )


def build_timed_lock_css(s: dict[str, Any]) -> str:
    return (
        f"QDialog{{background:{s['dialog_bg_hex']};color:#FAFAFA;}}"
        "QLabel{color:#FAFAFA;font-size:13px;}"
        f"QComboBox,QSpinBox{{background:{s['input_bg_hex']};color:#FAFAFA;border:1px solid {s['border_hex']};border-radius:6px;padding:6px 10px;font-size:13px;}}"
        f"QPushButton{{background:{s['accent_hex']};color:#090D07;border:1px solid #9EF83C;border-radius:6px;padding:7px 16px;font-weight:700;font-size:13px;}}"
        "QPushButton:hover{background:#8DF028;color:#090D07;}"
        f"QPushButton#btnCancel{{background:#1A1F24;color:#D4D4D8;border:1px solid {s['border_hex']};font-weight:600;}}"
        "QPushButton#btnCancel:hover{background:#242B33;color:#FAFAFA;}"
    )


def update_qss_document(qss: str, s: dict[str, Any]) -> str:
    m_tb = re.search(r"QToolBar\s*\{[\s\S]*?(?=QToolBar::separator:vertical\s*\{)", qss)
    if not m_tb:
        raise ValueError("Could not locate QToolBar block in custom_theme.qss")
    updated = qss[: m_tb.start()] + build_toolbar_rules(s) + "\n" + qss[m_tb.end() :]

    m_dlg = re.search(r"/\*\s*Universal Dark Modals[\s\S]*?(?=/\*\s*Screenshot Management Panel\s*\*/)", updated)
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
        shutil.copy2(LIVE_QSS, PAYLOAD_DIR / "custom_theme.qss")
        synced.append(str(PAYLOAD_DIR / "custom_theme.qss"))
    return synced


def save_client_config(c: dict[str, Any], include_payload: bool = True) -> list[str]:
    synced: list[str] = []
    cfg = {
        "title": c["lock_title"],
        "timerDuration": c["lock_timer_min"],
        "message": c["lock_message"],
        "timerEnabled": c["lock_timer_enabled"],
    }
    text = json.dumps(cfg, indent=2) + "\n"
    LIVE_CLIENT_CFG.write_text(text, encoding="utf-8")
    synced.append(str(LIVE_CLIENT_CFG))
    if include_payload and PAYLOAD_DIR.exists():
        (PAYLOAD_DIR / "client_config.json").write_text(text, encoding="utf-8")
        synced.append(str(PAYLOAD_DIR / "client_config.json"))
    return synced


def apply_plugin_dll_patches(s: dict[str, Any], c: dict[str, Any], include_payload: bool = True) -> list[str]:
    """Safely update client dialog CSS slots in textmessage.dll, powercontrol.dll, and screenlock.dll."""
    tm_msg = build_client_msgbox_css(c)
    sd_msg = build_client_shutdown_css(c)
    pd_main = build_powerdown_modal_css(s)
    pd_cnt = f"font-size: 12px; font-weight: 600; color: {s['highlight_hex']}; padding-bottom: 2px;"
    sl_dlg = build_timed_lock_css(s)

    tm_buf = bytearray(TEXTMESSAGE_DLL.read_bytes())
    _patch_dll_slot(tm_buf, 30912, "QMessageBox", tm_msg)

    pw_buf = bytearray(POWERCONTROL_DLL.read_bytes())
    _patch_dll_slot(pw_buf, 89264, "QDialog", sd_msg)
    _patch_dll_slot(pw_buf, 93224, "QDialog", pd_main)
    _patch_dll_slot(pw_buf, 96320, "font-size:", pd_cnt)

    sl_buf = bytearray(SCREENLOCK_DLL.read_bytes())
    _patch_dll_slot(sl_buf, 62304, "QDialog", sl_dlg)

    # Stop service & master briefly so DLL locks are released
    subprocess.run(
        [
            "powershell", "-NoProfile", "-Command",
            'Get-Process -Name "digiagent-master" -ErrorAction SilentlyContinue | Stop-Process -Force; Stop-Service -Name "DigiAgentService" -Force; Start-Sleep -Milliseconds 900; Get-Process | Where-Object { $_.ProcessName -match "^digiagent-" } | Stop-Process -Force -ErrorAction SilentlyContinue',
        ],
        check=False,
        creationflags=0x08000000,
    )

    TEXTMESSAGE_DLL.write_bytes(tm_buf)
    POWERCONTROL_DLL.write_bytes(pw_buf)
    SCREENLOCK_DLL.write_bytes(sl_buf)

    synced = [str(TEXTMESSAGE_DLL), str(POWERCONTROL_DLL), str(SCREENLOCK_DLL)]
    if include_payload and (PAYLOAD_DIR / "plugins").exists():
        shutil.copy2(TEXTMESSAGE_DLL, PAYLOAD_DIR / "plugins" / "textmessage.dll")
        shutil.copy2(POWERCONTROL_DLL, PAYLOAD_DIR / "plugins" / "powercontrol.dll")
        shutil.copy2(SCREENLOCK_DLL, PAYLOAD_DIR / "plugins" / "screenlock.dll")
        synced.append(str(PAYLOAD_DIR / "plugins"))

    subprocess.run(
        [
            "powershell", "-NoProfile", "-Command",
            'Start-Service -Name "DigiAgentService"; Start-Sleep -Seconds 2; Start-ScheduledTask -TaskName "LaunchSynapseCommand"',
        ],
        check=False,
        creationflags=0x08000000,
    )
    return synced


def read_agent_config() -> dict[str, Any]:
    cfg: dict[str, Any] = {
        "Service/HideTrayIcon": False,
        "Service/Autostart": True,
        "Service/FailedAuthenticationNotifications": True,
        "Service/RemoteConnectionNotifications": False,
        "Service/ClipboardSynchronizationDisabled": False,
        "Logging/LogLevel": 2,
        "auth_keys": [],
        "computer_count": 0,
        "location_name": "DIGIHUB",
    }
    if not DIGICLI_EXE.exists():
        return cfg
    try:
        res = subprocess.run([str(DIGICLI_EXE), "config", "list"], capture_output=True, text=True, timeout=4, creationflags=0x08000000)
        kv = {}
        for ln in res.stdout.splitlines():
            if "=" in ln:
                k, v = ln.split("=", 1)
                kv[k.strip()] = v.strip()
        for bk in (
            "Service/HideTrayIcon",
            "Service/Autostart",
            "Service/FailedAuthenticationNotifications",
            "Service/RemoteConnectionNotifications",
            "Service/ClipboardSynchronizationDisabled",
        ):
            if bk in kv:
                cfg[bk] = kv[bk].lower() == "true"
        if "Logging/LogLevel" in kv:
            cfg["Logging/LogLevel"] = _clamp_int(kv["Logging/LogLevel"], 0, 5, 2)
    except Exception:
        pass
    try:
        ak = subprocess.run([str(DIGICLI_EXE), "authkeys", "list"], capture_output=True, text=True, timeout=3, creationflags=0x08000000)
        cfg["auth_keys"] = [ln.strip() for ln in ak.stdout.splitlines() if ln.strip()]
    except Exception:
        pass
    try:
        no = subprocess.run([str(DIGICLI_EXE), "networkobjects", "list"], capture_output=True, text=True, timeout=4, creationflags=0x08000000)
        pcs = [ln for ln in no.stdout.splitlines() if "Computer " in ln]
        locs = [ln.split('"', 2)[1] for ln in no.stdout.splitlines() if ln.startswith("Location ") and '"' in ln]
        cfg["computer_count"] = len(pcs)
        if locs:
            cfg["location_name"] = locs[0]
    except Exception:
        pass
    return cfg


def check_runtime_status() -> dict[str, Any]:
    port_open = False
    try:
        with socket.create_connection(("127.0.0.1", 11410), timeout=0.4):
            port_open = True
    except OSError:
        port_open = False
    vnc_open = False
    try:
        with socket.create_connection(("127.0.0.1", 11100), timeout=0.35):
            vnc_open = True
    except OSError:
        vnc_open = False
    inst_ver = VERSION_TXT.read_text(encoding="utf-8").strip() if VERSION_TXT.exists() else "4.11.9.0"
    payload_ver = ""
    if PAYLOAD_VER_JSON.exists():
        try:
            payload_ver = json.loads(PAYLOAD_VER_JSON.read_text(encoding="utf-8")).get("version", "")
        except Exception:
            pass
    return {
        "synapse_running": port_open,
        "agent_service_up": vnc_open,
        "payload_reachable": PAYLOAD_DIR.exists(),
        "public_key_ok": PUB_KEY_FILE.exists(),
        "installed_version": inst_ver,
        "payload_version": payload_ver,
        "digiclient_exists": DIGICLIENT_EXE.exists(),
    }


def parse_input_payload(data: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    in_s = data.get("settings") or {}
    in_c = data.get("client") or {}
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
    client = {
        "lock_title": str(in_c.get("lock_title", DEFAULT_CLIENT["lock_title"])).strip()[:60] or "DIGIHUB LAB",
        "lock_message": str(in_c.get("lock_message", DEFAULT_CLIENT["lock_message"])).strip()[:240] or DEFAULT_CLIENT["lock_message"],
        "lock_timer_min": _clamp_int(in_c.get("lock_timer_min"), 1, 240, 15),
        "lock_timer_enabled": bool(in_c.get("lock_timer_enabled", False)),
        "msg_bg_hex": _normalize_hex(in_c.get("msg_bg_hex"), "#111518"),
        "msg_border_hex": _normalize_hex(in_c.get("msg_border_hex"), "#2A3139"),
        "msg_text_hex": _normalize_hex(in_c.get("msg_text_hex"), "#FAFAFA"),
        "msg_font_size": _clamp_int(in_c.get("msg_font_size"), 10, 22, 13),
        "msg_btn_bg_hex": _normalize_hex(in_c.get("msg_btn_bg_hex"), "#7CE01A"),
        "msg_btn_text_hex": _normalize_hex(in_c.get("msg_btn_text_hex"), "#090D07"),
        "msg_btn_hover_hex": _normalize_hex(in_c.get("msg_btn_hover_hex"), "#8DF028"),
        "msg_btn_radius": _clamp_int(in_c.get("msg_btn_radius"), 0, 16, 6),
        "sd_bg_hex": _normalize_hex(in_c.get("sd_bg_hex"), "#111518"),
        "sd_border_hex": _normalize_hex(in_c.get("sd_border_hex"), "#7F2D36"),
        "sd_text_hex": _normalize_hex(in_c.get("sd_text_hex"), "#FAFAFA"),
        "sd_font_size": _clamp_int(in_c.get("sd_font_size"), 10, 20, 13),
        "sd_track_hex": _normalize_hex(in_c.get("sd_track_hex"), "#181D22"),
        "sd_chunk_hex": _normalize_hex(in_c.get("sd_chunk_hex"), "#EF4444"),
        "sd_radius": _clamp_int(in_c.get("sd_radius"), 0, 18, 12),
    }
    return settings, client


@app.route("/")
def index():
    return render_template("studio.html")


@app.route("/api/state", methods=["GET"])
def api_state():
    settings, raw_qss = read_settings_from_qss()
    layout = read_layout()
    client = read_client_state()
    return jsonify(
        {
            "settings": settings,
            "client": client,
            "layout": layout,
            "features": FEATURES_META,
            "presets": PRESETS,
            "raw_qss": raw_qss,
            "status": check_runtime_status(),
            "agent": read_agent_config(),
        }
    )


@app.route("/api/apply", methods=["POST"])
def api_apply():
    data = request.get_json(force=True) or {}
    settings, client = parse_input_payload(data)
    in_layout = data.get("layout") or {}
    sync_payload = bool(data.get("sync_payload", True))
    restart_app = bool(data.get("restart_app", False))
    sync_plugins = bool(data.get("sync_plugins", False))

    old_layout = read_layout()
    new_order = [str(x) for x in in_layout.get("order", old_layout["order"])]
    new_hidden = [str(x) for x in in_layout.get("hidden", old_layout["hidden"])]
    layout_changed = (new_order != old_layout["order"]) or (new_hidden != old_layout["hidden"])

    if LIVE_LAYOUT.exists():
        shutil.copy2(LIVE_LAYOUT, DATA_DIR / "toolbar_layout.json.bak_studio")
    LIVE_LAYOUT.write_text(json.dumps({"order": new_order, "hidden": new_hidden}, indent=2) + "\n", encoding="utf-8")

    _, current_qss = read_settings_from_qss()
    new_qss = update_qss_document(current_qss, settings)
    synced_paths = sync_qss_everywhere(new_qss, include_payload=sync_payload)
    synced_paths.extend(save_client_config(client, include_payload=sync_payload))

    if sync_plugins:
        try:
            synced_paths.extend(apply_plugin_dll_patches(settings, client, include_payload=sync_payload))
            restart_app = False  # Already restarted by apply_plugin_dll_patches
        except Exception as exc:
            return jsonify({"ok": False, "error": f"Client DLL sync failed: {exc}"}), 400

    restarted = False
    if restart_app:
        subprocess.run(
            [
                "powershell", "-NoProfile", "-Command",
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
            "client": client,
            "layout_changed": layout_changed,
            "synced_paths": synced_paths,
            "restarted": restarted or sync_plugins,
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


@app.route("/api/agent/action", methods=["POST"])
def api_agent_action():
    data = request.get_json(force=True) or {}
    action = str(data.get("action", ""))
    if action == "launch_configurator":
        if not DIGICLIENT_EXE.exists():
            return jsonify({"ok": False, "error": "DigiClient.exe not found"}), 404
        subprocess.Popen([str(DIGICLIENT_EXE)], cwd=str(PROG_DIR), creationflags=0x00000008)
        return jsonify({"ok": True, "message": "Launched DigiAgent Configurator (Synapse Agent)"})
    if action == "restart_service":
        subprocess.run(
            ["powershell", "-NoProfile", "-Command", 'Restart-Service -Name "DigiAgentService" -Force'],
            check=False,
            creationflags=0x08000000,
        )
        return jsonify({"ok": True, "status": check_runtime_status(), "message": "DigiAgentService restarted"})
    if action == "restart_command":
        subprocess.run(
            [
                "powershell", "-NoProfile", "-Command",
                'Get-Process -Name "digiagent-master" -ErrorAction SilentlyContinue | Stop-Process -Force; Start-Sleep -Milliseconds 500; Start-ScheduledTask -TaskName "LaunchSynapseCommand"',
            ],
            check=False,
            creationflags=0x08000000,
        )
        return jsonify({"ok": True, "status": check_runtime_status(), "message": "Synapse Command restarted"})
    return jsonify({"ok": False, "error": f"Unknown action: {action}"}), 400


@app.route("/api/agent/config", methods=["POST"])
def api_agent_config():
    if not DIGICLI_EXE.exists():
        return jsonify({"ok": False, "error": "digiagent-cli.exe not found"}), 404
    data = request.get_json(force=True) or {}
    updates = {
        "Service/HideTrayIcon": "true" if data.get("Service/HideTrayIcon") else "false",
        "Service/Autostart": "true" if data.get("Service/Autostart", True) else "false",
        "Service/FailedAuthenticationNotifications": "true" if data.get("Service/FailedAuthenticationNotifications", True) else "false",
        "Service/RemoteConnectionNotifications": "true" if data.get("Service/RemoteConnectionNotifications") else "false",
        "Service/ClipboardSynchronizationDisabled": "true" if data.get("Service/ClipboardSynchronizationDisabled") else "false",
        "Logging/LogLevel": str(_clamp_int(data.get("Logging/LogLevel"), 0, 5, 2)),
    }
    for k, v in updates.items():
        subprocess.run([str(DIGICLI_EXE), "config", "set", k, v], capture_output=True, text=True, timeout=4, creationflags=0x08000000)
    return jsonify({"ok": True, "agent": read_agent_config(), "message": "Synapse Agent settings saved!"})


@app.route("/api/attendance", methods=["GET", "POST"])
def api_attendance():
    import csv
    from concurrent.futures import ThreadPoolExecutor
    from datetime import datetime

    if not DIGICLI_EXE.exists():
        return jsonify({"ok": False, "error": "digiagent-cli.exe not found"}), 404
    res = subprocess.run(
        [str(DIGICLI_EXE), "config", "get", "BuiltinDirectory/NetworkObjects"],
        capture_output=True, text=True, timeout=6, creationflags=0x08000000,
    )
    try:
        objs = json.loads(res.stdout or "[]")
    except Exception:
        objs = []

    hosts = [o for o in objs if o.get("Type") in (3, "Host") and o.get("HostAddress")]

    def _probe(h: dict[str, Any]) -> dict[str, Any]:
        ip = str(h.get("HostAddress", "")).strip()
        online = False
        try:
            with socket.create_connection((ip, 11100), timeout=0.6):
                online = True
        except OSError:
            pass
        return {
            "name": h.get("Name", ip),
            "ip": ip,
            "online": online,
        }

    with ThreadPoolExecutor(max_workers=24) as pool:
        results = list(pool.map(_probe, hosts))

    now = datetime.now()
    csv_path = DATA_DIR / f"attendance_{now:%Y-%m-%d}.csv"
    write_header = not csv_path.exists()
    with open(csv_path, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if write_header:
            w.writerow(["timestamp", "name", "ip", "status"])
        ts = now.strftime("%Y-%m-%d %H:%M:%S")
        for r in results:
            w.writerow([ts, r["name"], r["ip"], "Online" if r["online"] else "Offline"])

    online_count = sum(1 for r in results if r["online"])
    return jsonify({
        "ok": True,
        "total": len(results),
        "online": online_count,
        "offline": len(results) - online_count,
        "csv_path": str(csv_path),
        "hosts": results,
    })


@app.route("/api/blocker", methods=["GET", "POST"])
def api_blocker():
    policy_path = DATA_DIR / "blocker_policy.json"
    payload_policy = PAYLOAD_DIR / "blocker_policy.json"
    if request.method == "GET":
        if policy_path.exists():
            try:
                return jsonify({"ok": True, "policy": json.loads(policy_path.read_text(encoding="utf-8"))})
            except Exception:
                pass
        return jsonify({"ok": True, "policy": {"enabled": False, "blocked_domains": [], "blocked_apps": []}})

    data = request.get_json(force=True) or {}
    policy = {
        "enabled": bool(data.get("enabled", False)),
        "blocked_domains": [str(x).strip() for x in data.get("blocked_domains", []) if str(x).strip()],
        "blocked_apps": [str(x).strip() for x in data.get("blocked_apps", []) if str(x).strip()],
    }
    raw = json.dumps(policy, indent=2)
    policy_path.write_text(raw, encoding="utf-8")
    if PAYLOAD_DIR.exists():
        try:
            payload_policy.write_text(raw, encoding="utf-8")
        except Exception:
            pass
    return jsonify({"ok": True, "policy": policy, "message": "Blocker policy saved & synced to Payload"})


@app.route("/api/poll", methods=["POST"])
def api_poll():
    data = request.get_json(force=True) or {}
    question = str(data.get("question", "")).strip()
    options = [str(x).strip() for x in data.get("options", []) if str(x).strip()]
    if not question:
        return jsonify({"ok": False, "error": "Question is required"}), 400
    poll_path = DATA_DIR / "active_poll.json"
    poll = {"question": question, "options": options}
    poll_path.write_text(json.dumps(poll, indent=2), encoding="utf-8")
    return jsonify({"ok": True, "poll": poll, "message": "Poll saved for broadcast"})


@app.route("/api/fleet-health", methods=["GET"])
def api_fleet_health():
    payload_ok = PAYLOAD_DIR.exists()
    theme_synced = (PAYLOAD_DIR / "custom_theme.qss").exists() if payload_ok else False
    client_cfg_synced = (PAYLOAD_DIR / "client_config.json").exists() if payload_ok else False
    return jsonify({
        "ok": True,
        "runtime": check_runtime_status(),
        "payload_reachable": payload_ok,
        "theme_synced": theme_synced,
        "client_config_synced": client_cfg_synced,
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=APP_PORT, debug=False, threaded=True)
