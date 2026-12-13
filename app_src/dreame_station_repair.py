"""Standalone Dark-Slate GUI utility for Dreame Base Station Pairing & Diagnostics."""

from __future__ import annotations

import ctypes
import datetime
import json
import os
import pathlib
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, scrolledtext, simpledialog, ttk
from typing import Any

from dreame.protocol import DreameVacuumProtocol
from dreame.types import (
    DreameVacuumAutoEmptyStatus,
    DreameVacuumChargingStatus,
    DreameVacuumErrorCode,
    DreameVacuumProperty,
    DreameVacuumPropertyMapping,
    DreameVacuumSelfWashBaseStatus,
    DreameVacuumState,
    DreameVacuumStatus,
    DreameVacuumTaskStatus,
)

APP_TITLE = "Dreame Base Station Pairing & Diagnostic Tool"
APP_VERSION = "1.2.0"
APP_AUTHOR = "YHM"
APP_BRAND = APP_AUTHOR
DEFAULT_REGIONS = ["us", "eu", "cn", "ru", "sg", "de", "in", "tw", "kr", "au"]
SENSITIVE_KEYS = {"token", "key", "password", "auth_key", "masteruid"}

# Dark Slate color palette
BG_ROOT = "#0f172a"
BG_CARD = "#1e293b"
BG_TILE = "#131c2e"
BG_INPUT = "#0b1220"
BG_CONSOLE = "#020617"
BORDER_SUBTLE = "#334155"
BORDER_ACCENT = "#0284c7"

FG_PRIMARY = "#f8fafc"
FG_SECONDARY = "#94a3b8"
FG_MUTED = "#64748b"

ACCENT_PRIMARY = "#0284c7"
ACCENT_PRIMARY_HOVER = "#0369a1"
ACCENT_TEAL = "#0d9488"
ACCENT_TEAL_HOVER = "#0f766e"
ACCENT_BADGE_BG = "#162d47"
ACCENT_BADGE_FG = "#38bdf8"

BTN_SECONDARY_BG = "#283548"
BTN_SECONDARY_HOVER = "#37475e"
BTN_SUBTLE_BG = "#172033"
BTN_SUBTLE_HOVER = "#24314a"

COLOR_GREEN = "#22c55e"
COLOR_AMBER = "#f59e0b"
COLOR_RED = "#ef4444"
COLOR_INFO = "#38bdf8"

TARGET_PROPERTIES: list[DreameVacuumProperty] = [
    DreameVacuumProperty.STATE,
    DreameVacuumProperty.ERROR,
    DreameVacuumProperty.BATTERY_LEVEL,
    DreameVacuumProperty.CHARGING_STATUS,
    DreameVacuumProperty.STATUS,
    DreameVacuumProperty.TASK_STATUS,
    DreameVacuumProperty.FAULTS,
    DreameVacuumProperty.SELF_WASH_BASE_STATUS,
    DreameVacuumProperty.WARN_STATUS,
    DreameVacuumProperty.MOP_IN_STATION,
    DreameVacuumProperty.MOP_PAD_INSTALLED,
    DreameVacuumProperty.WATER_CHECK,
    DreameVacuumProperty.DRAINAGE_STATUS,
    DreameVacuumProperty.DOCK_CLEANING_STATUS,
    DreameVacuumProperty.AUTO_DUST_COLLECTING,
    DreameVacuumProperty.AUTO_EMPTY_STATUS,
    DreameVacuumProperty.CLEAN_WATER_TANK_STATUS,
    DreameVacuumProperty.DIRTY_WATER_TANK_STATUS,
    DreameVacuumProperty.DUST_BAG_STATUS,
    DreameVacuumProperty.DETERGENT_STATUS,
    DreameVacuumProperty.STATION_DRAINAGE_STATUS,
    DreameVacuumProperty.HOT_WATER_STATUS,
    DreameVacuumProperty.STATION_OTA_STATUS,
    DreameVacuumProperty.FACTORY_TEST_STATUS,
    DreameVacuumProperty.FACTORY_TEST_RESULT,
    DreameVacuumProperty.SELF_TEST_STATUS,
    DreameVacuumProperty.AUTO_PAIR,
    DreameVacuumProperty.VERSION,
    DreameVacuumProperty.MCU_VERSION,
]

WATCH_PROPERTIES: list[DreameVacuumProperty] = [
    DreameVacuumProperty.STATE,
    DreameVacuumProperty.ERROR,
    DreameVacuumProperty.CHARGING_STATUS,
    DreameVacuumProperty.STATUS,
    DreameVacuumProperty.TASK_STATUS,
    DreameVacuumProperty.FAULTS,
    DreameVacuumProperty.SELF_WASH_BASE_STATUS,
    DreameVacuumProperty.WARN_STATUS,
    DreameVacuumProperty.AUTO_EMPTY_STATUS,
    DreameVacuumProperty.MOP_IN_STATION,
    DreameVacuumProperty.DRAINAGE_STATUS,
    DreameVacuumProperty.DOCK_CLEANING_STATUS,
    DreameVacuumProperty.CLEAN_WATER_TANK_STATUS,
    DreameVacuumProperty.DIRTY_WATER_TANK_STATUS,
    DreameVacuumProperty.DUST_BAG_STATUS,
    DreameVacuumProperty.DETERGENT_STATUS,
    DreameVacuumProperty.STATION_DRAINAGE_STATUS,
    DreameVacuumProperty.STATION_OTA_STATUS,
    DreameVacuumProperty.SELF_TEST_STATUS,
    DreameVacuumProperty.AUTO_PAIR,
    DreameVacuumProperty.MCU_VERSION,
    DreameVacuumProperty.VERSION,
]

ENUM_DECODERS = {
    DreameVacuumProperty.STATE: DreameVacuumState,
    DreameVacuumProperty.ERROR: DreameVacuumErrorCode,
    DreameVacuumProperty.CHARGING_STATUS: DreameVacuumChargingStatus,
    DreameVacuumProperty.STATUS: DreameVacuumStatus,
    DreameVacuumProperty.TASK_STATUS: DreameVacuumTaskStatus,
    DreameVacuumProperty.SELF_WASH_BASE_STATUS: DreameVacuumSelfWashBaseStatus,
    DreameVacuumProperty.AUTO_EMPTY_STATUS: DreameVacuumAutoEmptyStatus,
}

# Station sensor telemetry mappings (label, color)
CLEAN_TANK_MAP = {
    0: ("OK", COLOR_GREEN),
    1: ("Low / Empty", COLOR_AMBER),
    2: ("Not Installed", COLOR_RED),
    3: ("Checking / Idle (3)", COLOR_AMBER),
}
DIRTY_TANK_MAP = {
    0: ("OK", COLOR_GREEN),
    1: ("Full", COLOR_AMBER),
    2: ("Not Installed", COLOR_RED),
}
DUST_BAG_MAP = {
    0: ("OK", COLOR_GREEN),
    1: ("Full", COLOR_AMBER),
    2: ("Not Installed", COLOR_RED),
}
DETERGENT_MAP = {
    0: ("OK", COLOR_GREEN),
    1: ("Low / Empty", COLOR_AMBER),
    2: ("Not Installed", COLOR_RED),
}

PROP_BY_KEY = {
    (DreameVacuumPropertyMapping[p]["siid"], DreameVacuumPropertyMapping[p]["piid"]): p
    for p in TARGET_PROPERTIES
    if p in DreameVacuumPropertyMapping
}


def get_app_dir() -> pathlib.Path:
    """Return writable folder next to the compiled executable or script."""
    if getattr(sys, "frozen", False):
        return pathlib.Path(sys.executable).resolve().parent
    return pathlib.Path(__file__).resolve().parent


def redact_sensitive(obj: Any) -> Any:
    """Recursively strip credentials/tokens before saving reports to disk."""
    if isinstance(obj, dict):
        return {
            k: ("<REDACTED>" if k.lower() in SENSITIVE_KEYS else redact_sensitive(v))
            for k, v in obj.items()
        }
    if isinstance(obj, list):
        return [redact_sensitive(v) for v in obj]
    return obj


def decode_value(prop: DreameVacuumProperty | None, val: Any) -> str:
    """Return a readable string for an MIoT property value."""
    if prop == DreameVacuumProperty.CLEAN_WATER_TANK_STATUS and isinstance(val, int):
        label = CLEAN_TANK_MAP.get(val, (f"UNKNOWN ({val})", FG_PRIMARY))[0]
        return f"{val} ({label})"
    if prop == DreameVacuumProperty.DIRTY_WATER_TANK_STATUS and isinstance(val, int):
        label = DIRTY_TANK_MAP.get(val, (f"UNKNOWN ({val})", FG_PRIMARY))[0]
        return f"{val} ({label})"
    if prop == DreameVacuumProperty.DUST_BAG_STATUS and isinstance(val, int):
        label = DUST_BAG_MAP.get(val, (f"UNKNOWN ({val})", FG_PRIMARY))[0]
        return f"{val} ({label})"
    if prop == DreameVacuumProperty.DETERGENT_STATUS and isinstance(val, int):
        label = DETERGENT_MAP.get(val, (f"UNKNOWN ({val})", FG_PRIMARY))[0]
        return f"{val} ({label})"

    enum_cls = ENUM_DECODERS.get(prop) if prop is not None else None
    if enum_cls is None or not isinstance(val, int):
        return repr(val)
    try:
        return f"{val} ({enum_cls(val).name})"
    except ValueError:
        return f"{val} (UNKNOWN)"


def parse_mcu_json(props: dict[str, dict[str, Any]]) -> dict[str, str]:
    """Parse fw_ver, mcu_ver, speech_ver, and station_ver universally across Dreame families."""
    result = {"fw_ver": "-", "mcu_ver": "-", "speech_ver": "-", "station_ver": "unknown"}
    mcu_has_station_key = False
    mcu_val = props.get("MCU_VERSION", {}).get("value")
    if isinstance(mcu_val, str) and mcu_val.strip():
        try:
            parsed = json.loads(mcu_val)
            if parsed.get("fw_ver"):
                result["fw_ver"] = str(parsed["fw_ver"])
            if parsed.get("mcu_ver"):
                result["mcu_ver"] = str(parsed["mcu_ver"])
            if parsed.get("speech_ver"):
                result["speech_ver"] = str(parsed["speech_ver"])
            for key in ("station_ver", "dock_ver", "base_ver"):
                if key in parsed:
                    mcu_has_station_key = True
                    st_ver = str(parsed.get(key) or "").strip()
                    result["station_ver"] = st_ver if st_ver else "blank"
                    break
        except Exception:
            pass

    ver_val = props.get("VERSION", {}).get("value")
    if isinstance(ver_val, str) and "," in ver_val:
        parts = [p.strip() for p in ver_val.split(",")]
        if len(parts) >= 4 and parts[3] and result["speech_ver"] == "-":
            result["speech_ver"] = parts[3]
        if result["station_ver"] in ("unknown", "blank") and len(parts) >= 3:
            slot3 = parts[2]
            if not slot3 or slot3.upper().startswith(("DSP", "SDK")):
                result["station_ver"] = "blank"
            else:
                result["station_ver"] = slot3
    elif isinstance(mcu_val, str) and mcu_val.strip() and not mcu_has_station_key and result["station_ver"] == "unknown":
        result["station_ver"] = "blank"

    return result


def is_station_unpaired(st_ver: str) -> bool:
    """Return True when station version indicates an unpaired or missing dock."""
    return st_ver in ("0.0.0", "blank", "", "unknown")


def extract_station_ver(props: dict[str, dict[str, Any]]) -> str:
    """Extract station firmware version string from MCU_VERSION or VERSION."""
    return parse_mcu_json(props)["station_ver"]


def poll_properties(
    protocol: DreameVacuumProtocol,
    props: list[DreameVacuumProperty],
    timeout: int = 8,
) -> dict[str, dict[str, Any]]:
    """Query MIoT properties in batches of 15 and return decoded mapping."""
    req = [
        {"did": str(p.value), **DreameVacuumPropertyMapping[p]}
        for p in props
        if p in DreameVacuumPropertyMapping
    ]
    out: dict[str, dict[str, Any]] = {}
    for i in range(0, len(req), 15):
        resp = protocol.get_properties(req[i : i + 15], timeout=timeout) or []
        for item in resp:
            key = (item.get("siid"), item.get("piid"))
            prop = PROP_BY_KEY.get(key)
            name = prop.name if prop is not None else f"{key[0]}.{key[1]}"
            code = item.get("code")
            val = item.get("value")
            if prop == DreameVacuumProperty.STATION_OTA_STATUS and code == -1:
                decoded = "N/A (code=-1)"
            elif code == 0:
                decoded = decode_value(prop, val)
            else:
                decoded = f"code={code}, val={val}"
            out[name] = {
                "siid": key[0],
                "piid": key[1],
                "code": code,
                "value": val,
                "decoded": decoded,
            }
    return out


class HoverTooltip:
    """Lightweight dark-slate hover tooltip for Tkinter widgets."""

    def __init__(self, widget: tk.Widget, text: str) -> None:
        self.widget = widget
        self.text = text
        self.tip: tk.Toplevel | None = None
        widget.bind("<Enter>", self._show, add="+")
        widget.bind("<Leave>", self._hide, add="+")

    def _show(self, _event: Any = None) -> None:
        if self.tip is not None or not self.text:
            return
        x = self.widget.winfo_rootx() + 16
        y = self.widget.winfo_rooty() + self.widget.winfo_height() + 6
        tip = tk.Toplevel(self.widget)
        tip.wm_overrideredirect(True)
        tip.wm_geometry(f"+{x}+{y}")
        tip.configure(bg=BORDER_ACCENT)
        lbl = tk.Label(
            tip,
            text=self.text,
            bg=BG_CARD,
            fg=FG_PRIMARY,
            font=("Segoe UI", 9),
            justify=tk.LEFT,
            wraplength=320,
            padx=8,
            pady=5,
        )
        lbl.pack(padx=1, pady=1)
        self.tip = tip

    def _hide(self, _event: Any = None) -> None:
        if self.tip is not None:
            self.tip.destroy()
            self.tip = None


class DreameStationRepairApp:
    """Dark-Slate Tkinter application for Dreame base station pairing and diagnostics."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title(f"{APP_TITLE} v{APP_VERSION} — By {APP_BRAND}")
        self.root.geometry("1040x840")
        self.root.minsize(900, 720)
        self.root.configure(bg=BG_ROOT)

        self.ui_queue: queue.Queue[tuple[str, Any]] = queue.Queue()
        self.stop_watch_event = threading.Event()
        self.protocol: DreameVacuumProtocol | None = None
        self.devices: list[dict[str, Any]] = []
        self.selected_device: dict[str, Any] | None = None
        self.mqtt_connected = False
        self.mqtt_events: list[dict[str, Any]] = []
        self.last_report: dict[str, Any] = {}
        self.last_ota_report: dict[str, Any] | None = None
        self.busy = False

        self.email_var = tk.StringVar()
        self.password_var = tk.StringVar()
        self.show_pw_var = tk.BooleanVar(value=False)
        self.region_var = tk.StringVar(value="us")
        self.device_var = tk.StringVar()

        # Summary card variables
        self.station_ver_var = tk.StringVar(value="Not queried")
        self.auto_pair_var = tk.StringVar(value="-")
        self.charging_var = tk.StringVar(value="-")
        self.state_var = tk.StringVar(value="-")
        self.base_status_var = tk.StringVar(value="-")
        self.warn_err_var = tk.StringVar(value="-")

        # siid=27 Tank / Sensor / OTA card variables
        self.clean_tank_var = tk.StringVar(value="-")
        self.dirty_tank_var = tk.StringVar(value="-")
        self.dust_bag_var = tk.StringVar(value="-")
        self.detergent_var = tk.StringVar(value="-")
        self.station_ota_var = tk.StringVar(value="-")
        self.clean_tank_hint_var = tk.StringVar(value="")

        self.action_buttons: list[tk.Button] = []
        self.metric_labels: dict[str, tk.Label] = {}
        self._configure_styles()
        self._build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(100, self._drain_ui_queue)

    def _configure_styles(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(
            "Dark.TCombobox",
            fieldbackground=BG_INPUT,
            background=BTN_SECONDARY_BG,
            foreground=FG_PRIMARY,
            arrowcolor=FG_PRIMARY,
            bordercolor=BORDER_SUBTLE,
            lightcolor=BORDER_SUBTLE,
            darkcolor=BORDER_SUBTLE,
            padding=4,
        )
        style.map(
            "Dark.TCombobox",
            fieldbackground=[("readonly", BG_INPUT)],
            foreground=[("readonly", FG_PRIMARY)],
            selectbackground=[("readonly", BG_INPUT)],
            selectforeground=[("readonly", FG_PRIMARY)],
        )
        self.root.option_add("*TCombobox*Listbox.background", BG_CARD)
        self.root.option_add("*TCombobox*Listbox.foreground", FG_PRIMARY)
        self.root.option_add("*TCombobox*Listbox.selectBackground", ACCENT_PRIMARY)
        self.root.option_add("*TCombobox*Listbox.selectForeground", FG_PRIMARY)
        self.root.option_add("*TCombobox*Listbox.font", ("Segoe UI", 9))

    def _make_card(self, parent: tk.Widget, title: str | None = None, pad: tuple[int, int] = (12, 10)) -> tk.Frame:
        outer_border = tk.Frame(parent, bg=BORDER_SUBTLE, bd=0)
        inner = tk.Frame(outer_border, bg=BG_CARD, padx=pad[0], pady=pad[1])
        inner.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)
        if title:
            tk.Label(
                inner,
                text=title,
                bg=BG_CARD,
                fg=ACCENT_BADGE_FG,
                font=("Segoe UI", 10, "bold"),
            ).pack(anchor=tk.W, pady=(0, 6))
        return inner

    def _make_button(
        self,
        parent: tk.Widget,
        text: str,
        command: Any,
        variant: str = "secondary",
        state: str = tk.NORMAL,
    ) -> tk.Button:
        if variant == "primary":
            bg, hover, fg, font = ACCENT_PRIMARY, ACCENT_PRIMARY_HOVER, FG_PRIMARY, ("Segoe UI", 10, "bold")
        elif variant == "teal":
            bg, hover, fg, font = ACCENT_TEAL, ACCENT_TEAL_HOVER, FG_PRIMARY, ("Segoe UI", 10, "bold")
        elif variant == "subtle":
            bg, hover, fg, font = BTN_SUBTLE_BG, BTN_SUBTLE_HOVER, FG_SECONDARY, ("Segoe UI", 9)
        else:
            bg, hover, fg, font = BTN_SECONDARY_BG, BTN_SECONDARY_HOVER, FG_PRIMARY, ("Segoe UI", 9, "bold")

        btn = tk.Button(
            parent,
            text=text,
            command=command,
            bg=bg,
            fg=fg,
            activebackground=hover,
            activeforeground=FG_PRIMARY,
            disabledforeground=FG_MUTED,
            relief=tk.FLAT,
            bd=0,
            padx=12,
            pady=7,
            font=font,
            cursor="hand2",
            state=state,
        )
        btn._base_bg = bg  # type: ignore[attr-defined]
        btn._hover_bg = hover  # type: ignore[attr-defined]

        def on_enter(_e: Any) -> None:
            if btn["state"] != tk.DISABLED:
                btn.configure(bg=hover)

        def on_leave(_e: Any) -> None:
            btn.configure(bg=bg)

        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)
        return btn

    def _build_ui(self) -> None:
        outer = tk.Frame(self.root, bg=BG_ROOT, padx=14, pady=12)
        outer.pack(fill=tk.BOTH, expand=True)

        # Header attribution banner
        header = tk.Frame(outer, bg=BG_ROOT)
        header.pack(fill=tk.X, pady=(0, 10))
        tk.Label(
            header,
            text=f"{APP_TITLE} v{APP_VERSION}",
            bg=BG_ROOT,
            fg=FG_PRIMARY,
            font=("Segoe UI", 13, "bold"),
        ).pack(side=tk.LEFT)

        badge_border = tk.Frame(header, bg=BORDER_ACCENT, bd=0)
        badge_border.pack(side=tk.RIGHT)
        tk.Label(
            badge_border,
            text=f"By {APP_AUTHOR}",
            bg=ACCENT_BADGE_BG,
            fg=ACCENT_BADGE_FG,
            font=("Segoe UI", 10, "bold"),
            padx=10,
            pady=4,
        ).pack(padx=1, pady=1)

        # 1. Account & Device Card
        acc_card = self._make_card(outer, "1. Dreamehome Account & Robot")
        acc_card.master.pack(fill=tk.X, pady=(0, 8))

        acc_grid = tk.Frame(acc_card, bg=BG_CARD)
        acc_grid.pack(fill=tk.X)

        tk.Label(acc_grid, text="Email / Phone:", bg=BG_CARD, fg=FG_SECONDARY, font=("Segoe UI", 9)).grid(
            row=0, column=0, sticky=tk.W, padx=(0, 6), pady=4
        )
        tk.Entry(
            acc_grid,
            textvariable=self.email_var,
            bg=BG_INPUT,
            fg=FG_PRIMARY,
            insertbackground=FG_PRIMARY,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=BORDER_SUBTLE,
            highlightcolor=ACCENT_PRIMARY,
            font=("Segoe UI", 10),
            width=26,
        ).grid(row=0, column=1, sticky=tk.EW, padx=(0, 12), pady=4, ipady=4)

        tk.Label(acc_grid, text="Password:", bg=BG_CARD, fg=FG_SECONDARY, font=("Segoe UI", 9)).grid(
            row=0, column=2, sticky=tk.W, padx=(0, 6), pady=4
        )
        self.pw_entry = tk.Entry(
            acc_grid,
            textvariable=self.password_var,
            show="*",
            bg=BG_INPUT,
            fg=FG_PRIMARY,
            insertbackground=FG_PRIMARY,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=BORDER_SUBTLE,
            highlightcolor=ACCENT_PRIMARY,
            font=("Segoe UI", 10),
            width=20,
        )
        self.pw_entry.grid(row=0, column=3, sticky=tk.EW, padx=(0, 6), pady=4, ipady=4)

        tk.Checkbutton(
            acc_grid,
            text="Show",
            variable=self.show_pw_var,
            command=self._toggle_pw,
            bg=BG_CARD,
            fg=FG_SECONDARY,
            activebackground=BG_CARD,
            activeforeground=FG_PRIMARY,
            selectcolor=BG_INPUT,
            font=("Segoe UI", 9),
        ).grid(row=0, column=4, sticky=tk.W, padx=(0, 12), pady=4)

        tk.Label(acc_grid, text="Region:", bg=BG_CARD, fg=FG_SECONDARY, font=("Segoe UI", 9)).grid(
            row=0, column=5, sticky=tk.W, padx=(0, 6), pady=4
        )
        ttk.Combobox(
            acc_grid,
            textvariable=self.region_var,
            values=DEFAULT_REGIONS,
            style="Dark.TCombobox",
            width=7,
        ).grid(row=0, column=6, sticky=tk.W, padx=(0, 12), pady=4)

        self.connect_btn = self._make_button(acc_grid, "Connect & Load Devices", self._start_connect, variant="primary")
        self.connect_btn.grid(row=0, column=7, sticky=tk.E, pady=4)

        tk.Label(acc_grid, text="Robot:", bg=BG_CARD, fg=FG_SECONDARY, font=("Segoe UI", 9)).grid(
            row=1, column=0, sticky=tk.W, padx=(0, 6), pady=4
        )
        self.device_combo = ttk.Combobox(acc_grid, textvariable=self.device_var, state="readonly", style="Dark.TCombobox")
        self.device_combo.grid(row=1, column=1, columnspan=6, sticky=tk.EW, padx=(0, 12), pady=4)
        self.device_combo.bind("<<ComboboxSelected>>", self._on_device_selected)

        self.refresh_btn = self._make_button(acc_grid, "Refresh Status", self._start_refresh, variant="secondary", state=tk.DISABLED)
        self.refresh_btn.grid(row=1, column=7, sticky=tk.EW, pady=4)
        self.action_buttons.append(self.refresh_btn)

        acc_grid.columnconfigure(1, weight=2)
        acc_grid.columnconfigure(3, weight=1)

        # Checklist Banner (wrapped cleanly so nothing clips)
        guide_card = self._make_card(outer, "Before Pairing or Resetting Base Station Link (L20 / L40 / X40 / X30 / L10s Families)", pad=(12, 8))
        guide_card.master.pack(fill=tk.X, pady=(0, 8))

        guide_text = (
            "1. Unplug the base station for 60s, plug it back in, and put it in pairing mode (e.g. hold Leave/Dock + tap Start/Pause 5x until LEDs flash white).\n"
            "2. Place a compatible same-family robot onto the base station charging pins (Charging = CHARGING).\n"
            "3. Click 'Reset Pairing & Re-Pair' (clears old pairing state 99.28=0 + resets controller + pairs) or 'Fix 0.0.0 Pairing'. Phone app open is optional."
        )
        self.guide_lbl = tk.Label(
            guide_card,
            text=guide_text,
            bg=BG_CARD,
            fg=FG_PRIMARY,
            font=("Segoe UI", 9),
            justify=tk.LEFT,
            anchor=tk.W,
            wraplength=920,
        )
        self.guide_lbl.pack(fill=tk.X, anchor=tk.W)
        guide_card.bind("<Configure>", lambda e: self.guide_lbl.configure(wraplength=max(320, e.width - 28)))

        # 2. Live Robot & Station Telemetry Cards
        tele_card = self._make_card(outer, "2. Live Robot & Base Station Telemetry")
        tele_card.master.pack(fill=tk.X, pady=(0, 8))

        core_grid = tk.Frame(tele_card, bg=BG_CARD)
        core_grid.pack(fill=tk.X, pady=(0, 6))
        self._add_metric_tile(core_grid, 0, 0, "Station Version (99.31)", self.station_ver_var, "station_ver")
        self._add_metric_tile(core_grid, 0, 1, "AUTO_PAIR (99.28)", self.auto_pair_var, "auto_pair")
        self._add_metric_tile(core_grid, 0, 2, "Charging (3.2)", self.charging_var, "charging")
        self._add_metric_tile(core_grid, 1, 0, "Robot State (2.1)", self.state_var, "state")
        self._add_metric_tile(core_grid, 1, 1, "Wash Base (4.25)", self.base_status_var, "base_status")
        self._add_metric_tile(core_grid, 1, 2, "Error / Warn", self.warn_err_var, "warn_err")
        for col in range(3):
            core_grid.columnconfigure(col, weight=1, uniform="core")

        sensor_grid = tk.Frame(tele_card, bg=BG_CARD)
        sensor_grid.pack(fill=tk.X)
        clean_tile = self._add_metric_tile(
            sensor_grid,
            0,
            0,
            "Clean Water Tank (27.1)",
            self.clean_tank_var,
            "clean_tank",
            hint_var=self.clean_tank_hint_var,
        )
        HoverTooltip(
            clean_tile,
            "Clean Water Tank (27.1):\n"
            "0 = OK | 1 = Low / Empty | 2 = Not Installed | 3 = Checking (Idle or Unpaired)\n"
            "Note: Many Dreame models report 3 while idle on standby and update to 0 during Wash Mop. If wash fails, lift & shake tank to free float.",
        )
        self._add_metric_tile(sensor_grid, 0, 1, "Dirty Water Tank (27.2)", self.dirty_tank_var, "dirty_tank")
        self._add_metric_tile(sensor_grid, 0, 2, "Dust Bag (27.3)", self.dust_bag_var, "dust_bag")
        self._add_metric_tile(sensor_grid, 0, 3, "Detergent Bottle (27.4)", self.detergent_var, "detergent")
        self._add_metric_tile(sensor_grid, 0, 4, "Station OTA (27.30)", self.station_ota_var, "station_ota")
        for col in range(5):
            sensor_grid.columnconfigure(col, weight=1, uniform="sensor")

        # 3. Actions & Diagnostics
        act_card = self._make_card(outer, "3. Actions & Diagnostics")
        act_card.master.pack(fill=tk.X, pady=(0, 8))

        top_act = tk.Frame(act_card, bg=BG_CARD)
        top_act.pack(fill=tk.X, pady=(0, 6))

        reset_pair_btn = self._make_button(
            top_act,
            "Reset Pairing & Re-Pair (0 -> Reset -> 1)",
            self._start_reset_and_repair,
            variant="teal",
            state=tk.DISABLED,
        )
        reset_pair_btn.grid(row=0, column=0, sticky=tk.EW, padx=(3, 4))
        self.action_buttons.append(reset_pair_btn)

        primary_btn = self._make_button(
            top_act,
            "Fix 0.0.0 Pairing (AUTO_PAIR = 1)",
            self._start_fix_pairing,
            variant="primary",
            state=tk.DISABLED,
        )
        primary_btn.grid(row=0, column=1, sticky=tk.EW, padx=(4, 3))
        self.action_buttons.append(primary_btn)
        top_act.columnconfigure(0, weight=1, uniform="topact")
        top_act.columnconfigure(1, weight=1, uniform="topact")

        act_grid = tk.Frame(act_card, bg=BG_CARD)
        act_grid.pack(fill=tk.X)

        sec_specs = [
            ("Base Station Self-Repair (99.8)", self._start_self_repair),
            ("Check Firmware / Station OTA", self._start_check_ota),
            ("Test Wash Mop (4.4)", self._start_wash_mop),
            ("Test Auto-Empty (15.1)", self._start_auto_empty),
            ("Stop Drying & Clear Warn", self._start_stop_and_clear),
            ("Watch Live (30s)", self._start_watch_only),
        ]
        for idx, (label, cmd) in enumerate(sec_specs):
            btn = self._make_button(act_grid, label, cmd, variant="secondary", state=tk.DISABLED)
            btn.grid(row=1 + idx // 3, column=idx % 3, sticky=tk.EW, padx=3, pady=3)
            self.action_buttons.append(btn)

        self.stop_btn = self._make_button(act_grid, "Stop Watch", self._request_stop_watch, variant="subtle", state=tk.DISABLED)
        self.stop_btn.grid(row=3, column=0, sticky=tk.EW, padx=3, pady=(6, 0))

        self.save_btn = self._make_button(act_grid, "Save Redacted Report", self._save_report, variant="subtle")
        self.save_btn.grid(row=3, column=1, sticky=tk.EW, padx=3, pady=(6, 0))

        self.clear_btn = self._make_button(
            act_grid,
            "Clear Log",
            lambda: self.log_box.delete("1.0", tk.END),
            variant="subtle",
        )
        self.clear_btn.grid(row=3, column=2, sticky=tk.EW, padx=3, pady=(6, 0))

        for col in range(3):
            act_grid.columnconfigure(col, weight=1)

        # 4. Dark Monospace Live Console Log
        log_card = self._make_card(outer, "Live Output Log (passwords and tokens are never saved)", pad=(10, 8))
        log_card.master.pack(fill=tk.BOTH, expand=True)

        self.log_box = scrolledtext.ScrolledText(
            log_card,
            wrap=tk.WORD,
            font=("Consolas", 10),
            bg=BG_CONSOLE,
            fg="#e2e8f0",
            insertbackground=FG_PRIMARY,
            selectbackground=ACCENT_PRIMARY,
            selectforeground=FG_PRIMARY,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=BORDER_SUBTLE,
            padx=8,
            pady=6,
            height=13,
        )
        self.log_box.pack(fill=tk.BOTH, expand=True)
        self.log_box.insert(tk.END, f"{APP_TITLE} v{APP_VERSION} — By {APP_BRAND}\n")

        # Footer attribution bar
        footer = tk.Frame(outer, bg=BG_ROOT)
        footer.pack(fill=tk.X, pady=(6, 0))
        tk.Label(
            footer,
            text=f"Created by {APP_AUTHOR}",
            bg=BG_ROOT,
            fg=ACCENT_BADGE_FG,
            font=("Segoe UI", 9, "bold"),
        ).pack(side=tk.RIGHT)

    def _add_metric_tile(
        self,
        parent: tk.Frame,
        row: int,
        col: int,
        title: str,
        var: tk.StringVar,
        key: str,
        hint_var: tk.StringVar | None = None,
    ) -> tk.Frame:
        border = tk.Frame(parent, bg=BORDER_SUBTLE, bd=0)
        border.grid(row=row, column=col, sticky=tk.NSEW, padx=3, pady=3)
        tile = tk.Frame(border, bg=BG_TILE, padx=8, pady=5)
        tile.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)

        tk.Label(tile, text=title, bg=BG_TILE, fg=FG_SECONDARY, font=("Segoe UI", 8)).pack(anchor=tk.W)
        val_lbl = tk.Label(tile, textvariable=var, bg=BG_TILE, fg=FG_PRIMARY, font=("Segoe UI", 10, "bold"))
        val_lbl.pack(anchor=tk.W, pady=(1, 0))
        self.metric_labels[key] = val_lbl
        if hint_var is not None:
            tk.Label(tile, textvariable=hint_var, bg=BG_TILE, fg=COLOR_AMBER, font=("Segoe UI", 8)).pack(anchor=tk.W)
        return tile

    def _toggle_pw(self) -> None:
        self.pw_entry.configure(show="" if self.show_pw_var.get() else "*")

    def _log(self, msg: str) -> None:
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        self.ui_queue.put(("log", f"[{ts}] {msg}"))

    def _set_busy(self, busy: bool, watching: bool = False) -> None:
        self.ui_queue.put(("busy", (busy, watching)))

    def _update_metrics_from_snap(self, snap: dict[str, dict[str, Any]]) -> None:
        self.ui_queue.put(("metrics", snap))

    def _ask_main_thread(self, kind: str, payload: Any) -> Any:
        done = threading.Event()
        box: dict[str, Any] = {"result": None}
        self.ui_queue.put(("prompt", (kind, payload, done, box)))
        done.wait()
        return box["result"]

    def _drain_ui_queue(self) -> None:
        while True:
            try:
                kind, payload = self.ui_queue.get_nowait()
            except queue.Empty:
                break

            if kind == "log":
                self.log_box.insert(tk.END, payload + "\n")
                self.log_box.see(tk.END)
            elif kind == "busy":
                busy, watching = payload
                self.busy = busy
                self.connect_btn.configure(state=tk.DISABLED if busy else tk.NORMAL)
                has_dev = self.selected_device is not None and self.protocol is not None
                for btn in self.action_buttons:
                    btn.configure(state=tk.NORMAL if (has_dev and not busy) else tk.DISABLED)
                self.stop_btn.configure(state=tk.NORMAL if (busy and watching) else tk.DISABLED)
            elif kind == "devices":
                labels = [
                    f"{d.get('customName') or d.get('name') or 'Robot'} | {d.get('model')} | DID:{d.get('did')} | FW:{d.get('ver')}"
                    for d in payload
                ]
                self.device_combo["values"] = labels
                if labels:
                    self.device_combo.current(0)
                    self._bind_device(0)
            elif kind == "metrics":
                self._apply_metrics(payload)
            elif kind == "prompt":
                p_kind, p_data, done_ev, box = payload
                try:
                    if p_kind == "yesno":
                        box["result"] = messagebox.askyesno(p_data["title"], p_data["message"], parent=self.root)
                    elif p_kind == "string":
                        box["result"] = simpledialog.askstring(p_data["title"], p_data["message"], parent=self.root)
                    elif p_kind == "captcha":
                        box["result"] = self._show_captcha_prompt(p_data)
                finally:
                    done_ev.set()

        self.root.after(100, self._drain_ui_queue)

    def _show_captcha_prompt(self, img_bytes: bytes) -> str | None:
        captcha_path = get_app_dir() / "captcha.png"
        try:
            captcha_path.write_bytes(img_bytes)
        except Exception:
            pass

        dlg = tk.Toplevel(self.root)
        dlg.title("Dreamehome Captcha Required")
        dlg.configure(bg=BG_CARD)
        dlg.transient(self.root)
        dlg.grab_set()
        dlg.resizable(False, False)

        tk.Label(dlg, text="Enter the characters shown in the captcha:", bg=BG_CARD, fg=FG_PRIMARY, font=("Segoe UI", 10)).pack(
            padx=14, pady=(12, 6)
        )
        try:
            photo_ref = tk.PhotoImage(data=img_bytes)
            img_lbl = tk.Label(dlg, image=photo_ref, bg=BG_CARD)
            img_lbl.image = photo_ref  # type: ignore[attr-defined]
            img_lbl.pack(padx=14, pady=4)
        except Exception:
            tk.Label(dlg, text=f"Captcha saved to:\n{captcha_path}", bg=BG_CARD, fg=FG_SECONDARY).pack(padx=14, pady=4)
            try:
                os.startfile(str(captcha_path))
            except Exception:
                pass

        code_var = tk.StringVar()
        entry = tk.Entry(
            dlg,
            textvariable=code_var,
            width=22,
            bg=BG_INPUT,
            fg=FG_PRIMARY,
            insertbackground=FG_PRIMARY,
            relief=tk.FLAT,
            highlightthickness=1,
            highlightbackground=BORDER_SUBTLE,
        )
        entry.pack(padx=14, pady=8, ipady=4)
        entry.focus_set()

        res_box: dict[str, str | None] = {"val": None}

        def submit(_event: Any = None) -> None:
            res_box["val"] = code_var.get().strip()
            dlg.destroy()

        entry.bind("<Return>", submit)
        self._make_button(dlg, "Submit", submit, variant="primary").pack(pady=(0, 12))
        self.root.wait_window(dlg)
        return res_box["val"]

    def _set_sensor_tile(
        self,
        snap: dict[str, dict[str, Any]],
        prop_name: str,
        var: tk.StringVar,
        lbl_key: str,
        mapping: dict[int, tuple[str, str]],
    ) -> int | None:
        item = snap.get(prop_name, {})
        code = item.get("code")
        val = item.get("value")
        lbl = self.metric_labels[lbl_key]
        if code != 0 or not isinstance(val, int):
            var.set("N/A" if code == -1 else str(item.get("decoded", "-")))
            lbl.configure(fg=FG_SECONDARY)
            return None
        text, color = mapping.get(val, (f"Code {val}", FG_PRIMARY))
        var.set(text if f"({val})" in text else f"{text} ({val})")
        lbl.configure(fg=color)
        return val

    def _apply_metrics(self, snap: dict[str, dict[str, Any]]) -> None:
        st_ver = extract_station_ver(snap)
        unpaired = is_station_unpaired(st_ver)
        if st_ver == "0.0.0":
            self.station_ver_var.set("0.0.0 (UNPAIRED)")
            self.metric_labels["station_ver"].configure(fg=COLOR_RED)
        elif st_ver == "blank":
            self.station_ver_var.set("Blank / Missing (UNPAIRED)")
            self.metric_labels["station_ver"].configure(fg=COLOR_RED)
        elif st_ver != "unknown":
            self.station_ver_var.set(f"{st_ver} (PAIRED)")
            self.metric_labels["station_ver"].configure(fg=COLOR_GREEN)
        else:
            self.station_ver_var.set("Unknown")
            self.metric_labels["station_ver"].configure(fg=FG_SECONDARY)

        ap_val = snap.get("AUTO_PAIR", {}).get("value")
        self.auto_pair_var.set(str(snap.get("AUTO_PAIR", {}).get("decoded", "-")))
        self.metric_labels["auto_pair"].configure(fg=COLOR_GREEN if ap_val in (1, 2) and not unpaired else FG_PRIMARY)

        chg_val = snap.get("CHARGING_STATUS", {}).get("value")
        self.charging_var.set(str(snap.get("CHARGING_STATUS", {}).get("decoded", "-")))
        self.metric_labels["charging"].configure(fg=COLOR_GREEN if chg_val == 1 else COLOR_AMBER)

        self.state_var.set(str(snap.get("STATE", {}).get("decoded", "-")))
        self.base_status_var.set(str(snap.get("SELF_WASH_BASE_STATUS", {}).get("decoded", "-")))

        err_item = snap.get("ERROR", {})
        warn_item = snap.get("WARN_STATUS", {})
        err_s = err_item.get("decoded", "-")
        warn_s = warn_item.get("decoded", "-")
        self.warn_err_var.set(f"{err_s} | Warn: {warn_s}")
        has_err = (err_item.get("value") not in (None, 0)) or (warn_item.get("value") not in (None, 0))
        self.metric_labels["warn_err"].configure(fg=COLOR_AMBER if has_err else COLOR_GREEN)

        # siid=27 sensors
        clean_val = self._set_sensor_tile(snap, "CLEAN_WATER_TANK_STATUS", self.clean_tank_var, "clean_tank", CLEAN_TANK_MAP)
        if clean_val == 3:
            if unpaired:
                self.clean_tank_var.set("Unpaired / Checking (3)")
                self.metric_labels["clean_tank"].configure(fg=COLOR_RED)
                self.clean_tank_hint_var.set("Pair dock first (or shake float)")
            else:
                self.clean_tank_var.set("Checking / Idle (3)")
                self.metric_labels["clean_tank"].configure(fg=COLOR_AMBER)
                self.clean_tank_hint_var.set("Normal on standby; updates on wash")
        else:
            self.clean_tank_hint_var.set("")
        self._set_sensor_tile(snap, "DIRTY_WATER_TANK_STATUS", self.dirty_tank_var, "dirty_tank", DIRTY_TANK_MAP)
        self._set_sensor_tile(snap, "DUST_BAG_STATUS", self.dust_bag_var, "dust_bag", DUST_BAG_MAP)
        self._set_sensor_tile(snap, "DETERGENT_STATUS", self.detergent_var, "detergent", DETERGENT_MAP)

        ota_item = snap.get("STATION_OTA_STATUS", {})
        if ota_item.get("code") == -1 or ota_item.get("value") is None:
            self.station_ota_var.set("N/A (Unsupported)")
            self.metric_labels["station_ota"].configure(fg=FG_SECONDARY)
        else:
            self.station_ota_var.set(str(ota_item.get("decoded", "-")))
            self.metric_labels["station_ota"].configure(fg=COLOR_INFO)

    def _bind_device(self, idx: int) -> None:
        if idx < 0 or idx >= len(self.devices) or self.protocol is None:
            return
        dev = self.devices[idx]
        self.selected_device = dev
        self.protocol.cloud._did = str(dev["did"])
        self.protocol.cloud._model = dev.get("model")
        self.mqtt_connected = False
        self._log(f"Selected device: did={dev.get('did')}, model={dev.get('model')}, fw={dev.get('ver')}")

    def _on_device_selected(self, _event: Any) -> None:
        self._bind_device(self.device_combo.current())
        self._start_refresh()

    def _run_worker(self, fn: Any, watching: bool = False) -> None:
        if self.busy:
            return
        self.stop_watch_event.clear()
        self._set_busy(True, watching=watching)

        def target() -> None:
            try:
                fn()
            except Exception as ex:
                self._log(f"ERROR: {ex}")
            finally:
                self._set_busy(False, watching=False)

        threading.Thread(target=target, daemon=True).start()

    def _start_connect(self) -> None:
        email = self.email_var.get().strip()
        pw = self.password_var.get()
        region = (self.region_var.get().strip() or "us").lower()
        if not email or not pw:
            messagebox.showwarning("Missing Credentials", "Please enter your Dreamehome email/phone and password.")
            return
        self._run_worker(lambda: self._worker_connect(email, pw, region))

    def _worker_connect(self, email: str, pw: str, region: str) -> None:
        if self.protocol is not None:
            try:
                self.protocol.disconnect()
            except Exception:
                pass
            self.protocol = None
            self.mqtt_connected = False

        self._log(f"Logging into Dreamehome cloud (region={region})...")
        protocol = DreameVacuumProtocol(
            username=email,
            password=pw,
            country=region,
            prefer_cloud=True,
            account_type="dreame",
        )
        cloud = protocol.cloud
        cloud.login()

        if getattr(cloud, "captcha_img", None):
            code = self._ask_main_thread("captcha", cloud.captcha_img)
            if not code or not cloud.verify_captcha(code):
                self._log("Captcha verification failed.")
                return

        if getattr(cloud, "verification_url", None):
            if not cloud.send_2fa_code():
                self._log(f"Failed to send 2FA code: {getattr(cloud, 'login_error', '')}")
                return
            dest = getattr(cloud, "verification_dest", "email/phone")
            vcode = self._ask_main_thread(
                "string",
                {"title": "2FA Verification", "message": f"Enter 2FA verification code sent to {dest}:"},
            )
            if not vcode or not cloud.verify_code(vcode):
                self._log(f"2FA verification failed: {getattr(cloud, 'login_error', '')}")
                return

        if not cloud.logged_in:
            self._log(f"Login failed: {getattr(cloud, 'login_error', 'check credentials and region')}")
            return

        devices_resp = cloud.get_devices()
        records = (devices_resp or {}).get("page", {}).get("records", [])
        if not records:
            self._log("Logged in, but no devices were found on this account/region.")
            return

        self.protocol = protocol
        self.devices = records
        self._log(f"Logged in successfully. Found {len(records)} device(s).")
        self.ui_queue.put(("devices", records))
        self.protocol.cloud._did = str(records[0]["did"])
        self.protocol.cloud._model = records[0].get("model")
        self.selected_device = records[0]
        self._ensure_mqtt()
        self._worker_refresh()

    def _ensure_mqtt(self) -> None:
        if self.protocol is None or self.mqtt_connected:
            return

        def on_message(msg: Any) -> None:
            self.mqtt_events.append({"ts": round(time.time(), 3), "msg": msg})
            self._log(f"[MQTT PUSH] {json.dumps(msg, ensure_ascii=False)}")

        try:
            self.protocol.connect(message_callback=on_message)
            self.mqtt_connected = True
            self._log("MQTT push listener connected.")
        except Exception as ex:
            self._log(f"MQTT listener warning (polling still works): {ex}")

    def _watch_loop(self, seconds: int) -> list[dict[str, Any]]:
        assert self.protocol is not None
        snapshots: list[dict[str, Any]] = []
        prev: dict[str, str] = {}
        start = time.monotonic()
        while time.monotonic() - start < seconds:
            if self.stop_watch_event.is_set():
                self._log("Watch stopped by user.")
                break
            t_rel = round(time.monotonic() - start, 1)
            snap = poll_properties(self.protocol, WATCH_PROPERTIES)
            self._update_metrics_from_snap(snap)
            changes = {k: v["decoded"] for k, v in snap.items() if prev.get(k) != v["decoded"]}
            if changes:
                self._log(f"[+{t_rel:4.1f}s] {json.dumps(changes, ensure_ascii=False)}")
                prev.update({k: v["decoded"] for k, v in snap.items()})
                snapshots.append({"t": t_rel, "changes": changes, "full": snap})
            time.sleep(2.0)
        return snapshots

    def _start_refresh(self) -> None:
        if self.protocol is not None and self.selected_device is not None:
            self._run_worker(self._worker_refresh)

    def _worker_refresh(self) -> None:
        assert self.protocol is not None and self.selected_device is not None
        self._ensure_mqtt()
        info = self.protocol.cloud.get_device_info() or {}
        self._log(
            f"Device online={info.get('online')}, local_ip={info.get('localip')}, "
            f"did={self.selected_device.get('did')}, model={self.selected_device.get('model')}"
        )
        snap = poll_properties(self.protocol, TARGET_PROPERTIES, timeout=10)
        self._update_metrics_from_snap(snap)
        self._log("=== Live MIoT Properties ===")
        for name, item in snap.items():
            self._log(f"  {name:28s} ({item['siid']}.{item['piid']}): {item['decoded']}")
        self.last_report = {
            "timestamp": datetime.datetime.now().isoformat(),
            "device_summary": redact_sensitive(self.selected_device),
            "device_info": redact_sensitive(info),
            "properties": snap,
            "ota_check": self.last_ota_report,
            "mqtt_events": list(self.mqtt_events[-50:]),
        }

    def _start_check_ota(self) -> None:
        if self.protocol is not None and self.selected_device is not None:
            self._run_worker(self._worker_check_ota)

    def _worker_check_ota(self) -> None:
        assert self.protocol is not None and self.selected_device is not None
        self._ensure_mqtt()
        self._log("Querying Dreame cloud device/OTA state & installed firmware versions...")

        cloud = self.protocol.cloud
        info = cloud.get_device_info() or {}
        devices_resp = cloud.get_devices() or {}
        records = devices_resp.get("page", {}).get("records", [])
        cloud_dev = next((r for r in records if str(r.get("did")) == str(self.selected_device.get("did"))), self.selected_device)

        # Also query live robot properties + miIO.get_ota_state / miIO.get_ota_progress
        snap = poll_properties(
            self.protocol,
            [
                DreameVacuumProperty.MCU_VERSION,
                DreameVacuumProperty.VERSION,
                DreameVacuumProperty.STATION_OTA_STATUS,
                DreameVacuumProperty.AUTO_PAIR,
                DreameVacuumProperty.CLEAN_WATER_TANK_STATUS,
                DreameVacuumProperty.DIRTY_WATER_TANK_STATUS,
                DreameVacuumProperty.DUST_BAG_STATUS,
                DreameVacuumProperty.DETERGENT_STATUS,
            ],
            timeout=10,
        )
        self._update_metrics_from_snap(snap)
        installed = parse_mcu_json(snap)

        ota_state_rpc: Any = None
        ota_progress_rpc: Any = None
        try:
            ota_state_rpc = self.protocol.send("miIO.get_ota_state", [], retry_count=1, timeout=6)
        except Exception as ex:
            ota_state_rpc = {"error": str(ex)}
        try:
            ota_progress_rpc = self.protocol.send("miIO.get_ota_progress", [], retry_count=1, timeout=6)
        except Exception as ex:
            ota_progress_rpc = {"error": str(ex)}

        # Check cloud devOTCInfo / info fields
        cloud_ver = str(cloud_dev.get("ver") or info.get("ver") or info.get("fw_ver") or "-")
        otc_fw = str(info.get("fw_ver") or "-")
        hw_ver = str(info.get("hw_ver") or "-")
        station_ota_prop = snap.get("STATION_OTA_STATUS", {})
        station_ota_str = station_ota_prop.get("decoded", "N/A")

        # Compare installed firmware tag (e.g. "...,4.3.6_1639_release") with cloud ver ("4.3.6_1639")
        fw_match = (cloud_ver != "-" and cloud_ver in installed["fw_ver"])
        comparison = (
            f"Robot FW matches cloud record ({cloud_ver})"
            if fw_match
            else f"Installed '{installed['fw_ver']}' vs Cloud '{cloud_ver}'"
        )

        self._log("=== Firmware & Station OTA Check ===")
        self._log(f"  Installed Robot FW (99.31)   : {installed['fw_ver']}")
        self._log(f"  Installed MCU Ver (99.31)    : {installed['mcu_ver']}")
        self._log(f"  Installed Station Ver (99.31): {installed['station_ver']}")
        self._log(f"  Cloud Device Ver (listV2)    : {cloud_ver} (hw_ver={hw_ver}, otc_fw={otc_fw})")
        self._log(f"  Station OTA Prop (27.30)     : {station_ota_str}")
        self._log(f"  Robot miIO.get_ota_state     : {json.dumps(ota_state_rpc, ensure_ascii=False)}")
        self._log(f"  Robot miIO.get_ota_progress  : {json.dumps(ota_progress_rpc, ensure_ascii=False)}")
        self._log(f"  Comparison                   : {comparison}")
        self._log(
            "  Note: DreameVacuumDreameHomeCloudProtocol checks device/listV2 & devOTCInfo; "
            "no separate public station-release manifest endpoint is exposed in this protocol."
        )

        self.last_ota_report = {
            "checked_at": datetime.datetime.now().isoformat(),
            "installed": installed,
            "cloud_ver": cloud_ver,
            "cloud_otc_fw_ver": otc_fw,
            "cloud_hw_ver": hw_ver,
            "station_ota_status_27_30": station_ota_prop,
            "miio_get_ota_state": ota_state_rpc,
            "miio_get_ota_progress": ota_progress_rpc,
            "comparison": comparison,
        }
        self.last_report = {
            "timestamp": datetime.datetime.now().isoformat(),
            "device_summary": redact_sensitive(cloud_dev),
            "device_info": redact_sensitive(info),
            "properties": snap,
            "ota_check": self.last_ota_report,
            "mqtt_events": list(self.mqtt_events[-50:]),
        }

    def _start_fix_pairing(self) -> None:
        self._run_worker(self._worker_fix_pairing, watching=True)

    def _start_reset_and_repair(self) -> None:
        self._run_worker(self._worker_reset_and_repair, watching=True)

    def _set_auto_pair_once(self, value: int) -> Any:
        assert self.protocol is not None
        self._log(f"Sending AUTO_PAIR (set_property 99.28 = {value})...")
        try:
            res: Any = self.protocol.set_property(99, 28, value)
            self._log(f"Set-property (99.28 = {value}) response: {json.dumps(res, ensure_ascii=False)}")
            return res
        except Exception as ex:
            self._log(f"Set-property (99.28 = {value}) failed: {ex}")
            return {"error": str(ex)}

    def _try_auto_pair_value(self, value: int, seconds: int = 30) -> tuple[dict[str, Any], list[dict[str, Any]]]:
        res = self._set_auto_pair_once(value)
        snaps = self._watch_loop(seconds)
        return {"action": f"AUTO_PAIR_{value}", "value": value, "response": res}, snaps

    def _confirm_charging_or_continue(self, chg_val: Any) -> bool:
        if chg_val == 1:
            return True
        proceed = self._ask_main_thread(
            "yesno",
            {
                "title": "Robot Not Reporting CHARGING",
                "message": (
                    f"Robot CHARGING_STATUS is {chg_val} (expected 1 = CHARGING).\n"
                    "Place the robot firmly on the base station charging pins first.\n\n"
                    "Continue anyway?"
                ),
            },
        )
        if not proceed:
            self._log("Pairing action cancelled by user because robot is not docked/charging.")
            return False
        return True

    def _offer_fallback_two(self, st_ver: str, actions: list[dict[str, Any]], snaps: list[dict[str, Any]]) -> None:
        if not is_station_unpaired(st_ver) or self.stop_watch_event.is_set():
            return
        try_two = self._ask_main_thread(
            "yesno",
            {
                "title": "Station Still Unpaired",
                "message": (
                    f"Station version still reads '{st_ver}' (unpaired).\n\n"
                    "Make sure the base station LEDs are flashing white in pairing mode.\n"
                    "Would you like to cycle AUTO_PAIR 0 -> 2 and monitor for 30s?"
                ),
            },
        )
        if try_two:
            r0 = self._set_auto_pair_once(0)
            actions.append({"action": "AUTO_PAIR_0", "value": 0, "response": r0})
            time.sleep(2.0)
            act2, snaps2 = self._try_auto_pair_value(2, seconds=30)
            actions.append(act2)
            snaps.extend(snaps2)

    def _worker_fix_pairing(self) -> None:
        assert self.protocol is not None
        self._ensure_mqtt()
        baseline = poll_properties(self.protocol, WATCH_PROPERTIES)
        self._update_metrics_from_snap(baseline)
        chg_val = baseline.get("CHARGING_STATUS", {}).get("value")
        ap_val = baseline.get("AUTO_PAIR", {}).get("value")
        self._log(f"Pre-check: CHARGING_STATUS={chg_val}, AUTO_PAIR={ap_val}, station_ver={extract_station_ver(baseline)}")
        if not self._confirm_charging_or_continue(chg_val):
            return

        actions: list[dict[str, Any]] = []
        if ap_val in (1, 2):
            self._log(f"AUTO_PAIR is already {ap_val}; cycling 99.28 -> 0 first for a fresh handshake...")
            r0 = self._set_auto_pair_once(0)
            actions.append({"action": "AUTO_PAIR_0", "value": 0, "response": r0})
            time.sleep(2.0)

        act1, snaps = self._try_auto_pair_value(1, seconds=30)
        actions.append(act1)
        latest = poll_properties(self.protocol, WATCH_PROPERTIES)
        self._update_metrics_from_snap(latest)
        st_ver = extract_station_ver(latest)
        self._log(f"Post-test status: AUTO_PAIR={latest.get('AUTO_PAIR', {}).get('value')}, station_ver={st_ver}")

        self._offer_fallback_two(st_ver, actions, snaps)

        self.last_report = {
            "timestamp": datetime.datetime.now().isoformat(),
            "device_summary": redact_sensitive(self.selected_device),
            "baseline": baseline,
            "actions": actions,
            "snapshots": snaps,
            "ota_check": self.last_ota_report,
            "mqtt_events": list(self.mqtt_events[-50:]),
        }

    def _worker_reset_and_repair(self) -> None:
        assert self.protocol is not None
        self._ensure_mqtt()
        baseline = poll_properties(self.protocol, WATCH_PROPERTIES)
        self._update_metrics_from_snap(baseline)
        chg_val = baseline.get("CHARGING_STATUS", {}).get("value")
        ap_val = baseline.get("AUTO_PAIR", {}).get("value")
        self._log(
            f"=== Reset Pairing & Re-Pair ===\n"
            f"Pre-check: CHARGING_STATUS={chg_val}, AUTO_PAIR={ap_val}, station_ver={extract_station_ver(baseline)}"
        )
        if not self._confirm_charging_or_continue(chg_val):
            return

        actions: list[dict[str, Any]] = []
        snaps: list[dict[str, Any]] = []

        # Step 1: Clear stale AUTO_PAIR session
        self._log("[Step 1/3] Clearing active pairing flag (99.28 = 0)...")
        r0 = self._set_auto_pair_once(0)
        actions.append({"action": "AUTO_PAIR_CLEAR_0", "value": 0, "response": r0})
        time.sleep(2.0)
        if self.stop_watch_event.is_set():
            return

        # Step 2: Station controller reset (99.8) + clear warning (4.3)
        self._log('[Step 2/3] Triggering Station Controller Reset (99.8 = {"bittest":[17,0]}) & Clear Warning (4.3)...')
        try:
            r_rst: Any = self.protocol.set_property(99, 8, '{"bittest":[17,0]}')
        except Exception as ex:
            r_rst = {"error": str(ex)}
        try:
            r_clr: Any = self.protocol.action(4, 3, [])
        except Exception as ex:
            r_clr = {"error": str(ex)}
        self._log(f"Reset responses: self_repair={json.dumps(r_rst)}, clear_warn={json.dumps(r_clr)}")
        actions.append({"action": "STATION_RESET_AND_CLEAR", "response": {"self_repair": r_rst, "clear_warning": r_clr}})
        snaps.extend(self._watch_loop(22))
        if self.stop_watch_event.is_set():
            return

        # Step 3: Fresh AUTO_PAIR = 1 handshake
        self._log("[Step 3/3] Opening fresh pairing handshake (99.28 = 1) for 30s...")
        act1, snaps1 = self._try_auto_pair_value(1, seconds=30)
        actions.append(act1)
        snaps.extend(snaps1)

        latest = poll_properties(self.protocol, WATCH_PROPERTIES)
        self._update_metrics_from_snap(latest)
        st_ver = extract_station_ver(latest)
        self._log(f"Post-reset status: AUTO_PAIR={latest.get('AUTO_PAIR', {}).get('value')}, station_ver={st_ver}")

        self._offer_fallback_two(st_ver, actions, snaps)

        self.last_report = {
            "timestamp": datetime.datetime.now().isoformat(),
            "device_summary": redact_sensitive(self.selected_device),
            "baseline": baseline,
            "actions": actions,
            "snapshots": snaps,
            "ota_check": self.last_ota_report,
            "mqtt_events": list(self.mqtt_events[-50:]),
        }

    def _start_self_repair(self) -> None:
        self._run_worker(lambda: self._worker_action("SELF_REPAIR", lambda p: p.set_property(99, 8, '{"bittest":[17,0]}'), 45), watching=True)

    def _start_wash_mop(self) -> None:
        ok = messagebox.askyesno(
            "Confirm Wash Mop",
            "Ensure the clean water tank has water and mop pads are attached before running Wash Mop.\n\nStart Wash Mop?",
            parent=self.root,
        )
        if ok:
            self._run_worker(lambda: self._worker_action("START_WASHING", lambda p: p.action(4, 4, [{"piid": 10, "value": "2,1"}]), 30), watching=True)

    def _start_auto_empty(self) -> None:
        self._run_worker(lambda: self._worker_action("START_AUTO_EMPTY", lambda p: p.action(15, 1, []), 25), watching=True)

    def _start_stop_and_clear(self) -> None:
        def op(p: DreameVacuumProtocol) -> dict[str, Any]:
            r1 = p.action(4, 4, [{"piid": 10, "value": "3,0"}])
            r2 = p.action(4, 3, [])
            return {"stop_drying": r1, "clear_warning": r2}

        self._run_worker(lambda: self._worker_action("STOP_DRYING_AND_CLEAR", op, 15), watching=True)

    def _start_watch_only(self) -> None:
        self._run_worker(lambda: self._worker_watch_only(30), watching=True)

    def _worker_watch_only(self, seconds: int) -> None:
        self._ensure_mqtt()
        self._log(f"Watching live telemetry for {seconds}s (press buttons on dock/robot now)...")
        snaps = self._watch_loop(seconds)
        self.last_report = {
            "timestamp": datetime.datetime.now().isoformat(),
            "device_summary": redact_sensitive(self.selected_device),
            "snapshots": snaps,
            "ota_check": self.last_ota_report,
            "mqtt_events": list(self.mqtt_events[-50:]),
        }

    def _worker_action(self, label: str, fn: Any, watch_seconds: int) -> None:
        assert self.protocol is not None
        self._ensure_mqtt()
        self._log(f"Sending {label}...")
        res = fn(self.protocol)
        self._log(f"{label} response: {json.dumps(res, ensure_ascii=False)}")
        snaps = self._watch_loop(watch_seconds)
        self.last_report = {
            "timestamp": datetime.datetime.now().isoformat(),
            "device_summary": redact_sensitive(self.selected_device),
            "action": {"name": label, "response": res},
            "snapshots": snaps,
            "ota_check": self.last_ota_report,
            "mqtt_events": list(self.mqtt_events[-50:]),
        }

    def _request_stop_watch(self) -> None:
        self.stop_watch_event.set()

    def _save_report(self) -> None:
        if not self.last_report:
            messagebox.showinfo("No Report Yet", "Connect and run Status or an action first.", parent=self.root)
            return
        payload = {"tool_author": APP_BRAND, "tool_version": APP_VERSION, **self.last_report}
        out_path = get_app_dir() / f"dreame_diag_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        out_path.write_text(json.dumps(redact_sensitive(payload), indent=2, ensure_ascii=False), encoding="utf-8")
        self._log(f"Saved redacted diagnostic report to: {out_path}")
        messagebox.showinfo("Report Saved", f"Saved redacted report to:\n{out_path}", parent=self.root)

    def _on_close(self) -> None:
        self.stop_watch_event.set()
        if self.protocol is not None:
            try:
                self.protocol.disconnect()
            except Exception:
                pass
        self.root.destroy()


def _enable_dark_titlebar(root: tk.Tk) -> None:
    """Use Windows 10/11 dark titlebar attribute when supported."""
    if sys.platform != "win32":
        return
    try:
        root.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(root.winfo_id())
        val = ctypes.c_int(1)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(val), ctypes.sizeof(val))
    except Exception:
        pass


def main() -> None:
    if sys.platform == "win32":
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            pass
    root = tk.Tk()
    _enable_dark_titlebar(root)
    DreameStationRepairApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
