"""security.py - reusable admin / licence / access-control base for the P3D tools.

Self-contained (standard library; the Admin GUI additionally needs PySide6 and is skipped when it is missing).
Copy this ONE file into a new tool and describe the tool in a SecurityConfig - nothing in here knows a product.

What it provides
  1. Licence      positions (rows) per write run, default TRIAL; optional time limit
                  (first start + N further starts, or 1..max_days days after the first start).
  2. Access       a) network restriction: the admin scans the networks of the computer and marks each Yes / No;
                     the tool runs only while at least one ACTIVE network is marked Yes;
                  b) computer binding: the MAC addresses of the physical adapters are read at the first start and
                     only this computer may start the tool afterwards; the admin can delete the binding.
  3. Admin GUI    masked password prompt, AdminDialog (tabs "Licence" and "Access"), guard_startup() with an
                  Admin button on the "blocked" message so the admin cannot lock himself out.

Storage: table meta(key text primary key, value text) of any SQLite connection of the tool. Every group of entries
(lic_*, acc_*) is signed with an HMAC. A broken signature never grants more rights: licence -> TRIAL + blocked,
access -> start refused. The admin password exists only as a salted PBKDF2 hash.

Honest limit: this is a soft protection for honest users. The code is Python, anybody who can edit the program or
the database can bypass it. It is not copy protection.

Use in a new tool (5 steps)
  1. python security.py --new-secrets "my password"      -> prints pw_salt / pw_hash / key for the config
  2. CONFIG = security.SecurityConfig(app_name="MyTool", pw_salt=..., pw_hash=..., key=bytes.fromhex(...))
     SEC = security.Security(CONFIG)
  3. start of the GUI:  if not security.guard_startup(SEC, con, log=print): sys.exit(3)
                        status = SEC.register_start(con)           # counts the start (time limit)
  4. start of the CLI:  SEC.require_access(con)                    # raises PermissionError
  5. before every write run:  plan, cut, status = SEC.apply_limit(SEC.load_raw(con), plan)
     Admin button:   if security.AdminDialog.ask(SEC, self): security.AdminDialog(SEC, con, self).exec()
"""
from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import os
import secrets
import socket
import sqlite3
import subprocess
import sys
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Callable

ALL = "ALL"
MODES = ("none", "starts", "days")
_LIC_FIELDS = ("lic_limit", "lic_mode", "lic_value", "lic_first", "lic_starts", "lic_last")
_ACC_FIELDS = ("acc_net_on", "acc_nets", "acc_mac_on", "acc_macs", "acc_mac_first")
_TAB_FIELDS = ("tab_locked",)


# ======================================================================================================
# configuration
# ======================================================================================================
@dataclass(frozen=True)
class SecurityConfig:
    app_name: str                    # shown in messages, e.g. "PIDTag"
    pw_salt: str                     # hex, from `python security.py --new-secrets`
    pw_hash: str                     # hex PBKDF2-SHA256
    key: bytes                       # HMAC key of the signatures (one per tool)
    pw_iter: int = 200_000
    trial_limit: int = 100           # positions per write run without licence
    max_days: int = 7                # longest allowed day limit
    default_extra_starts: int = 3
    unit: str = "positions"          # wording for the limited thing ("positions", "lines", ...)


@dataclass
class Status:
    kind: str                        # TRIAL | LIMITED | FULL
    limit: int | None                # None = everything
    expired: bool
    badge: str                       # short text for header / splash
    detail: str                      # one-line explanation
    mode: str = "none"
    value: int = 0

    @property
    def can_write(self) -> bool:
        return not self.expired


# ======================================================================================================
# network / MAC discovery (Windows PowerShell; portable fallback for other systems)
# ======================================================================================================
@dataclass
class NetInfo:
    key: str                         # network id, e.g. 10.20.30.0/24
    name: str = ""                   # connection profile / SSID
    alias: str = ""                  # adapter name
    ip: str = ""
    gateway: str = ""
    mac: str = ""
    hw: bool = True                  # physical adapter


@dataclass
class AccessConfig:
    present: bool = False            # any acc_* entry stored
    valid: bool = True               # signature ok
    net_on: bool = False
    nets: list = field(default_factory=list)      # [{"key","name","allowed"}]
    mac_on: bool = False
    macs: list = field(default_factory=list)
    mac_first: str = ""


@dataclass
class AccessResult:
    ok: bool
    reason: str = ""
    active: list = field(default_factory=list)    # NetInfo of the active networks
    bound_now: bool = False                       # the MAC binding was created by this call


_PS_NETS = (
    "Get-NetIPConfiguration | ForEach-Object { $a=$_.NetAdapter; $v=@($_.IPv4Address)[0]; $g=@($_.IPv4DefaultGateway)[0]; "
    "[pscustomobject]@{alias=$_.InterfaceAlias; profile=$_.NetProfile.Name; ip=$v.IPAddress; prefix=$v.PrefixLength; "
    "gateway=$g.NextHop; mac=$a.LinkLayerAddress; up=($a.Status -eq 'Up'); hw=[bool]$a.HardwareInterface} } "
    "| ConvertTo-Json -Compress")
_PS_MACS = "Get-NetAdapter -Physical | ForEach-Object { $_.MacAddress } | ConvertTo-Json -Compress"


def norm_mac(s: str) -> str:
    h = "".join(c for c in str(s).upper() if c in "0123456789ABCDEF")
    return ":".join(h[i:i + 2] for i in range(0, 12, 2)) if len(h) == 12 else ""


def _run_ps(script: str) -> str:
    kw: dict = {}
    if os.name == "nt":                                  # never a console window, valid std handles in a windowed EXE
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0                               # SW_HIDE
        kw = {"startupinfo": si, "creationflags": subprocess.CREATE_NO_WINDOW}
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", script],
                       stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30, **kw)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or "PowerShell failed")
    return r.stdout


def _as_list(text: str) -> list:
    text = (text or "").strip()
    if not text:
        return []
    data = json.loads(text)
    return data if isinstance(data, list) else [data]


def parse_net_scan(text: str) -> list[NetInfo]:
    """JSON of _PS_NETS -> active IPv4 networks (loopback / link-local / down adapters skipped, deduplicated)."""
    out: dict[str, NetInfo] = {}
    for d in _as_list(text):
        try:
            ip, prefix = str(d.get("ip") or ""), int(d.get("prefix") or 0)
            if not ip or not d.get("up", True):
                continue
            addr = ipaddress.ip_address(ip)
            if addr.is_loopback or addr.is_link_local:
                continue
            key = str(ipaddress.ip_network(f"{ip}/{prefix}", strict=False))
        except (ValueError, TypeError):
            continue
        out.setdefault(key, NetInfo(key, str(d.get("profile") or ""), str(d.get("alias") or ""), ip,
                                    str(d.get("gateway") or ""), norm_mac(d.get("mac") or ""), bool(d.get("hw", True))))
    return list(out.values())


def parse_macs(text: str) -> list[str]:
    return sorted({m for m in (norm_mac(x) for x in _as_list(text) if isinstance(x, str)) if m})


def _fallback_nets() -> list[NetInfo]:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))             # no packet is sent
            ip = s.getsockname()[0]
        if ip.startswith("127."):
            return []
        return [NetInfo(str(ipaddress.ip_network(f"{ip}/24", strict=False)), "(assumed /24)", "", ip)]
    except OSError:
        return []


def _fallback_macs() -> list[str]:
    n = uuid.getnode()
    return [] if (n >> 40) & 1 else [norm_mac(f"{n:012x}")]    # multicast bit set = random, not a real MAC


def scan_networks(runner: Callable[[str], str] | None = None) -> list[NetInfo]:
    """Active IPv4 networks of this computer. runner(script) -> JSON text (tests inject it)."""
    try:
        run = runner or (_run_ps if os.name == "nt" else None)
        return parse_net_scan(run(_PS_NETS)) if run else _fallback_nets()
    except Exception:                                      # PowerShell blocked / missing -> portable fallback
        return _fallback_nets()


def physical_macs(runner: Callable[[str], str] | None = None) -> list[str]:
    """MAC addresses (AA:BB:CC:DD:EE:FF) of the physical adapters of this computer."""
    try:
        run = runner or (_run_ps if os.name == "nt" else None)
        macs = parse_macs(run(_PS_MACS)) if run else []
    except Exception:
        macs = []
    return macs or _fallback_macs()


# ======================================================================================================
# the security object
# ======================================================================================================
class Security:
    def __init__(self, cfg: SecurityConfig):
        self.cfg = cfg

    # ---- password --------------------------------------------------------------------------------
    def check_password(self, pw: str) -> bool:
        got = hashlib.pbkdf2_hmac("sha256", (pw or "").encode("utf-8"), self.cfg.pw_salt.encode(), self.cfg.pw_iter).hex()
        return hmac.compare_digest(got, self.cfg.pw_hash)

    # ---- signing / storage ---------------------------------------------------------------------
    def _sign(self, d: dict, fields: tuple, domain: str) -> str:
        msg = domain + "|" + "|".join(str(d.get(k, "")) for k in fields) if domain else \
            "|".join(str(d.get(k, "")) for k in fields)
        return hmac.new(self.cfg.key, msg.encode("utf-8"), hashlib.sha256).hexdigest()

    def _load(self, con: sqlite3.Connection, fields: tuple, sig: str) -> dict:
        keys = fields + (sig,)
        rows = con.execute(f"select key,value from meta where key in ({','.join('?' * len(keys))})", keys).fetchall()
        return {r[0]: r[1] for r in rows}

    def _store(self, con: sqlite3.Connection, d: dict, fields: tuple, sig: str, domain: str) -> None:
        d = {k: v for k, v in d.items() if k in fields}
        d[sig] = self._sign(d, fields, domain)
        con.executemany("insert or replace into meta(key,value) values(?,?)", [(k, str(v)) for k, v in d.items()])
        con.commit()

    # ======================================================================================================
    # licence
    # ======================================================================================================
    def load_raw(self, con: sqlite3.Connection) -> dict:
        return self._load(con, _LIC_FIELDS, "lic_sig")

    def _lic_sign(self, d: dict) -> str:
        return self._sign(d, _LIC_FIELDS, "")           # no domain prefix: compatible with the first PIDTag releases

    @staticmethod
    def _now() -> datetime:
        return datetime.now()

    def evaluate(self, raw: dict | None, now: datetime | None = None) -> Status:
        """Status from the stored (raw) licence entries. Never raises."""
        c = self.cfg
        raw = raw or {}
        now = now or self._now()
        trial_txt = f"Trial: max. {c.trial_limit} {c.unit} per write run"
        if not any(k in raw for k in _LIC_FIELDS + ("lic_sig",)):
            return Status("TRIAL", c.trial_limit, False, "TRIAL", trial_txt)
        if not hmac.compare_digest(str(raw.get("lic_sig", "")), self._lic_sign(raw)):
            return Status("TRIAL", c.trial_limit, True, "TRIAL - BLOCKED",
                          "Licence data invalid (changed outside the Admin dialog) - writing is blocked until the "
                          "admin saves it again")
        lim = str(raw.get("lic_limit", "")).strip()
        kind, limit = "TRIAL", c.trial_limit
        if lim == ALL:
            kind, limit = "FULL", None
        elif lim.isdigit() and int(lim) > 0:
            kind, limit = "LIMITED", int(lim)
        mode = raw.get("lic_mode", "none")
        mode = mode if mode in MODES else "none"
        try:
            value = int(raw.get("lic_value") or 0)
            starts = int(raw.get("lic_starts") or 0)
        except ValueError:
            value, starts = 0, 0
        expired, note = False, ""
        first, last = raw.get("lic_first", ""), raw.get("lic_last", "")
        if last:
            try:
                if now < datetime.fromisoformat(last) - timedelta(hours=1):
                    expired, note = True, "system clock was set back"
            except ValueError:
                pass
        if mode == "starts" and first:
            left = 1 + value - starts
            if left < 0:
                expired, note = True, f"{1 + value} starts used"
            elif not expired:
                note = f"{left} further start(s)"
        elif mode == "days" and first:
            try:
                end = datetime.fromisoformat(first) + timedelta(days=value)
                if now >= end:
                    expired, note = True, f"time limit of {value} day(s) ended {end:%Y-%m-%d %H:%M}"
                elif not expired:
                    note = f"valid until {end:%Y-%m-%d %H:%M}"
            except ValueError:
                expired, note = True, "invalid start date"
        elif mode in ("starts", "days") and not expired:
            note = "time limit starts with the next start"
        base = {"TRIAL": trial_txt,
                "LIMITED": f"Full version: max. {limit} {c.unit} per write run",
                "FULL": f"Full version: all {c.unit}"}[kind]
        badge = {"TRIAL": "TRIAL", "LIMITED": f"Max. {limit}", "FULL": "FULL"}[kind]
        if expired:
            return Status(kind, limit, True, badge + " - EXPIRED", f"EXPIRED ({note}) - writing is blocked", mode, value)
        return Status(kind, limit, False, badge, base + (f" | {note}" if note else ""), mode, value)

    def save(self, con: sqlite3.Connection, limit: str | int | None, mode: str = "none", value: int = 0) -> Status:
        """Admin saves. limit: None/'' = trial default, 'ALL', or a positive number. Restarts the time counters."""
        lim = "" if limit in (None, "") else str(limit).strip().upper()
        if lim not in ("", ALL) and (not lim.isdigit() or int(lim) < 1):
            raise ValueError(f"The number of {self.cfg.unit} must be a positive number or ALL")
        if mode not in MODES:
            raise ValueError("Unknown time limit mode")
        if mode == "days" and not 1 <= int(value) <= self.cfg.max_days:
            raise ValueError(f"Days must be 1 to {self.cfg.max_days}")
        if mode == "starts" and not 1 <= int(value) <= 99:
            raise ValueError("Further starts must be 1 to 99")
        d = {"lic_limit": lim, "lic_mode": mode, "lic_value": int(value) if mode != "none" else 0,
             "lic_first": "", "lic_starts": 0, "lic_last": self._now().isoformat(timespec="seconds")}
        d["lic_sig"] = self._lic_sign(d)
        self._store_lic(con, d)
        return self.evaluate(self.load_raw(con))

    def _store_lic(self, con: sqlite3.Connection, d: dict) -> None:
        d = {k: v for k, v in d.items() if k in _LIC_FIELDS}
        d["lic_sig"] = self._lic_sign(d)
        con.executemany("insert or replace into meta(key,value) values(?,?)", [(k, str(v)) for k, v in d.items()])
        con.commit()

    def register_start(self, con: sqlite3.Connection) -> Status:
        """Count a GUI start (the first start after saving sets the start date). Returns the status afterwards."""
        raw = self.load_raw(con)
        st = self.evaluate(raw)
        signed_ok = bool(raw) and hmac.compare_digest(str(raw.get("lic_sig", "")), self._lic_sign(raw))
        if not signed_ok:
            return st
        now = self._now().isoformat(timespec="seconds")
        if st.mode in ("starts", "days"):
            if not raw.get("lic_first"):
                raw["lic_first"] = now
            raw["lic_starts"] = int(raw.get("lic_starts") or 0) + 1
        if not st.expired:                      # a set-back clock must not "heal" itself by being recorded
            raw["lic_last"] = now
        self._store_lic(con, raw)
        return self.evaluate(self.load_raw(con))

    def apply_limit(self, raw: dict | None, plan: list) -> tuple[list, int, Status]:
        """For a write run: (plan to write, number of rows cut off, status). Raises PermissionError when expired."""
        st = self.evaluate(raw)
        if st.expired:
            raise PermissionError(f"Writing is blocked: {st.detail}. Ask the admin to unlock the tool.")
        if st.limit is not None and len(plan) > st.limit:
            return plan[:st.limit], len(plan) - st.limit, st
        return plan, 0, st

    # ======================================================================================================
    # access: networks + MAC binding
    # ======================================================================================================
    def load_access(self, con: sqlite3.Connection) -> AccessConfig:
        raw = self._load(con, _ACC_FIELDS, "acc_sig")
        if not raw:
            return AccessConfig()
        if not hmac.compare_digest(str(raw.get("acc_sig", "")), self._sign(raw, _ACC_FIELDS, "access")):
            return AccessConfig(present=True, valid=False)
        try:
            nets = json.loads(raw.get("acc_nets") or "[]")
            macs = json.loads(raw.get("acc_macs") or "[]")
        except ValueError:
            return AccessConfig(present=True, valid=False)
        return AccessConfig(True, True, raw.get("acc_net_on") == "1", nets if isinstance(nets, list) else [],
                            raw.get("acc_mac_on") == "1", macs if isinstance(macs, list) else [],
                            raw.get("acc_mac_first", ""))

    def _save_access(self, con: sqlite3.Connection, a: AccessConfig) -> None:
        d = {"acc_net_on": "1" if a.net_on else "0",
             "acc_nets": json.dumps(a.nets, sort_keys=True, ensure_ascii=False),
             "acc_mac_on": "1" if a.mac_on else "0",
             "acc_macs": json.dumps(sorted(a.macs)),
             "acc_mac_first": a.mac_first}
        self._store(con, d, _ACC_FIELDS, "acc_sig", "access")

    def save_networks(self, con: sqlite3.Connection, enabled: bool, nets: list[dict]) -> None:
        """nets: [{"key": "10.0.0.0/24", "name": "...", "allowed": True}, ...] (all scanned networks, Yes and No)."""
        clean = []
        for n in nets:
            key = str(ipaddress.ip_network(str(n["key"]), strict=False))      # ValueError on rubbish
            clean.append({"key": key, "name": str(n.get("name", "")), "allowed": bool(n.get("allowed"))})
        a = self.load_access(con)
        if not a.valid:
            a = AccessConfig(present=True)
        a.net_on, a.nets = bool(enabled), clean
        self._save_access(con, a)

    def set_mac_binding(self, con: sqlite3.Connection, enabled: bool) -> None:
        """Switch the computer binding on / off. The MACs are read at the next start when none are stored yet;
        switching it off keeps the stored MACs, clear_mac_binding() deletes them."""
        a = self.load_access(con)
        if not a.valid:
            a = AccessConfig(present=True)
        a.mac_on = bool(enabled)
        self._save_access(con, a)

    def clear_mac_binding(self, con: sqlite3.Connection) -> None:
        """Admin deletes the binding: option off, stored MAC addresses removed."""
        a = self.load_access(con)
        if not a.valid:
            a = AccessConfig(present=True)
        a.mac_on, a.macs, a.mac_first = False, [], ""
        self._save_access(con, a)

    def clear_networks(self, con: sqlite3.Connection) -> None:
        """Admin deletes the network restriction and the stored list."""
        a = self.load_access(con)
        if not a.valid:
            a = AccessConfig(present=True)
        a.net_on, a.nets = False, []
        self._save_access(con, a)

    # ======================================================================================================
    # tab lock: tabs the admin switched off for normal users
    # ======================================================================================================
    def load_locked_tabs(self, con: sqlite3.Connection) -> set[str]:
        """Keys of the locked tabs. Missing or tampered data locks nothing (a broken record must not lock the admin out)."""
        raw = self._load(con, _TAB_FIELDS, "tab_sig")
        if not raw or not hmac.compare_digest(str(raw.get("tab_sig", "")), self._sign(raw, _TAB_FIELDS, "tabs")):
            return set()
        try:
            keys = json.loads(raw.get("tab_locked") or "[]")
        except ValueError:
            return set()
        return {str(k) for k in keys} if isinstance(keys, list) else set()

    def save_locked_tabs(self, con: sqlite3.Connection, keys) -> None:
        self._store(con, {"tab_locked": json.dumps(sorted({str(k) for k in keys}), ensure_ascii=False)},
                    _TAB_FIELDS, "tab_sig", "tabs")

    def enforce(self, con: sqlite3.Connection, scan: Callable[[], list] | None = None,
                macs: Callable[[], list] | None = None) -> AccessResult:
        """May the tool run on this computer / in this network? Creates the MAC binding at the first start."""
        a = self.load_access(con)
        app = self.cfg.app_name
        if not a.present:
            return AccessResult(True)
        if not a.valid:
            return AccessResult(False, "The access settings are invalid (changed outside the Admin dialog). "
                                       f"{app} cannot start - ask the admin.")
        bound_now = False
        if a.mac_on:
            cur = {norm_mac(m) for m in (macs or physical_macs)()} - {""}
            if not a.macs:
                if not cur:
                    return AccessResult(False, "The MAC address of this computer could not be read, so the "
                                               "computer binding cannot be set up. Ask the admin.")
                a.macs, a.mac_first = sorted(cur), self._now().isoformat(timespec="seconds")
                self._save_access(con, a)
                bound_now = True
            elif not cur & set(a.macs):
                return AccessResult(False, f"{app} is bound to another computer (MAC address) and may not run on this "
                                           "one. Ask the admin to delete the computer binding.")
        active: list[NetInfo] = []
        if a.net_on:
            try:
                active = list((scan or scan_networks)())
            except Exception:
                active = []
            yes = {n.get("key") for n in a.nets if n.get("allowed")}
            if not any(n.key in yes for n in active):
                where = "; ".join(f"{n.key}" + (f" ({n.name})" if n.name else "") for n in active) or "no network found"
                return AccessResult(False, f"{app} may not run in the current network: {where}.\n"
                                           "Only networks released by the admin are allowed.", active, bound_now)
        return AccessResult(True, "", active, bound_now)

    def require_access(self, con: sqlite3.Connection, **kw) -> None:
        """For the command line: raises PermissionError with the reason when the tool may not run here."""
        r = self.enforce(con, **kw)
        if not r.ok:
            raise PermissionError(r.reason)


# ======================================================================================================
# GUI (PySide6) - optional
# ======================================================================================================
try:
    from PySide6.QtCore import Qt
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtWidgets import (QApplication, QCheckBox, QDialog, QDialogButtonBox, QGroupBox, QHBoxLayout,
                                   QHeaderView, QLabel, QLineEdit, QMessageBox, QPushButton, QRadioButton, QSpinBox,
                                   QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget)
    HAS_QT = True
except ImportError:                                           # logic-only use (CLI, tests, servers)
    HAS_QT = False

if HAS_QT:
    def ask_password(parent, title: str = "Admin", label: str = "Password:") -> str | None:
        """Password prompt whose input is always masked (****). Returns None when cancelled."""
        dlg = QDialog(parent)
        dlg.setWindowTitle(title)
        dlg.setWindowFlag(Qt.WindowContextHelpButtonHint, False)
        lay = QVBoxLayout(dlg)
        lay.addWidget(QLabel(label))
        edit = QLineEdit()
        edit.setEchoMode(QLineEdit.EchoMode.Password)
        edit.setInputMethodHints(Qt.ImhHiddenText | Qt.ImhNoPredictiveText | Qt.ImhNoAutoUppercase)
        edit.setMinimumWidth(280)
        lay.addWidget(edit)
        box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        box.accepted.connect(dlg.accept)
        box.rejected.connect(dlg.reject)
        lay.addWidget(box)
        edit.setFocus()
        return edit.text() if dlg.exec() == QDialog.Accepted else None

    class AdminDialog(QDialog):
        """Password protected admin area: tab "Licence" and tab "Access" (networks, computer binding)."""
        failures = 0                                          # wrong passwords in this session
        _COLS = ["Allowed", "Network", "Name", "Adapter", "IP", "Gateway", "Active now"]

        def __init__(self, sec: Security, con: sqlite3.Connection, parent=None,
                     log: Callable[[str, str], None] | None = None, on_change: Callable[[], None] | None = None,
                     tab_choices: list[tuple[str, str]] | None = None):
            super().__init__(parent)
            self.sec, self.con, self._log, self._changed = sec, con, log, on_change
            self._tab_choices = list(tab_choices or [])         # [(key, title)] of the tabs the admin may lock
            self.setWindowTitle(f"Admin - {sec.cfg.app_name}")
            self.setWindowFlag(Qt.WindowContextHelpButtonHint, False)
            self.resize(780, 620)
            outer = QVBoxLayout(self)
            tabs = QTabWidget()
            outer.addWidget(tabs)
            tabs.addTab(self._licence_tab(), "Licence")
            tabs.addTab(self._access_tab(), "Access (network / computer)")
            if self._tab_choices:
                tabs.addTab(self._lock_tab(), "Tabs")
            b_close = QPushButton("Close")
            b_close.clicked.connect(self.accept)
            row = QHBoxLayout()
            row.addStretch(1)
            row.addWidget(b_close)
            outer.addLayout(row)
            self._load_lic()
            self._load_access()

        # ---- password ----------------------------------------------------------------------------
        @classmethod
        def ask(cls, sec: Security, parent=None) -> bool:
            if cls.failures >= 5:
                QMessageBox.warning(parent, "Admin", "Too many wrong passwords. Restart the tool.")
                return False
            pw = ask_password(parent, "Admin")
            if pw is None:
                return False
            if not sec.check_password(pw):
                cls.failures += 1
                QMessageBox.warning(parent, "Admin", "Wrong password.")
                return False
            return True

        def _note(self, msg: str, level: str = "WARN") -> None:
            if self._log:
                self._log(msg, level)

        def _notify(self) -> None:
            if self._changed:
                self._changed()

        # ---- tab: licence ------------------------------------------------------------------------
        def _licence_tab(self) -> QWidget:
            c = self.sec.cfg
            page = QWidget()
            lay = QVBoxLayout(page)
            self.now = QLabel()
            self.now.setWordWrap(True)
            lay.addWidget(self.now)
            g1 = QGroupBox(f"{c.unit.capitalize()} written per write run")
            l1 = QVBoxLayout(g1)
            self.r_trial = QRadioButton(f"Trial (default, max. {c.trial_limit})")
            self.r_num = QRadioButton("Number (full version, max.):")
            self.r_all = QRadioButton(f"ALL {c.unit} (full version)")
            self.n_pos = QSpinBox()
            self.n_pos.setRange(1, 10_000_000)
            self.n_pos.setValue(500)
            row = QHBoxLayout()
            row.addWidget(self.r_num)
            row.addWidget(self.n_pos)
            row.addStretch(1)
            for w in (self.r_trial, None, self.r_all):
                if w is None:
                    l1.addLayout(row)
                else:
                    l1.addWidget(w)
            lay.addWidget(g1)
            g2 = QGroupBox("Time limit (optional)")
            l2 = QVBoxLayout(g2)
            self.t_none = QRadioButton("No time limit")
            self.t_starts = QRadioButton("First start plus further starts:")
            self.t_days = QRadioButton(f"Days after the first start (1-{c.max_days}):")
            self.n_starts = QSpinBox()
            self.n_starts.setRange(1, 99)
            self.n_starts.setValue(c.default_extra_starts)
            self.n_days = QSpinBox()
            self.n_days.setRange(1, c.max_days)
            self.n_days.setValue(c.max_days)
            r1, r2 = QHBoxLayout(), QHBoxLayout()
            r1.addWidget(self.t_starts)
            r1.addWidget(self.n_starts)
            r1.addStretch(1)
            r2.addWidget(self.t_days)
            r2.addWidget(self.n_days)
            r2.addStretch(1)
            l2.addWidget(self.t_none)
            l2.addLayout(r1)
            l2.addLayout(r2)
            hint = QLabel("After the limit the tool cannot write any more. Everything that does not change data keeps "
                          "working. Saving restarts the counters.")
            hint.setWordWrap(True)
            l2.addWidget(hint)
            lay.addWidget(g2)
            lay.addStretch(1)
            b = QPushButton("Save licence")
            b.clicked.connect(self._save_lic)
            row = QHBoxLayout()
            row.addStretch(1)
            row.addWidget(b)
            lay.addLayout(row)
            return page

        def _load_lic(self) -> None:
            raw = self.sec.load_raw(self.con)
            stt = self.sec.evaluate(raw)
            self.now.setText(f"Current: <b>{stt.badge}</b><br>{stt.detail}")
            lim = str(raw.get("lic_limit", ""))
            (self.r_all if lim == ALL else self.r_num if lim.isdigit() else self.r_trial).setChecked(True)
            if lim.isdigit():
                self.n_pos.setValue(int(lim))
            mode = raw.get("lic_mode", "none")
            (self.t_starts if mode == "starts" else self.t_days if mode == "days" else self.t_none).setChecked(True)
            if mode == "starts":
                self.n_starts.setValue(int(raw.get("lic_value") or self.sec.cfg.default_extra_starts))
            if mode == "days":
                self.n_days.setValue(int(raw.get("lic_value") or self.sec.cfg.max_days))

        def _save_lic(self) -> None:
            lim = ALL if self.r_all.isChecked() else (str(self.n_pos.value()) if self.r_num.isChecked() else None)
            mode, val = ("starts", self.n_starts.value()) if self.t_starts.isChecked() else \
                        ("days", self.n_days.value()) if self.t_days.isChecked() else ("none", 0)
            try:
                self.sec.save(self.con, lim, mode, val)
            except ValueError as e:
                QMessageBox.warning(self, "Admin", str(e))
                return
            self._note("Licence settings changed by the admin")
            self._load_lic()
            self._notify()

        # ---- tab: tab lock -----------------------------------------------------------------------
        def _lock_tab(self) -> QWidget:
            page = QWidget()
            lay = QVBoxLayout(page)
            hint = QLabel("Tick the tabs that are not reachable for normal users. A locked tab does not open; the user "
                          "sees a short message instead. Workspace Hub and Help stay open (the Admin button is in Help).")
            hint.setWordWrap(True)
            lay.addWidget(hint)
            locked = self.sec.load_locked_tabs(self.con)
            self._lock_boxes: dict[str, QCheckBox] = {}
            for key, title in self._tab_choices:
                c = QCheckBox(title)
                c.setChecked(key in locked)
                self._lock_boxes[key] = c
                lay.addWidget(c)
            lay.addStretch(1)
            b = QPushButton("Save tab settings")
            b.clicked.connect(self._save_locks)
            row = QHBoxLayout()
            row.addStretch(1)
            row.addWidget(b)
            lay.addLayout(row)
            return page

        def _save_locks(self) -> None:
            self.sec.save_locked_tabs(self.con, [k for k, c in self._lock_boxes.items() if c.isChecked()])
            self._note("Tab lock changed by the admin")
            self._notify()

        # ---- tab: access -------------------------------------------------------------------------
        def _access_tab(self) -> QWidget:
            page = QWidget()
            lay = QVBoxLayout(page)
            g1 = QGroupBox("Network restriction")
            l1 = QVBoxLayout(g1)
            self.c_net = QCheckBox("The tool may only run in networks marked 'Allowed'")
            l1.addWidget(self.c_net)
            hint = QLabel("Scan the networks of this computer, tick the networks in which the tool may run, then save. "
                          "The tool starts when at least one network that is active at the start is allowed; "
                          "otherwise it shows an error message and closes.")
            hint.setWordWrap(True)
            l1.addWidget(hint)
            self.tbl = QTableWidget(0, len(self._COLS))
            self.tbl.setHorizontalHeaderLabels(self._COLS)
            self.tbl.verticalHeader().setVisible(False)
            self.tbl.setEditTriggers(QTableWidget.NoEditTriggers)
            self.tbl.setSelectionBehavior(QTableWidget.SelectRows)
            self.tbl.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
            self.tbl.horizontalHeader().setStretchLastSection(True)
            l1.addWidget(self.tbl)
            row = QHBoxLayout()
            b_scan = QPushButton("Scan networks")
            b_scan.clicked.connect(self._scan)
            b_rm = QPushButton("Remove selected")
            b_rm.clicked.connect(self._remove_rows)
            b_clear = QPushButton("Delete restriction")
            b_clear.clicked.connect(self._clear_nets)
            for b in (b_scan, b_rm, b_clear):
                row.addWidget(b)
            row.addStretch(1)
            l1.addLayout(row)
            lay.addWidget(g1, 1)
            g2 = QGroupBox("Computer binding (MAC address)")
            l2 = QVBoxLayout(g2)
            self.c_mac = QCheckBox("Bind the tool to the computer of the first start (MAC address)")
            l2.addWidget(self.c_mac)
            self.l_mac = QLabel()
            self.l_mac.setWordWrap(True)
            l2.addWidget(self.l_mac)
            row = QHBoxLayout()
            b_del = QPushButton("Delete binding")
            b_del.clicked.connect(self._clear_mac)
            row.addWidget(b_del)
            row.addStretch(1)
            l2.addLayout(row)
            lay.addWidget(g2)
            b = QPushButton("Save access settings")
            b.clicked.connect(self._save_access)
            row = QHBoxLayout()
            row.addStretch(1)
            row.addWidget(b)
            lay.addLayout(row)
            self._active_keys: set[str] = set()
            return page

        def _add_row(self, key: str, name: str, alias: str, ip: str, gw: str, allowed: bool, active: bool) -> None:
            r = self.tbl.rowCount()
            self.tbl.insertRow(r)
            chk = QTableWidgetItem()
            chk.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
            chk.setCheckState(Qt.Checked if allowed else Qt.Unchecked)
            self.tbl.setItem(r, 0, chk)
            for i, t in enumerate((key, name, alias, ip, gw, "yes" if active else "-"), start=1):
                it = QTableWidgetItem(t)
                it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
                self.tbl.setItem(r, i, it)

        def _rows(self) -> dict:
            out = {}
            for r in range(self.tbl.rowCount()):
                key = self.tbl.item(r, 1).text()
                out[key] = {"allowed": self.tbl.item(r, 0).checkState() == Qt.Checked,
                            "name": self.tbl.item(r, 2).text(), "alias": self.tbl.item(r, 3).text(),
                            "ip": self.tbl.item(r, 4).text(), "gw": self.tbl.item(r, 5).text()}
            return out

        def _fill(self, rows: dict, active: set) -> None:
            self.tbl.setRowCount(0)
            for key in sorted(rows):
                d = rows[key]
                self._add_row(key, d.get("name", ""), d.get("alias", ""), d.get("ip", ""), d.get("gw", ""),
                              d.get("allowed", False), key in active)

        def _load_access(self) -> None:
            a = self.sec.load_access(self.con)
            self.c_net.setChecked(a.net_on)
            rows = {n["key"]: {"allowed": bool(n.get("allowed")), "name": n.get("name", "")} for n in a.nets}
            self._fill(rows, self._active_keys)
            self.c_mac.setChecked(a.mac_on)
            if not a.valid:
                self.l_mac.setText("<b>Access settings are invalid</b> (changed outside this dialog). Save to repair.")
            elif a.macs:
                self.l_mac.setText(f"Bound to: <b>{', '.join(a.macs)}</b><br>since {a.mac_first}")
            else:
                self.l_mac.setText("Not bound yet. The MAC addresses of this computer are read at the next start "
                                   "when the option is on.")

        def _scan(self) -> None:
            QGuiApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                found = scan_networks()
            finally:
                QGuiApplication.restoreOverrideCursor()
            rows = self._rows()
            self._active_keys = {n.key for n in found}
            for n in found:
                old = rows.get(n.key, {})
                rows[n.key] = {"allowed": old.get("allowed", False), "name": n.name, "alias": n.alias, "ip": n.ip,
                               "gw": n.gateway}
            self._fill(rows, self._active_keys)
            if not found:
                QMessageBox.information(self, "Admin", "No active network found.")

        def _remove_rows(self) -> None:
            for r in sorted({i.row() for i in self.tbl.selectedIndexes()}, reverse=True):
                self.tbl.removeRow(r)

        def _clear_nets(self) -> None:
            if QMessageBox.question(self, "Admin", "Delete the network restriction and the stored network list?") \
                    != QMessageBox.Yes:
                return
            self.sec.clear_networks(self.con)
            self._note("Network restriction deleted by the admin")
            self._load_access()

        def _clear_mac(self) -> None:
            if QMessageBox.question(self, "Admin", "Delete the computer binding? The tool then starts on any "
                                    "computer until the option is switched on again.") != QMessageBox.Yes:
                return
            self.sec.clear_mac_binding(self.con)
            self._note("Computer binding deleted by the admin")
            self._load_access()

        def _save_access(self) -> None:
            rows = self._rows()
            nets = [{"key": k, "name": d["name"], "allowed": d["allowed"]} for k, d in rows.items()]
            if self.c_net.isChecked():
                if not any(n["allowed"] for n in nets):
                    QMessageBox.warning(self, "Admin", "No network is marked 'Allowed' - the tool would not start "
                                        "anywhere. Scan the networks and tick at least one.")
                    return
                if self._active_keys and not any(n["allowed"] and n["key"] in self._active_keys for n in nets):
                    if QMessageBox.question(self, "Admin", "None of the networks active on this computer is allowed. "
                                            "The tool will not start here after the next restart. Save anyway?") \
                            != QMessageBox.Yes:
                        return
            try:
                self.sec.save_networks(self.con, self.c_net.isChecked(), nets)
                self.sec.set_mac_binding(self.con, self.c_mac.isChecked())
            except ValueError as e:
                QMessageBox.warning(self, "Admin", str(e))
                return
            self._note("Access settings changed by the admin")
            self._load_access()
            self._notify()

    def guard_startup(sec: Security, con: sqlite3.Connection, parent=None,
                      log: Callable[[str, str], None] | None = None) -> bool:
        """GUI start check. Shows the reason when the tool may not run here; the Admin button lets the admin change
        the access settings (password). Returns True when the tool may continue."""
        if QApplication.instance() is None:
            raise RuntimeError("guard_startup needs a QApplication")
        while True:
            r = sec.enforce(con)
            if r.ok:
                if r.bound_now and log:
                    log("Computer binding created at this start", "WARN")
                return True
            if log:
                log(f"ACCESS DENIED: {r.reason}", "ERROR")
            box = QMessageBox(QMessageBox.Critical, f"{sec.cfg.app_name} - not permitted", r.reason, parent=parent)
            b_admin = box.addButton("Admin ...", QMessageBox.ActionRole)
            box.addButton("Close", QMessageBox.RejectRole)
            box.exec()
            if box.clickedButton() is not b_admin:
                return False
            if AdminDialog.ask(sec, parent):
                AdminDialog(sec, con, parent, log=log).exec()


# ======================================================================================================
# helper for new tools:  python security.py --new-secrets "password"
# ======================================================================================================
def new_secrets(password: str, iterations: int = 200_000) -> dict:
    salt = secrets.token_hex(8)
    h = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode(), iterations).hex()
    return {"pw_salt": salt, "pw_hash": h, "key": secrets.token_hex(16), "pw_iter": iterations}


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--new-secrets":
        d = new_secrets(sys.argv[2])
        print(f'pw_salt="{d["pw_salt"]}",\npw_hash="{d["pw_hash"]}",\nkey=bytes.fromhex("{d["key"]}"),')
    else:
        print(__doc__)
