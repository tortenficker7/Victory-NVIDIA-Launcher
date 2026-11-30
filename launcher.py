"""Victory launcher: set up the NVIDIA fork, keep it updated from GitHub, start it."""

from __future__ import annotations

import json
import math
import os
import queue
import shutil
import subprocess
import sys
import threading
import time
import traceback
import urllib.error
import webbrowser
import zipfile
from datetime import datetime
from pathlib import Path

import tkinter as tk
import tkinter.font as tkfont
from tkinter import filedialog, messagebox, ttk

from i18n import LANG, tr
from backend import (
    CARGO,
    CHECK_MS,
    DEFAULTS,
    HOME,
    LOCAL_ZIP,
    MENU_FILE,
    PLAY_LOGS,
    REPO,
    PreloadProgress,
    PreloadWatcher,
    REPO_PAGE,
    VICTORY_HOME,
    cargo_build_running,
    cargo_command,
    child_pids,
    download_zip,
    ensure_bindings_file,
    export_save,
    extract_source,
    find_executable,
    apply_launcher_update,
    download_launcher,
    github_head,
    github_news,
    github_release,
    launcher_head,
    has_amd_files,
    has_nvidia_files,
    inside_repo,
    install_release,
    kill_tree,
    quiet_children,
    restore_errors,
    silence_process,
    list_saves,
    load_settings,
    log_line,
    newest_play_log,
    DLSS_TO_S_RES,
    LAUNCHER_VERSION,
    PERFORMANCE_PRESETS,
    S_RES_TO_DLSS,
    play_command,
    play_env,
    place_release,
    playable_minutes,
    preload_command,
    read_menu,
    relative_time,
    release_exe,
    runner_exe,
    save_place,
    save_settings,
    stage_save,
    short_sha,
    sync_file_overrides,
    toml_string,
    victory_exe,
    write_menu,
    write_victory_toml,
)

FONT = "Segoe UI"
FONT_SEMI = "Segoe UI Semibold"
FONT_BLACK = "Segoe UI Black"

BG = "#0e0716"
SURFACE = "#190d27"
SURFACE_HI = "#221335"
FIELD = "#0b0512"
BORDER = "#34204d"
TEXT = "#f7f0ff"
MUTED = "#b6a3d0"
FAINT = "#7c6997"
PINK = "#ff2e88"
PINK_HI = "#ff5aa2"
ORANGE = "#ff8c42"
YELLOW = "#ffd166"
TEAL = "#2ee6d6"
OK = "#3ddc97"
WARN = "#ffb547"
BAD = "#ff5470"

SUNSET = ("#2b0b4d", "#8a1a7c", "#e0246f", "#ff7a3d")
BUTTON_STOPS = (PINK, ORANGE)
BUTTON_STOPS_HI = (PINK_HI, "#ffa266")

CONSOLE_TEXT = {
    "series-x": tr("Große Konsole: mehr Details."),
    "series-s": tr("Kleine Konsole (intern 1280x720): schneller, weicher, braucht weniger Grafikspeicher."),
}
RES_TEXT = {
    "1440": tr("Bild und Szene in 2560x1440."),
    "1080to1440": tr("Szene in 1920x1080, vom Spiel auf 1440p hochgerechnet. Mehr FPS."),
    "4k": tr("Die normale 4K-Ausgabe des Spiels."),
}
S_RES_TEXT = {
    "1080": tr("Rendert in 1920×1080 (DLAA). Bild auf dem Bildschirm bleibt 1920×1080. Braucht DLSS."),
    "720": tr("Rendert in 1280×720 (Qualität / eigenes Spiel). Bild bleibt 1920×1080."),
    "626": tr("Rendert in 1113×626 (ausgewogen). Bild bleibt 1920×1080. Braucht DLSS."),
    "540": tr("Rendert in 960×540 (am schnellsten). Bild bleibt 1920×1080. Braucht DLSS."),
}
MEMORY_TEXT = tr(
    "Senkt RAM/VRAM: ungenutzte Textur-Slots freigeben, alte Command-Allocator ersetzen, kleine Buffer teilen. In victory.exe standardmäßig an."
)
DLSS_TEXT = tr("Ersetzt die Hochskalierung des Spiels. Braucht die NVIDIA-Dateien.")
FRAMEGEN_TEXT = tr("Zusätzliche Bilder pro berechnetem Bild. Braucht DLSS. Auch im Spiel per F1 umschaltbar.")
FG_TYPE_TEXT = {
    "auto": tr("DLSS Frame Generation, wo die Karte sie kann (RTX 40 und neuer), sonst AMD FSR 3."),
    "dlss": tr("Nur DLSS Frame Generation (RTX 40 und neuer, oder RTX 20/30 mit MFG Unlocker)."),
    "fsr": tr("AMD FSR 3 für ältere Karten: höchstens 2×, braucht die AMD-Dateien und DLSS-Hochskalierung."),
}
FPS_TEXT = tr("Obergrenze für die Bildrate. 30 ist die eigene Rate des Spiels.")
DLSS_PRESET_TEXT = tr("Welches DLSS-Modell benutzt wird. Standard lässt NVIDIA entscheiden.")
WATER_TEXT = tr("Das gekachelte Licht auf dem Wasser. Aus, falls es Probleme macht.")
MFG_TEXT = tr("Fremd-Mod (github.com/dashdogy/MFG-Unlocker), schaltet DLSS Frame Generation auf RTX 20 und 30 frei. Wird beim Start einmal heruntergeladen. Im Spiel: Rücktaste öffnet sein Menü.")
MNK_TEXT = tr(
    "Maus und Tastatur statt Controller. F1 → MOUSE AND KEYBOARD → An, dann neu starten. "
    "Im F1-Menü ist die Maus frei (Kamera pausiert); Belegungen unter F1 → KEY BINDINGS oder in bindings.ini (sofort wirksam)."
)
MOUSE_CAPTURE_TEXT = tr("Maus im Spielfenster halten. Mit MnK oft an; solange F1 offen ist, bleibt die Maus frei.")
IME_TEXT = tr("Erzwingt englisches Tastaturlayout (hilft bei AZERTY und ähnlichen Layouts).")
FPS_LINE_TEXT = tr("Kleine FPS-Anzeige oben im Bild.")
PANEL_TEXT = tr("Statistik-Panel (auch per F3 umschaltbar).")
TEARING_TEXT = tr("Bilder sofort zeigen statt auf den Bildschirm-Refresh zu warten. Aus = etwas glatter, oft etwas weniger FPS.")
FRAMEGEN_READY_TEXT = tr("Frame Generation vorbereiten, aber aus lassen — im F1 während der Session umschaltbar. Kostet FPS. Nur nötig, wenn du FG live anschalten willst.")
AMBIENT_TEXT = tr("Ersatz-Licht ohne Raytracing. Aus = kein Schätzwert.")
SPECULAR_TEXT = tr("Geschätzte Spiegelungen. Aus schaltet die Schätzung ab.")
FOG_TEXT = tr("Obergrenze für den Nebel. Keine = ohne Cap.")
BVH_TEXT = tr("Raytracing der Engine (ab v2026.11.29 deutlich schneller). Kostet FPS; braucht Neustart.")
WAVE_FOLDED_TEXT = tr(
    "Wave64-Folding für Compute-Shader. Auto = nur wo nötig (weniger Baum-Flimmern). "
    "Aus = schneller, kann Bäume flimmern lassen. Alle = korrekt, aber langsamer. Braucht Neustart und oft neuen Shader-Cache."
)
LEAVE_OUT_TEXT = tr("Hitzeflimmern und Decal-Defrag weglassen (schneller) oder mitlaufen lassen (langsamer, Schlieren).")
SOFT_VIEWS_TEXT = tr("Weichere Speicher-Views: weniger Hänger bei Cuts, etwas anderer Sync-Pfad.")
EARLY_DEPTH_TEXT = tr("Früher Tiefentest wie auf der Konsole. Aus kann Bild/Fehler ändern.")
WC_NO_BACK_TEXT = tr("Große Copy-backs überspringen — oft mehr FPS, selten Sichtfehler.")
TEX_NO_WAIT_TEXT = tr("Texturen nicht auf Remap warten. Kann kurz alte Mips zeigen, spart Wartezeit.")
RELAY_TEXT = tr("Relay-Stufe (0 aus … 2 voll). Mehr = oft schneller, aggressiver.")
CARD_STEPS_TEXT = tr("Karten-Schritte für Vergleiche/Kopien (0 aus … 2).")
INDIRECT_TEXT = tr("Indirect-Batch (0 aus … 2). Beeinflusst Mesh/Compute-Submission.")
CARD_BUF_TEXT = tr("Ab welcher Buffer-Größe Vergleiche auf der Karte laufen.")
PORT_CONST_TEXT = tr("Konstanten-Heap an Ort und Stelle. Experimentell.")
THIN_TEXT = tr("Dünne Command-Listen. Mehr Tempo, Köpfe können fehlen.")
JOIN_TEXT = tr("Teile zusammenführen (8 an). Aus = 1, weniger Zusammenführung.")
ASYNC_SUB_TEXT = tr("Async Submit — hilft Frame-Gen ohne Thin. Braucht Neustart.")
LEAVE_OUT_ON = "02384a60fda6f2d0,731a39171b568298"
RUNNER_TEXT = {
    "release": tr("Die fertige victory.exe aus deinem Spielordner. Kein Bauen nötig."),
    "built": tr("Aus dem neuesten Quellcode selbst gebaut. Nur nötig, wenn du Fixes willst, die noch in keiner Release sind."),
}


def lerp(a: str, b: str, t: float) -> str:
    ar, ag, ab = int(a[1:3], 16), int(a[3:5], 16), int(a[5:7], 16)
    br, bg, bb = int(b[1:3], 16), int(b[3:5], 16), int(b[5:7], 16)
    return "#%02x%02x%02x" % (
        round(ar + (br - ar) * t),
        round(ag + (bg - ag) * t),
        round(ab + (bb - ab) * t),
    )


def gradient(stops, t: float) -> str:
    t = max(0.0, min(1.0, t))
    span = len(stops) - 1
    index = min(int(t * span), span - 1)
    return lerp(stops[index], stops[index + 1], t * span - index)


def _rgb(color: str) -> tuple[int, int, int]:
    return int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)


def _mix_rgb(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        int(a[0] + (b[0] - a[0]) * t),
        int(a[1] + (b[1] - a[1]) * t),
        int(a[2] + (b[2] - a[2]) * t),
    )


# One image instead of a line per pixel: smooth on screen, and cheap to show again.
_IMAGES: dict = {}
LAST_SCROLL = 0.0


def hstrip(stops, width: int, height: int = 1) -> tk.PhotoImage:
    width, height = max(1, int(width)), max(1, int(height))
    key = (stops, width, height)
    hit = _IMAGES.get(key)
    if hit is not None:
        return hit
    rgbs = [_rgb(color) for color in stops]
    span = len(rgbs) - 1
    row = bytearray(width * 3)
    for x in range(width):
        pos = (x / max(1, width - 1)) * span
        index = min(int(pos), span - 1)
        red, green, blue = _mix_rgb(rgbs[index], rgbs[index + 1], pos - index)
        row[x * 3 : x * 3 + 3] = bytes((red, green, blue))
    image = tk.PhotoImage(data=b"P6\n%d 1\n255\n" % width + bytes(row), format="PPM")
    if height > 1:
        image = image.zoom(1, height)
    _IMAGES[key] = image
    return image


def _header_image(w: int, h: int, shift: float) -> tk.PhotoImage:
    q = round(max(0.0, min(0.14, shift)) * 40) / 40
    key = ("hdr", w, h, q)
    hit = _IMAGES.get(key)
    if hit is not None:
        return hit
    rgbs = [_rgb(color) for color in SUNSET]
    span = len(rgbs) - 1
    row = bytearray(w * 3)
    for x in range(w):
        pos = min(1.0, (x / w) * 0.86 + q) * span
        index = min(int(pos), span - 1)
        red, green, blue = _mix_rgb(rgbs[index], rgbs[index + 1], pos - index)
        row[x * 3 : x * 3 + 3] = bytes((red, green, blue))
    step = w * 3
    buf = bytearray(h * step)
    for y in range(h):
        buf[y * step : (y + 1) * step] = row
    bg = _rgb(BG)
    for y in range(max(0, h - 26), h):
        t = ((y - (h - 26)) / 26) * 0.9
        base = y * step
        for x in range(0, step, 3):
            o = base + x
            buf[o] = int(buf[o] + (bg[0] - buf[o]) * t)
            buf[o + 1] = int(buf[o + 1] + (bg[1] - buf[o + 1]) * t)
            buf[o + 2] = int(buf[o + 2] + (bg[2] - buf[o + 2]) * t)
    cx, cy, rad = w - 170, h + 18, 96.0
    sun = (_rgb(YELLOW), _rgb(ORANGE), _rgb(PINK))
    r2 = rad * rad
    for y in range(max(0, int(cy - rad)), h):
        dy = y - cy
        span_x = math.sqrt(max(0.0, r2 - dy * dy))
        for x in range(max(0, int(cx - span_x)), min(w, int(cx + span_x) + 1)):
            dx = x - cx
            dist = math.sqrt(dx * dx + dy * dy)
            if dist > rad + 0.8:
                continue
            t = min(1.0, max(0.0, (y - (cy - rad)) / rad))
            col = _mix_rgb(sun[0], sun[1], t * 2) if t < 0.5 else _mix_rgb(sun[1], sun[2], (t - 0.5) * 2)
            cover = 1.0 if dist <= rad - 1.0 else max(0.0, (rad + 0.8 - dist) / 1.8)
            o = y * step + x * 3
            buf[o] = int(buf[o] + (col[0] - buf[o]) * cover)
            buf[o + 1] = int(buf[o + 1] + (col[1] - buf[o + 1]) * cover)
            buf[o + 2] = int(buf[o + 2] + (col[2] - buf[o + 2]) * cover)
    image = tk.PhotoImage(data=b"P6\n%d %d\n255\n" % (w, h) + bytes(buf), format="PPM")
    _IMAGES[key] = image
    return image


_MASKS: dict = {}


def _round_mask(w: int, h: int, radius: float) -> bytes:
    key = (w, h, round(radius, 1))
    hit = _MASKS.get(key)
    if hit is not None:
        return hit
    cover = bytearray(w * h)
    for y in range(h):
        py = y + 0.5
        for x in range(w):
            px = x + 0.5
            ix = min(max(px, radius), w - radius)
            iy = min(max(py, radius), h - radius)
            dist = math.hypot(px - ix, py - iy)
            if dist <= radius - 0.7:
                cover[y * w + x] = 255
            elif dist < radius + 0.6:
                cover[y * w + x] = int(max(0.0, (radius + 0.6 - dist) / 1.3) * 255)
    _MASKS[key] = bytes(cover)
    return _MASKS[key]


def _grad_rgb(stops: tuple[tuple[int, int, int], ...], t: float) -> tuple[int, int, int]:
    span = len(stops) - 1
    pos = max(0.0, min(1.0, t)) * span
    index = min(int(pos), span - 1)
    return _mix_rgb(stops[index], stops[index + 1], pos - index)


def _button_image(w: int, h: int, radius: float, mix: float, sheen: float, enabled: bool, bg: str) -> tk.PhotoImage:
    """Rounded fill, cached. `sheen` is the highlight position, in coarse steps."""
    key = ("btn", w, h, round(radius, 1), round(mix, 1), round(sheen, 2), enabled, bg)
    hit = _IMAGES.get(key)
    if hit is not None:
        return hit
    mask = _round_mask(w, h, radius)
    ground = _rgb(bg)
    if enabled:
        left = tuple(_rgb(color) for color in BUTTON_STOPS)
        right = tuple(_rgb(color) for color in BUTTON_STOPS_HI)
        cols = []
        for x in range(w):
            along = x / max(1, w - 1)
            col = _mix_rgb(_grad_rgb(left, along), _grad_rgb(right, along), mix)
            band = abs(along - sheen)
            if band < 0.13:
                col = _mix_rgb(col, (255, 255, 255), 0.42 * (1 - band / 0.13))
            cols.append(col)
    else:
        flat = _rgb(SURFACE_HI)
        cols = [flat] * w
    buf = bytearray(w * h * 3)
    for i, amount in enumerate(mask):
        col = cols[i % w]
        k = amount / 255
        o = i * 3
        buf[o] = int(ground[0] + (col[0] - ground[0]) * k)
        buf[o + 1] = int(ground[1] + (col[1] - ground[1]) * k)
        buf[o + 2] = int(ground[2] + (col[2] - ground[2]) * k)
    image = tk.PhotoImage(data=b"P6\n%d %d\n255\n" % (w, h) + bytes(buf), format="PPM")
    _IMAGES[key] = image
    return image


def ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1 - (1 - t) ** 3


def glide(widget, key: str, duration: float, on_frame) -> None:
    """Moves `on_frame` from 0 to 1, eased. A new glide with the same key replaces the old one."""
    token = object()
    glides = getattr(widget, "_glides", None)
    if glides is None:
        widget._glides = glides = {}
    glides[key] = token
    started = time.monotonic()

    def step() -> None:
        if glides.get(key) is not token:
            return
        try:
            if not widget.winfo_exists():
                return
            on_frame(ease_out(min(1.0, (time.monotonic() - started) / duration if duration else 1.0)))
        except tk.TclError:
            return
        if glides.get(key) is token and time.monotonic() - started < duration:
            widget.after(16, step)

    step()


def rounded(x: float, y: float, w: float, h: float, r: float) -> list[float]:
    r = max(0.0, min(r, w / 2, h / 2))
    points: list[float] = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for step in range(17):
            a = math.radians(a0 + 90 * step / 16)
            points += [cx + r * math.cos(a), cy + r * math.sin(a)]
    return points


def hover_frame(widget, idle: str = BORDER, hot: str = "#7c4aa6") -> None:
    """The frame's border fades toward `hot` while the pointer is over it or its contents."""
    state = {"in": False, "color": idle}

    def check() -> None:
        try:
            if not widget.winfo_exists():
                return
            under = widget.winfo_containing(*widget.winfo_pointerxy())
        except tk.TclError:
            return
        inside = under is not None and (under == widget or str(under).startswith(str(widget) + "."))
        if inside == state["in"]:
            return
        state["in"] = inside
        start, end = state["color"], hot if inside else idle

        def frame(t: float, start: str = start, end: str = end) -> None:
            state["color"] = lerp(start, end, t)
            widget.configure(highlightbackground=state["color"])

        glide(widget, "border", 0.18, frame)

    widget.bind("<Enter>", lambda _e: widget.after(12, check), add="+")
    widget.bind("<Leave>", lambda _e: widget.after(12, check), add="+")


def friendly_cargo_line(line: str) -> str:
    text = line.strip()
    if text.startswith("Compiling "):
        return tr("Übersetze {name} …", name=text.split()[1])
    if text.startswith("Finished"):
        return tr("Fertig.")
    if text.startswith("Blocking waiting for file lock"):
        return tr("Wartet auf einen anderen Build …")
    if text.startswith("Downloaded") or text.startswith("Downloading"):
        return tr("Lade Rust-Pakete …")
    if text.startswith("Updating"):
        return tr("Aktualisiere Paketliste …")
    return ""


class HoverButton(tk.Label):
    KINDS = {
        "secondary": (SURFACE_HI, "#2e1a46", TEXT),
        "ghost": (SURFACE, SURFACE_HI, MUTED),
        "accent": (PINK, PINK_HI, "#ffffff"),
    }

    def __init__(self, parent, text, command, kind="secondary", **kw):
        self.base, self.hover, self.fg_color = self.KINDS[kind]
        super().__init__(
            parent,
            text=text,
            bg=self.base,
            fg=self.fg_color,
            font=(FONT_SEMI, 10),
            padx=kw.pop("padx", 16),
            pady=kw.pop("pady", 7),
            cursor="hand2",
            **kw,
        )
        self.command = command
        self.enabled = True
        self.tone = 0.0
        self.bind("<Enter>", lambda _e: self.enabled and self._tone(1.0))
        self.bind("<Leave>", lambda _e: self._tone(0.0))
        self.bind("<Button-1>", self._click)

    def _tone(self, target: float) -> None:
        start = self.tone

        def frame(t: float, start: float = start, target: float = target) -> None:
            self.tone = start + (target - start) * t
            if self.enabled:
                self.configure(bg=lerp(self.base, self.hover, self.tone))

        glide(self, "tone", 0.16, frame)

    def _click(self, _event) -> None:
        if self.enabled and self.command:
            self.command()

    def set_enabled(self, enabled: bool) -> None:
        self.enabled = enabled
        self.tone = 0.0
        self.configure(
            bg=self.base if enabled else SURFACE,
            fg=self.fg_color if enabled else FAINT,
            cursor="hand2" if enabled else "arrow",
        )


class GradientButton(tk.Canvas):
    def __init__(self, parent, text, command, width=220, height=50, font_size=13):
        super().__init__(
            parent,
            width=width,
            height=height,
            highlightthickness=0,
            bd=0,
            bg=parent.cget("bg"),
            cursor="hand2",
        )
        self.text = text
        self.command = command
        self.enabled = True
        self.mix = 0.0
        self.sheen = -0.5
        self.sheen_wait = 20
        self.font = (FONT_BLACK, font_size)
        self.bind("<Configure>", lambda _e: self.draw())
        self.bind("<Enter>", lambda _e: self._mix(1.0))
        self.bind("<Leave>", lambda _e: self._mix(0.0))
        self.bind("<Button-1>", self._click)
        self.after(320, self._sheen)

    def _mix(self, target: float) -> None:
        start = self.mix

        def frame(t: float, start: float = start, target: float = target) -> None:
            self.mix = start + (target - start) * t
            self.draw()

        glide(self, "mix", 0.18, frame)

    def _click(self, _event) -> None:
        if self.enabled and self.command:
            self.command()

    def _sheen(self) -> None:
        if self.enabled and self.winfo_width() > 4 and time.monotonic() - LAST_SCROLL > 0.12:
            if self.sheen_wait > 0:
                self.sheen_wait -= 1
            else:
                self.sheen += 0.05
                self.draw()
                if self.sheen > 1.45:
                    self.sheen = -0.5
                    self.sheen_wait = 75
        self.after(32, self._sheen)

    def set_state(self, text: str, enabled: bool) -> None:
        if text == self.text and enabled == self.enabled:
            return
        self.text = text
        self.enabled = enabled
        self.configure(cursor="hand2" if enabled else "arrow")
        self.draw()

    def draw(self) -> None:
        w, h = self.winfo_width(), self.winfo_height()
        if w < 4 or h < 4:
            return
        radius = min(14, h / 2)
        image = _button_image(w, h, radius, self.mix if self.enabled else 0.0, self.sheen, self.enabled, self.cget("bg"))
        self._hold = image
        if getattr(self, "_shape", None) is None:
            self._shape = self.create_image(0, 0, image=image, anchor="nw")
            self._shadow = self.create_text(w // 2 + 1, h // 2 + 2, text=self.text, font=self.font, fill="#5c0f35")
            self._label = self.create_text(w // 2, h // 2, text=self.text, font=self.font, fill="#ffffff")
        else:
            self.itemconfig(self._shape, image=image)
            self.coords(self._shadow, w // 2 + 1, h // 2 + 2)
            self.coords(self._label, w // 2, h // 2)
        fill = "#ffffff" if self.enabled else FAINT
        font = self.font if self.enabled else (FONT_SEMI, 10)
        self.itemconfig(self._label, text=self.text, fill=fill, font=font)
        self.itemconfig(self._shadow, text=self.text if self.enabled else "", font=font)
        self.tag_raise(self._shadow)
        self.tag_raise(self._label)


class Toggle(tk.Frame):
    def __init__(self, parent, variable: tk.BooleanVar, title: str, description: str = "", wrap=200, command=None):
        bg = parent.cget("bg")
        super().__init__(parent, bg=bg, cursor="hand2")
        self.variable = variable
        self.command = command
        self.switch = tk.Canvas(self, width=46, height=26, bg=bg, highlightthickness=0, bd=0, cursor="hand2")
        self.switch.grid(row=0, column=0, rowspan=2, sticky="n", padx=(0, 12), pady=(2, 0))
        title_label = tk.Label(self, text=title, bg=bg, fg=TEXT, font=(FONT_SEMI, 10), anchor="w", cursor="hand2")
        title_label.grid(row=0, column=1, sticky="w")
        widgets = [self, self.switch, title_label]
        if description:
            desc = tk.Label(
                self,
                text=description,
                bg=bg,
                fg=MUTED,
                font=(FONT, 9),
                justify="left",
                anchor="w",
                wraplength=wrap,
                cursor="hand2",
            )
            desc.grid(row=1, column=1, sticky="w")
            widgets.append(desc)
        for widget in widgets:
            widget.bind("<Button-1>", self._flip)
        self.pos = 1.0 if variable.get() else 0.0
        variable.trace_add("write", lambda *_: self._animate())
        self._paint()

    def _flip(self, _event=None) -> None:
        self.variable.set(not self.variable.get())
        if self.command:
            self.command()

    def _animate(self) -> None:
        start, target = self.pos, 1.0 if self.variable.get() else 0.0

        def frame(t: float, start: float = start, target: float = target) -> None:
            self.pos = start + (target - start) * t
            self._paint()

        glide(self.switch, "knob", 0.2, frame)

    def _paint(self) -> None:
        c = self.switch
        c.delete("all")
        track = lerp(BORDER, PINK, self.pos)
        knob = lerp(MUTED, "#ffffff", self.pos)
        c.create_oval(1, 1, 25, 25, fill=track, outline=track)
        c.create_oval(21, 1, 45, 25, fill=track, outline=track)
        c.create_rectangle(13, 1, 33, 26, fill=track, outline=track)
        x = 3 + 20 * self.pos
        c.create_oval(x, 3, x + 20, 23, fill=knob, outline="")


class Segmented(tk.Canvas):
    """One pill that slides to the chosen option."""

    H = 34

    def __init__(self, parent, variable: tk.StringVar, options):
        self.font = tkfont.Font(family=FONT_SEMI, size=9)
        self.options = list(options)
        self.widths = [self.font.measure(label) + 28 for _, label in self.options]
        self.pad = 3
        super().__init__(
            parent,
            width=sum(self.widths) + self.pad * 2,
            height=self.H,
            bg=parent.cget("bg"),
            highlightthickness=0,
            bd=0,
            cursor="hand2",
        )
        self.variable = variable
        self.shown = float(self._index(variable.get()))
        self.hover = -1
        variable.trace_add("write", lambda *_: self._slide())
        self.bind("<Button-1>", self._click)
        self.bind("<Motion>", self._motion)
        self.bind("<Leave>", lambda _e: self._set_hover(-1))
        self._paint()

    def _index(self, value: str) -> int:
        return next((i for i, (v, _) in enumerate(self.options) if v == value), 0)

    def _slide(self) -> None:
        start, target = self.shown, float(self._index(self.variable.get()))

        def frame(t: float, start: float = start, target: float = target) -> None:
            self.shown = start + (target - start) * t
            self._paint()

        glide(self, "pill", 0.24, frame)

    def _span(self, index: float) -> tuple[float, float]:
        index = max(0.0, min(len(self.widths) - 1, index))
        whole, frac = int(index), index - int(index)

        def left(n: int) -> float:
            return self.pad + sum(self.widths[:n])

        nxt = min(whole + 1, len(self.widths) - 1)
        return left(whole) + (left(nxt) - left(whole)) * frac, self.widths[whole] + (self.widths[nxt] - self.widths[whole]) * frac

    def _click(self, event) -> None:
        x = self.pad
        for index, width in enumerate(self.widths):
            if x <= event.x < x + width:
                self.variable.set(self.options[index][0])
                return
            x += width

    def _motion(self, event) -> None:
        x = self.pad
        for index, width in enumerate(self.widths):
            if x <= event.x < x + width:
                self._set_hover(index)
                return
            x += width
        self._set_hover(-1)

    def _set_hover(self, index: int) -> None:
        if index != self.hover:
            self.hover = index
            self._paint()

    def _paint(self) -> None:
        self.delete("all")
        w = int(self.cget("width"))
        self.create_polygon(rounded(0, 0, w, self.H, 11), fill="#12091c", outline="")
        if 0 <= self.hover < len(self.options) and abs(self.hover - self.shown) > 0.5:
            hx, hw = self._span(self.hover)
            self.create_polygon(rounded(hx, 3, hw, self.H - 6, 9), fill="#2a1840", outline="")
        px, pw = self._span(self.shown)
        self.create_polygon(rounded(px, 3, pw, self.H - 6, 9), fill=PINK, outline="")
        x = self.pad
        for index, (_, label) in enumerate(self.options):
            closeness = max(0.0, 1 - abs(index - self.shown))
            self.create_text(
                x + self.widths[index] / 2,
                self.H / 2,
                text=label,
                font=self.font,
                fill=lerp(MUTED, "#ffffff", closeness),
            )
            x += self.widths[index]


class Chip(tk.Frame):
    def __init__(self, parent, label: str):
        super().__init__(parent, bg=SURFACE, highlightthickness=1, highlightbackground=BORDER, padx=12, pady=8)
        self.dot = tk.Canvas(self, width=16, height=16, bg=SURFACE, highlightthickness=0, bd=0)
        self.dot.grid(row=0, column=0, rowspan=2, padx=(0, 8))
        tk.Label(self, text=label.upper(), bg=SURFACE, fg=FAINT, font=(FONT_SEMI, 8)).grid(row=0, column=1, sticky="w")
        self.value = tk.Label(self, text="…", bg=SURFACE, fg=TEXT, font=(FONT_SEMI, 10))
        self.value.grid(row=1, column=1, sticky="w")
        self.color = FAINT
        self.target = FAINT
        self.hot = False
        self.phase = 0.0
        self._pulsing = False
        self._paint()
        hover_frame(self)

    def set(self, text: str, color: str) -> None:
        if self.value.cget("text") != text:
            self.value.configure(text=text)
        if color == self.target:
            return
        start, self.target = self.color, color
        self.hot = color == WARN

        def frame(t: float, start: str = start, color: str = color) -> None:
            self.color = lerp(start, color, t)
            if not self.hot:
                self._paint()

        glide(self.dot, "color", 0.25, frame)
        if self.hot and not self._pulsing:
            self._pulsing = True
            self._pulse()

    def _pulse(self) -> None:
        if not self.hot:
            self._pulsing = False
            self._paint()
            return
        self.phase += 0.16
        self._paint(0.5 + 0.5 * math.sin(self.phase))
        self.after(50, self._pulse)

    def _paint(self, glow: float = 1.0) -> None:
        c = self.dot
        c.delete("all")
        if self.hot:
            ring = lerp(SURFACE, self.color, 0.25 + 0.55 * glow)
            radius = 5 + 2.4 * glow
            c.create_oval(8 - radius, 8 - radius, 8 + radius, 8 + radius, outline=ring, width=2)
        c.create_oval(4, 4, 12, 12, fill=self.color, outline="")


class ScrollFrame(tk.Frame):
    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self.canvas = tk.Canvas(self, bg=BG, highlightthickness=0, bd=0)
        self.bar = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview, style="Vice.Vertical.TScrollbar")
        self.inner = tk.Frame(self.canvas, bg=BG)
        self.window = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.canvas.configure(yscrollcommand=self.bar.set)
        self.canvas.pack(side="left", fill="both", expand=True)
        self.bar.pack(side="right", fill="y")
        self.inner.bind("<Configure>", lambda _e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.bind("<Configure>", lambda e: self.canvas.itemconfigure(self.window, width=e.width))
        self.bind_all("<MouseWheel>", self._wheel, add="+")

    def _wheel(self, event) -> None:
        global LAST_SCROLL
        if isinstance(event.widget, tk.Text):
            return
        try:
            if not str(event.widget).startswith(str(self)):
                return
        except Exception:
            return
        first, last = self.canvas.yview()
        if first <= 0.0 and last >= 1.0:
            return
        LAST_SCROLL = time.monotonic()
        self._wheel_left = getattr(self, "_wheel_left", 0) + event.delta
        while self._wheel_left >= 40:
            self.canvas.yview_scroll(-1, "units")
            self._wheel_left -= 40
        while self._wheel_left <= -40:
            self.canvas.yview_scroll(1, "units")
            self._wheel_left += 40


class Launcher:
    def __init__(self) -> None:
        self.settings = load_settings()
        self.events: queue.Queue = queue.Queue()
        self.busy = ""
        self.play_proc: subprocess.Popen | None = None
        self.pending_zip: Path | None = None
        self.pending_sha = ""
        self.pending_message = ""
        self.update_text = tr("Noch nicht geprüft")
        self.update_color = FAINT
        self.build_line = ""
        self.build_started_sha = ""
        self.release_text = ""
        self.dlss_proc: subprocess.Popen | None = None
        self.preload_proc: subprocess.Popen | None = None
        self.preload_child = 0
        self.preload = PreloadProgress()
        self.preload_began = 0.0
        self.preload_phase_began = 0.0
        self.preload_cancelled = False
        self.preload_result = (tr("Noch nicht vorgeladen"), "")
        self.preload_anim = 0.0
        self.preload_hover = None
        self.news: dict | None = None
        self.news_panel: tk.Frame | None = None
        self.news_unread_shown: set[str] = set()
        self.bell_key = None
        self.bell_pulse = 0
        self.bell_shown = None
        self.bell_pop_at = 0.0
        self.header_phase = 0.0
        self.anim = 0.0
        self._prog_band = None
        self.save_job = None
        self.normal_geometry = ""

        if not self.settings.get("built_sha") and self._any_exe() and self.settings.get("local_sha"):
            self.settings["built_sha"] = self.settings["local_sha"]
            save_settings(self.settings)

        self.root = tk.Tk()
        self.root.title(f"Victory | Launcher v{LAUNCHER_VERSION} | Made by T3KKR")
        self.root.configure(bg=BG)
        self.root.minsize(760, 480)
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self._set_icon()

        self._vars()
        self._style()
        self._build()
        self._place_release()
        self.apply_chrome(initial=True)
        self.refresh()
        self.root.after(100, self._drain)
        self.root.after(400, self._startup_update)
        self.root.after(CHECK_MS, self._schedule_update)
        self.root.after(700, self._tick)
        self.root.after(1500, self._fetch_news)
        self.root.bind("<Escape>", lambda _e: self.close_news())
        self.root.attributes("-alpha", 0.0)
        self.root.after(20, self._reveal)
        self.root.after(60, self._drift)

    # ---------- state ----------

    def _vars(self) -> None:
        s = self.settings
        self.game_dir = tk.StringVar(value=s["game_dir"])
        self.exe = tk.StringVar(value=s["exe"])
        self.cache_dir = tk.StringVar(value=s["cache_dir"])
        self.data_dir = tk.StringVar(value=s["data_dir"])
        self.runner = tk.StringVar(value=s["runner"])
        self.build = tk.StringVar(value=s["build"])
        self.auto_update = tk.BooleanVar(value=bool(s["auto_update"]))
        self.always_on_top = tk.BooleanVar(value=bool(s["always_on_top"]))
        self.overlay = tk.BooleanVar(value=bool(s["overlay"]))
        self.preload_then_play = tk.BooleanVar(value=bool(s["preload_then_play"]))
        self.slot_evict = tk.StringVar(value=s.get("slot_evict") or "")
        self.allocator_trim = tk.StringVar(value=s.get("allocator_trim") or "")
        self.budget_pack = tk.StringVar(value=s.get("budget_pack") or "")
        self.tearing = tk.StringVar(value=s.get("tearing") or "")
        self.framegen_ready = tk.StringVar(value="1" if s.get("framegen_ready") else "0")
        for var in (
            self.preload_then_play,
            self.game_dir,
            self.exe,
            self.cache_dir,
            self.data_dir,
            self.runner,
            self.build,
            self.auto_update,
            self.always_on_top,
            self.slot_evict,
            self.allocator_trim,
            self.budget_pack,
            self.tearing,
            self.framegen_ready,
        ):
            var.trace_add("write", lambda *_: self._changed())

        menu = read_menu()
        self.menu_vars = {key: tk.StringVar(value=value) for key, value in menu.items()}
        self.menu_loading = False
        self._menu_syncing = False
        self._menu_prev = {key: var.get() for key, var in self.menu_vars.items()}
        for var in self.menu_vars.values():
            var.trace_add("write", lambda *_: self._menu_changed())
        try:
            sync_file_overrides(
                {
                    "slot_evict": self.slot_evict.get(),
                    "allocator_trim": self.allocator_trim.get(),
                    "budget_pack": self.budget_pack.get(),
                    "tearing": self.tearing.get(),
                }
            )
        except OSError:
            pass

    def reload_menu(self) -> None:
        self.menu_loading = True
        try:
            for key, value in read_menu().items():
                self.menu_vars[key].set(value)
            self._menu_prev = {key: var.get() for key, var in self.menu_vars.items()}
        finally:
            self.menu_loading = False

    def _menu_changed(self) -> None:
        if self.menu_loading or self._menu_syncing:
            return
        if self.settings.get("performance_preset"):
            self.settings["performance_preset"] = ""
            try:
                save_settings(self.collect())
            except OSError:
                pass
        self._sync_series_s_picture()
        try:
            write_menu({key: var.get() for key, var in self.menu_vars.items()})
        except OSError as exc:
            self.write(tr("Spieleinstellungen nicht gespeichert: {exc}").format(exc=exc))
        self.refresh()

    def _sync_series_s_picture(self) -> None:
        """Keep Series S picture size and DLSS mode paired, as in victory.exe F1."""
        console = self.menu_vars["VICTORY_MENU_CONSOLE"].get()
        prev = getattr(self, "_menu_prev", {})
        s_res = self.menu_vars["VICTORY_MENU_S_RES"].get()
        dlss = self.menu_vars["VICTORY_MENU_DLSS"].get()
        if console != "series-s":
            self._menu_prev = {key: var.get() for key, var in self.menu_vars.items()}
            return
        prev_s = prev.get("VICTORY_MENU_S_RES")
        prev_d = prev.get("VICTORY_MENU_DLSS")
        self._menu_syncing = True
        try:
            if s_res != prev_s:
                mapped = S_RES_TO_DLSS.get(s_res)
                if mapped:
                    self.menu_vars["VICTORY_MENU_DLSS"].set(mapped)
            elif dlss != prev_d:
                if dlss == "off":
                    self.menu_vars["VICTORY_MENU_S_RES"].set("720")
                elif dlss in DLSS_TO_S_RES:
                    self.menu_vars["VICTORY_MENU_S_RES"].set(DLSS_TO_S_RES[dlss])
        finally:
            self._menu_syncing = False
        self._menu_prev = {key: var.get() for key, var in self.menu_vars.items()}

    def collect(self) -> dict:
        data = dict(self.settings)
        data.update(
            {
                "game_dir": self.game_dir.get().strip(),
                "exe": self.exe.get().strip(),
                "cache_dir": self.cache_dir.get().strip(),
                "data_dir": self.data_dir.get().strip(),
                "runner": self.runner.get().strip(),
                "build": self.build.get().strip(),
                "auto_update": bool(self.auto_update.get()),
                "always_on_top": bool(self.always_on_top.get()),
                "overlay": bool(self.overlay.get()),
                "preload_then_play": bool(self.preload_then_play.get()),
                "slot_evict": self.slot_evict.get(),
                "allocator_trim": self.allocator_trim.get(),
                "budget_pack": self.budget_pack.get(),
                "tearing": self.tearing.get(),
                "framegen_ready": self.framegen_ready.get() == "1",
                "performance_preset": self.settings.get("performance_preset") or "",
            }
        )
        return data

    def apply_preset(self, name: str) -> None:
        preset = PERFORMANCE_PRESETS.get(name)
        if not preset:
            return
        self.menu_loading = True
        self._menu_syncing = True
        try:
            for key, value in preset["menu"].items():
                if key in self.menu_vars:
                    self.menu_vars[key].set(value)
            launch = preset["launcher"]
            self.slot_evict.set(launch.get("slot_evict", ""))
            self.allocator_trim.set(launch.get("allocator_trim", ""))
            self.budget_pack.set(launch.get("budget_pack", ""))
            self.tearing.set(launch.get("tearing", ""))
            self.framegen_ready.set("1" if launch.get("framegen_ready") else "0")
            self.settings["performance_preset"] = name
            self._menu_prev = {key: var.get() for key, var in self.menu_vars.items()}
            write_menu({key: var.get() for key, var in self.menu_vars.items()})
            sync_file_overrides(self.collect())
            save_settings(self.collect())
        except OSError as exc:
            self.write(tr("Preset nicht gespeichert: {exc}").format(exc=exc))
            return
        finally:
            self.menu_loading = False
            self._menu_syncing = False
        for open_section in getattr(self, "_preset_expanders", ()):
            open_section()
        label = tr(preset["label"])
        self.write(tr("Preset „{name}“ übernommen.").format(name=label))
        self.refresh()
        messagebox.showinfo(
            "Victory",
            tr(
                "Preset „{name}“ ist aktiv.\n\n{blurb}\n\n"
                "Gesetzt: Grafik, Bildqualität, Engine & Tempo, Speicher/Present.\n"
                "Beim nächsten Start gelten die Werte. Feinschliff geht in den aufgeklappten Abschnitten."
            ).format(name=label, blurb=tr(preset["blurb"])),
        )

    def _changed(self) -> None:
        if self.save_job:
            self.root.after_cancel(self.save_job)
        self.save_job = self.root.after(400, self.save_now)
        self.refresh()

    def save_now(self) -> None:
        self.save_job = None
        data = self.collect()
        self.settings = data
        try:
            sync_file_overrides(data)
        except OSError as exc:
            self.write(tr("Spieleinstellungen nicht gespeichert: {exc}").format(exc=exc))
        save_settings(data)
        if (REPO / "Cargo.toml").is_file() and not any(
            inside_repo(data[k]) for k in ("game_dir", "exe", "cache_dir", "data_dir")
        ):
            write_victory_toml(data)

    def _any_exe(self) -> bool:
        return victory_exe("diag").is_file() or victory_exe("release").is_file()

    def _play_alive(self) -> bool:
        return self.play_proc is not None and self.play_proc.poll() is None

    # ---------- look ----------

    def _set_icon(self) -> None:
        icon = tk.PhotoImage(width=32, height=32)
        for y in range(32):
            row = []
            for x in range(32):
                d = math.hypot(x - 15.5, y - 17)
                if d <= 14 and not (y > 18 and (y // 3) % 2 == 0):
                    row.append(gradient((YELLOW, ORANGE, PINK), y / 31))
                else:
                    row.append(BG)
            icon.put("{" + " ".join(row) + "}", to=(0, y))
        self.icon = icon
        self.root.iconphoto(True, icon)

    def _style(self) -> None:
        style = ttk.Style(self.root)
        style.theme_use("clam")
        style.configure(
            "Vice.Vertical.TScrollbar",
            background=SURFACE_HI,
            troughcolor=BG,
            bordercolor=BG,
            lightcolor=SURFACE_HI,
            darkcolor=SURFACE_HI,
            arrowcolor=MUTED,
            gripcount=0,
        )
        style.map("Vice.Vertical.TScrollbar", background=[("active", BORDER)])

    def _header_shift(self) -> float:
        return 0.14 * (math.sin(self.header_phase) * 0.5 + 0.5)

    def _draw_header(self, _event=None) -> None:
        self._paint_header(True)

    def _paint_header(self, rebuild: bool) -> None:
        c = self.header
        w, h = c.winfo_width(), c.winfo_height()
        if w < 10 or h < 10:
            return
        if time.monotonic() - LAST_SCROLL < 0.12 and not rebuild and getattr(self, "_header_photo", None) is not None:
            return
        image = _header_image(w, h, self._header_shift())
        self._header_photo = image
        if rebuild or getattr(self, "_header_bg", None) is None:
            c.delete("all")
            self._header_bg = c.create_image(0, 0, image=image, anchor="nw")
            c.create_line(0, h - 1, w, h - 1, fill=PINK)
            c.create_text(31, 49, text="VICTORY", anchor="w", font=(FONT_BLACK, 30), fill="#3a0a3e")
            c.create_text(28, 46, text="VICTORY", anchor="w", font=(FONT_BLACK, 30), fill="#ffffff")
            c.create_text(
                30,
                88,
                text=tr("Xbox-Titel auf dem PC  ·  NVIDIA-Fork  ·  Einrichten & Starten")
                + f"  ·  v{LAUNCHER_VERSION}",
                anchor="w",
                font=(FONT_SEMI, 11),
                fill="#ffe1f0",
            )
            self.bell_key = None
            self._draw_bell()
            self._draw_flag()
            self._draw_update_btn()
        else:
            c.itemconfig(self._header_bg, image=image)

    def _reveal(self, step: int = 0) -> None:
        step += 1
        self.root.attributes("-alpha", ease_out(min(1.0, step / 12)))
        if step < 12:
            self.root.after(16, lambda: self._reveal(step))

    def _drift(self) -> None:
        self.header_phase += 0.05
        if not self.overlay.get() and self.header.winfo_ismapped() and self.header.winfo_width() > 10:
            self._paint_header(False)
        self.root.after(90, self._drift)

    def _card_shine(self, canvas: tk.Canvas, width: int) -> None:
        if width < 2:
            return
        image = hstrip((PINK, ORANGE, PINK), width, 2)
        canvas._hold = image
        if getattr(canvas, "_line", None) is None:
            canvas._line = canvas.create_image(0, 0, image=image, anchor="nw")
        else:
            canvas.itemconfig(canvas._line, image=image)

    def _card(self, parent, number: str, title: str, subtitle: str) -> tk.Frame:
        card = tk.Frame(parent, bg=SURFACE, highlightthickness=1, highlightbackground=BORDER)
        card.pack(fill="x", pady=(0, 14))
        shine = tk.Canvas(card, height=2, bg=SURFACE, highlightthickness=0, bd=0)
        shine.pack(fill="x")
        shine.bind("<Configure>", lambda e, s=shine: self._card_shine(s, e.width))
        hover_frame(card)
        head = tk.Frame(card, bg=SURFACE)
        head.pack(fill="x", padx=20, pady=(16, 10))
        badge = tk.Canvas(head, width=34, height=34, bg=SURFACE, highlightthickness=0, bd=0)
        badge.grid(row=0, column=0, rowspan=2, padx=(0, 14))
        for i in range(17, 0, -1):
            badge.create_oval(17 - i, 17 - i, 17 + i, 17 + i, fill=gradient((ORANGE, PINK), i / 17), outline="")
        badge.create_text(17, 17, text=number, font=(FONT_BLACK, 13), fill="#ffffff")
        tk.Label(head, text=title, bg=SURFACE, fg=TEXT, font=(FONT_SEMI, 14)).grid(row=0, column=1, sticky="w")
        tk.Label(head, text=subtitle, bg=SURFACE, fg=MUTED, font=(FONT, 9)).grid(row=1, column=1, sticky="w")
        body = tk.Frame(card, bg=SURFACE)
        body.pack(fill="x", padx=20, pady=(0, 18))
        return body

    def _caption(self, parent, text: str) -> tk.Label:
        return tk.Label(parent, text=text.upper(), bg=parent.cget("bg"), fg=FAINT, font=(FONT_SEMI, 8), anchor="w")

    def _path_field(self, parent, caption: str, variable: tk.StringVar, browse, placeholder: str) -> tk.Label:
        wrap = tk.Frame(parent, bg=parent.cget("bg"))
        wrap.pack(fill="x", pady=(0, 10))
        self._caption(wrap, caption).pack(fill="x")
        row = tk.Frame(wrap, bg=parent.cget("bg"))
        row.pack(fill="x", pady=(4, 2))
        entry = tk.Entry(
            row,
            textvariable=variable,
            bg=FIELD,
            fg=TEXT,
            insertbackground=PINK,
            relief="flat",
            font=(FONT, 10),
            highlightthickness=1,
            highlightbackground=BORDER,
            highlightcolor=PINK,
        )
        entry.pack(side="left", fill="x", expand=True, ipady=7, padx=(0, 8))
        HoverButton(row, tr("Durchsuchen"), browse).pack(side="right")
        hint = tk.Label(wrap, text=placeholder, bg=parent.cget("bg"), fg=FAINT, font=(FONT, 9), anchor="w")
        hint.pack(fill="x")
        return hint

    def _choice(self, parent, caption: str, variable, options, row: int, column: int) -> tk.Label:
        cell = tk.Frame(parent, bg=parent.cget("bg"))
        cell.grid(row=row, column=column, sticky="nw", padx=(0, 24), pady=(0, 14))
        caption_label = self._caption(cell, caption)
        caption_label.pack(anchor="w")
        cell.caption = caption_label  # type: ignore[attr-defined]
        Segmented(cell, variable, options).pack(anchor="w", pady=(5, 5))
        note = tk.Label(cell, bg=parent.cget("bg"), fg=MUTED, font=(FONT, 9), anchor="w", justify="left", wraplength=360)
        note.pack(anchor="w")
        note.cell = cell  # type: ignore[attr-defined]
        return note

    def _expander(self, parent, title: str) -> tuple[tk.Frame, tk.Label]:
        holder = tk.Frame(parent, bg=SURFACE, highlightthickness=1, highlightbackground=BORDER)
        holder.pack(fill="x", pady=(0, 14))
        head = tk.Label(
            holder,
            text="▸  " + title,
            bg=SURFACE,
            fg=TEXT,
            font=(FONT_SEMI, 11),
            anchor="w",
            padx=20,
            pady=12,
            cursor="hand2",
        )
        head.pack(fill="x")
        body = tk.Frame(holder, bg=SURFACE)

        def open_body() -> None:
            if not body.winfo_ismapped():
                body.pack(fill="x", padx=20, pady=(0, 18))
                head.configure(text="▾  " + title)

        def flip(_event=None):
            if body.winfo_ismapped():
                body.pack_forget()
                head.configure(text="▸  " + title)
            else:
                open_body()

        head.bind("<Button-1>", flip)
        body.open_section = open_body  # type: ignore[attr-defined]

        def tint(hot: bool) -> None:
            start, end = head.cget("bg"), SURFACE_HI if hot else SURFACE

            def frame(t: float, start: str = start, end: str = end) -> None:
                head.configure(bg=lerp(start, end, t))

            glide(head, "bg", 0.16, frame)

        head.bind("<Enter>", lambda _e: tint(True))
        head.bind("<Leave>", lambda _e: tint(False))
        hover_frame(holder)
        return body, head

    def _build(self) -> None:
        self.header = tk.Canvas(self.root, height=124, bg=BG, highlightthickness=0, bd=0)
        self.header.bind("<Configure>", self._draw_header)

        self.chips = tk.Frame(self.root, bg=BG)
        self.chip_game = Chip(self.chips, tr("Spiel"))
        self.chip_build = Chip(self.chips, tr("Programm"))
        self.chip_update = Chip(self.chips, tr("Version"))
        for index, chip in enumerate((self.chip_game, self.chip_build, self.chip_update)):
            chip.grid(row=0, column=index, sticky="ew", padx=(0 if index == 0 else 10, 0))
            self.chips.columnconfigure(index, weight=1, uniform="chips")

        self.body = ScrollFrame(self.root)
        inner = tk.Frame(self.body.inner, bg=BG)
        inner.pack(fill="both", expand=True, padx=(0, 14), pady=(4, 0))

        # 1 · Spiel
        game = self._card(inner, "1", tr("Dein Spiel"), tr("Wähle den Ordner deiner eigenen Kopie. Die Spieldatei wird automatisch gefunden."))
        self.hint_game = self._path_field(game, tr("Spielordner"), self.game_dir, self.browse_game, "")
        self.hint_exe = self._path_field(game, tr("Spieldatei (.exe)"), self.exe, self.browse_exe, "")
        tk.Label(
            game,
            text=tr("Es werden keine Spieldateien heruntergeladen. Victory benutzt nur deinen eigenen Ordner."),
            bg=SURFACE,
            fg=FAINT,
            font=(FONT, 9),
            anchor="w",
        ).pack(fill="x")
        share = tk.Frame(game, bg=SURFACE)
        share.pack(fill="x", pady=(12, 0))
        share_text = tk.Frame(share, bg=SURFACE)
        share_text.pack(side="left", fill="x", expand=True)
        tk.Label(share_text, text=tr("Spielstand teilen"), bg=SURFACE, fg=TEXT, font=(FONT_SEMI, 11), anchor="w").pack(fill="x")
        tk.Label(
            share_text,
            text=tr("Exportiert den Spielstand als Zip in den Ordner „Saves“ im Spielordner. Die Spieleinstellungen bleiben draußen."),
            bg=SURFACE,
            fg=MUTED,
            font=(FONT, 9),
            anchor="w",
            justify="left",
            wraplength=520,
        ).pack(fill="x")
        HoverButton(share, tr("Spielstand importieren"), self.import_save).pack(side="right")
        HoverButton(share, tr("Spielstand exportieren"), self.export_save_now, kind="accent").pack(side="right", padx=(0, 8))

        # 2 · Grafik
        gfx = self._card(
            inner, "2", tr("Grafik & Leistung"), tr("Dieselben Werte wie im F1-Menü im Spiel. Was du dort änderst, steht beim nächsten Öffnen auch hier.")
        )
        preset_row = tk.Frame(gfx, bg=SURFACE)
        preset_row.pack(fill="x", pady=(0, 12))
        preset_text = tk.Frame(preset_row, bg=SURFACE)
        preset_text.pack(side="left", fill="x", expand=True)
        tk.Label(preset_text, text=tr("Leistungs-Presets"), bg=SURFACE, fg=TEXT, font=(FONT_SEMI, 11), anchor="w").pack(fill="x")
        self.preset_note = tk.Label(
            preset_text,
            text=tr("Ein Klick setzt Grafik, Bildqualität und Engine & Tempo. Danach kannst du noch nachjustieren."),
            bg=SURFACE,
            fg=MUTED,
            font=(FONT, 9),
            anchor="w",
            justify="left",
            wraplength=420,
        )
        self.preset_note.pack(fill="x")
        preset_btns = tk.Frame(preset_row, bg=SURFACE)
        preset_btns.pack(side="right")
        HoverButton(preset_btns, tr("Schwach"), lambda: self.apply_preset("schwach")).pack(side="left")
        HoverButton(preset_btns, tr("Mittel"), lambda: self.apply_preset("mittel"), kind="accent").pack(side="left", padx=(8, 0))
        HoverButton(preset_btns, tr("Stark"), lambda: self.apply_preset("stark")).pack(side="left", padx=(8, 0))
        grid = tk.Frame(gfx, bg=SURFACE)
        grid.pack(fill="x")
        m = self.menu_vars
        self.note_console = self._choice(
            grid, tr("Konsole"), m["VICTORY_MENU_CONSOLE"], (("series-x", "Series X"), ("series-s", "Series S")), 0, 0
        )
        self.note_res = self._choice(
            grid, tr("Series-X-Bild"), m["VICTORY_MENU_RES"], (("1440", "1440p"), ("1080to1440", "1080p → 1440p"), ("4k", "4K")), 0, 1
        )
        self.note_s_res = self._choice(
            grid,
            tr("Series-S-Bild"),
            m["VICTORY_MENU_S_RES"],
            (
                ("1080", "1080 DLAA"),
                ("720", "720"),
                ("626", "626"),
                ("540", "540"),
            ),
            0,
            1,
        )
        self.note_dlss = self._choice(
            grid,
            "DLSS",
            m["VICTORY_MENU_DLSS"],
            (("off", tr("Aus")), ("dlaa", "DLAA"), ("quality", tr("Qualität")), ("balanced", tr("Ausgewogen")), ("performance", tr("Leistung"))),
            1,
            0,
        )
        self.note_dlss.configure(text=DLSS_TEXT)
        self.note_framegen = self._choice(
            grid,
            tr("Frame Generation"),
            m["VICTORY_MENU_FRAMEGEN"],
            (("0", tr("Aus")), ("2", "2×"), ("3", "3×"), ("4", "4×"), ("5", "5×"), ("6", "6×")),
            1,
            1,
        )
        self.note_framegen.configure(text=FRAMEGEN_TEXT)
        self.note_fg_type = self._choice(
            grid, tr("Frame-Gen-Art"), m["VICTORY_MENU_FG_TYPE"], (("auto", "Auto"), ("dlss", "DLSS"), ("fsr", "FSR 3")), 2, 0
        )
        self.note_fps = self._choice(
            grid, tr("FPS-Limit"), m["VICTORY_MENU_FPS"], (("30", "30"), ("60", "60"), ("120", "120"), ("1000", tr("Ohne"))), 2, 1
        )
        self.note_fps.configure(text=FPS_TEXT)
        self.note_preset = self._choice(
            grid,
            tr("DLSS-Modell"),
            m["VICTORY_DLSS_PRESET"],
            (("", tr("Standard")), ("k", "K"), ("j", "J"), ("m", "M"), ("l", "L")),
            3,
            0,
        )
        self.note_preset.configure(text=DLSS_PRESET_TEXT)
        self.note_water = self._choice(grid, tr("Wasserlicht"), m["VICTORY_WATER_LIGHT"], (("", tr("An")), ("0", tr("Aus"))), 3, 1)
        self.note_water.configure(text=WATER_TEXT)
        self.note_fullscreen = self._choice(
            grid, tr("Vollbild (randlos)"), m["VICTORY_FULLSCREEN"], (("", tr("Aus")), ("1", tr("An"))), 4, 0
        )
        self.note_mfg = self._choice(
            grid, tr("MFG Unlocker (RTX 20/30)"), m["VICTORY_MFG_UNLOCKER"], (("", tr("Aus")), ("1", tr("An"))), 4, 1
        )
        self.note_mfg.configure(text=MFG_TEXT)
        self.note_mnk = self._choice(
            grid, tr("Maus und Tastatur"), m["VICTORY_MNK"], (("", tr("Aus")), ("1", tr("An"))), 5, 0
        )
        self.note_mnk.configure(text=MNK_TEXT)
        self.note_mouse_capture = self._choice(
            grid, tr("Maus einfangen"), m["VICTORY_MOUSE_CAPTURE"], (("", tr("Aus")), ("1", tr("An"))), 5, 1
        )
        self.note_mouse_capture.configure(text=MOUSE_CAPTURE_TEXT)
        self.note_ime = self._choice(
            grid, tr("Englische Tastatur"), m["VICTORY_IME_ENGLISH"], (("", tr("Aus")), ("1", tr("An"))), 6, 0
        )
        self.note_ime.configure(text=IME_TEXT)
        self.note_fps_line = self._choice(
            grid, tr("FPS oben"), m["VICTORY_FPS_LINE"], (("1", tr("An")), ("0", tr("Aus"))), 6, 1
        )
        self.note_fps_line.configure(text=FPS_LINE_TEXT)
        self.note_panel = self._choice(
            grid, tr("Stats-Panel (F3)"), m["VICTORY_PANEL"], (("0", tr("Aus")), ("1", tr("An"))), 7, 0
        )
        self.note_panel.configure(text=PANEL_TEXT)
        self.note_tearing = self._choice(
            grid, tr("Sofort-Present"), self.tearing, (("", tr("An")), ("0", tr("Aus"))), 7, 1
        )
        self.note_tearing.configure(text=TEARING_TEXT)
        self.note_framegen_ready = self._choice(
            grid,
            tr("Frame-Gen vorbereiten"),
            self.framegen_ready,
            (("0", tr("Aus")), ("1", tr("An"))),
            8,
            0,
        )
        self.note_framegen_ready.configure(text=FRAMEGEN_READY_TEXT)
        self.note_slot_evict = self._choice(
            grid, tr("Textur-Slots freigeben"), self.slot_evict, (("", tr("An")), ("0", tr("Aus"))), 9, 0
        )
        self.note_allocator_trim = self._choice(
            grid, tr("Allocator aufräumen"), self.allocator_trim, (("", tr("An")), ("0", tr("Aus"))), 9, 1
        )
        self.note_budget_pack = self._choice(
            grid, tr("Kleine Buffer teilen"), self.budget_pack, (("", tr("An")), ("0", tr("Aus"))), 10, 0
        )
        self.note_slot_evict.configure(text=MEMORY_TEXT)
        self.note_allocator_trim.configure(text=MEMORY_TEXT)
        self.note_budget_pack.configure(text=MEMORY_TEXT)

        picture, _ = self._expander(gfx, tr("Bildqualität (vor dem Start)"))
        self._preset_expanders = [picture.open_section]  # type: ignore[attr-defined]
        pic = tk.Frame(picture, bg=SURFACE)
        pic.pack(fill="x")
        self.note_ambient = self._choice(
            pic,
            tr("Licht-Schätzung"),
            m["VICTORY_AMBIENT"],
            (("0.8", "0.8"), ("1", "1"), ("0.5", "0.5"), ("", tr("Aus"))),
            0,
            0,
        )
        self.note_ambient.configure(text=AMBIENT_TEXT)
        self.note_specular = self._choice(
            pic, tr("Spiegelungs-Schätzung"), m["VICTORY_AMBIENT_SPECULAR"], (("1", tr("An")), ("", tr("Aus"))), 0, 1
        )
        self.note_specular.configure(text=SPECULAR_TEXT)
        self.note_fog = self._choice(
            pic,
            tr("Nebel-Cap"),
            m["VICTORY_AMBIENT_AIR"],
            (("1.5", "1.5"), ("1", "1"), ("2", "2"), ("", tr("Keine"))),
            1,
            0,
        )
        self.note_fog.configure(text=FOG_TEXT)
        self.note_leave = self._choice(
            pic,
            tr("Hitze & Decals"),
            m["VICTORY_LEAVE_OUT"],
            ((LEAVE_OUT_ON, tr("Weglassen")), ("", tr("Mitlaufen"))),
            1,
            1,
        )
        self.note_leave.configure(text=LEAVE_OUT_TEXT)
        self.note_soft = self._choice(
            pic, tr("Soft Views"), m["VICTORY_SOFT_VIEWS"], (("copies", tr("An")), ("", tr("Aus"))), 2, 0
        )
        self.note_soft.configure(text=SOFT_VIEWS_TEXT)
        self.note_bvh = self._choice(
            pic, tr("Raytracing"), m["VICTORY_BVH_BUILDER"], (("", tr("Aus")), ("1", tr("An"))), 2, 1
        )
        self.note_bvh.configure(text=BVH_TEXT)

        engine, _ = self._expander(gfx, tr("Engine & Tempo (vor dem Start)"))
        self._preset_expanders.append(engine.open_section)  # type: ignore[attr-defined]
        eng = tk.Frame(engine, bg=SURFACE)
        eng.pack(fill="x")
        self.note_early = self._choice(
            eng, tr("Early Depth"), m["VICTORY_EARLY_DEPTH"], (("1", tr("An")), ("", tr("Aus"))), 0, 0
        )
        self.note_early.configure(text=EARLY_DEPTH_TEXT)
        self.note_wc = self._choice(
            eng, tr("Große Copy-backs skippen"), m["VICTORY_WC_NO_BACK"], (("1", tr("An")), ("", tr("Aus"))), 0, 1
        )
        self.note_wc.configure(text=WC_NO_BACK_TEXT)
        self.note_texwait = self._choice(
            eng, tr("Texture No-Wait"), m["VICTORY_TEXTURE_NO_WAIT"], (("1", tr("An")), ("", tr("Aus"))), 1, 0
        )
        self.note_texwait.configure(text=TEX_NO_WAIT_TEXT)
        self.note_thin = self._choice(
            eng, tr("Thin Lists"), m["VICTORY_THIN"], (("1", tr("An")), ("", tr("Aus"))), 1, 1
        )
        self.note_thin.configure(text=THIN_TEXT)
        self.note_relay = self._choice(
            eng, tr("Relay"), m["VICTORY_RELAY"], (("2", "2"), ("1", "1"), ("0", tr("Aus"))), 2, 0
        )
        self.note_relay.configure(text=RELAY_TEXT)
        self.note_card_steps = self._choice(
            eng, tr("Card Steps"), m["VICTORY_CARD_STEPS"], (("2", "2"), ("1", "1"), ("0", tr("Aus"))), 2, 1
        )
        self.note_card_steps.configure(text=CARD_STEPS_TEXT)
        self.note_indirect = self._choice(
            eng, tr("Indirect Batch"), m["VICTORY_INDIRECT_BATCH"], (("2", "2"), ("1", "1"), ("0", tr("Aus"))), 3, 0
        )
        self.note_indirect.configure(text=INDIRECT_TEXT)
        self.note_card_buf = self._choice(
            eng, tr("Card-Compares ab (KB)"), m["VICTORY_CARD_BUFFERS_MIN_KB"], (("64", "64"), ("1024", "1024")), 3, 1
        )
        self.note_card_buf.configure(text=CARD_BUF_TEXT)
        self.note_join = self._choice(
            eng, tr("Join Parts"), m["VICTORY_JOIN_PARTS"], (("8", "8"), ("", tr("Aus"))), 4, 0
        )
        self.note_join.configure(text=JOIN_TEXT)
        self.note_port = self._choice(
            eng, tr("Constants in place"), m["VICTORY_PORT_CONSTANTS"], (("", tr("Aus")), ("1", tr("An"))), 4, 1
        )
        self.note_port.configure(text=PORT_CONST_TEXT)
        self.note_async_sub = self._choice(
            eng, tr("Async Submit"), m["VICTORY_ASYNC_SUBMIT"], (("", tr("Aus")), ("1", tr("An"))), 5, 0
        )
        self.note_async_sub.configure(text=ASYNC_SUB_TEXT)
        self.note_wave_folded = self._choice(
            eng,
            tr("Wave64 Folding"),
            m["VICTORY_WAVE_FOLDED"],
            (("", tr("Auto")), ("0", tr("Aus")), ("1", tr("Alle"))),
            5,
            1,
        )
        self.note_wave_folded.configure(text=WAVE_FOLDED_TEXT)

        binds_row = tk.Frame(gfx, bg=SURFACE)
        binds_row.pack(fill="x", pady=(0, 10))
        binds_text = tk.Frame(binds_row, bg=SURFACE)
        binds_text.pack(side="left", fill="x", expand=True)
        tk.Label(binds_text, text=tr("Tastenbelegung (MnK)"), bg=SURFACE, fg=TEXT, font=(FONT_SEMI, 11), anchor="w").pack(
            fill="x"
        )
        tk.Label(
            binds_text,
            text=tr("bindings.ini unter %LOCALAPPDATA%\\victory. Im Spiel auch unter F1 → KEY BINDINGS."),
            bg=SURFACE,
            fg=MUTED,
            font=(FONT, 9),
            anchor="w",
            justify="left",
            wraplength=520,
        ).pack(fill="x")
        HoverButton(binds_row, tr("bindings.ini öffnen"), self.open_bindings).pack(side="right")
        tk.Frame(gfx, bg=BORDER, height=1).pack(fill="x", pady=(2, 14))
        nvidia_row = tk.Frame(gfx, bg=SURFACE)
        nvidia_row.pack(fill="x")
        nvidia_text = tk.Frame(nvidia_row, bg=SURFACE)
        nvidia_text.pack(side="left", fill="x", expand=True)
        self.nvidia_title = tk.Label(nvidia_text, bg=SURFACE, fg=TEXT, font=(FONT_SEMI, 11), anchor="w")
        self.nvidia_title.pack(fill="x")
        self.nvidia_sub = tk.Label(nvidia_text, bg=SURFACE, fg=MUTED, font=(FONT, 9), anchor="w", justify="left", wraplength=520)
        self.nvidia_sub.pack(fill="x")
        self.nvidia_btn = HoverButton(nvidia_row, tr("Herunterladen"), self.get_dlss)
        self.nvidia_btn.pack(side="right")
        amd_row = tk.Frame(gfx, bg=SURFACE)
        amd_row.pack(fill="x", pady=(12, 0))
        amd_text = tk.Frame(amd_row, bg=SURFACE)
        amd_text.pack(side="left", fill="x", expand=True)
        self.amd_title = tk.Label(amd_text, bg=SURFACE, fg=TEXT, font=(FONT_SEMI, 11), anchor="w")
        self.amd_title.pack(fill="x")
        self.amd_sub = tk.Label(amd_text, bg=SURFACE, fg=MUTED, font=(FONT, 9), anchor="w", justify="left", wraplength=520)
        self.amd_sub.pack(fill="x")
        self.amd_btn = HoverButton(amd_row, tr("Herunterladen"), self.get_fsr)
        self.amd_btn.pack(side="right")
        tk.Label(
            gfx,
            text=tr("Im Spiel: F1 = Einstellungen, F3 = Statistik (FPS, Grafikspeicher)."),
            bg=SURFACE,
            fg=FAINT,
            font=(FONT, 9),
            anchor="w",
        ).pack(fill="x", pady=(12, 0))

        # 3 · Shader vorladen
        pre = self._card(
            inner,
            "3",
            tr("Shader vorladen"),
            tr("Alle Shader und Pipelines vorab bauen, damit das Spiel beim Spielen nicht nachlädt und ruckelt."),
        )
        pre_row = tk.Frame(pre, bg=SURFACE)
        pre_row.pack(fill="x")
        pre_text = tk.Frame(pre_row, bg=SURFACE)
        pre_text.pack(side="left", fill="x", expand=True)
        self.preload_title = tk.Label(pre_text, bg=SURFACE, fg=TEXT, font=(FONT_SEMI, 11), anchor="w")
        self.preload_title.pack(fill="x")
        self.preload_sub = tk.Label(pre_text, bg=SURFACE, fg=MUTED, font=(FONT, 9), anchor="w", justify="left", wraplength=520)
        self.preload_sub.pack(fill="x")
        self.preload_cancel_btn = HoverButton(pre_row, tr("Abbrechen"), self.cancel_preload)
        self.preload_cancel_btn.pack(side="right", padx=(8, 0))
        self.preload_btn = HoverButton(pre_row, tr("Vorladen"), self.start_preload, kind="accent")
        self.preload_btn.pack(side="right")
        self.preload_bar = tk.Canvas(pre, height=124, bg=SURFACE, highlightthickness=0, bd=0)
        self.preload_bar.pack(fill="x", pady=(12, 4))
        self.preload_bar.bind("<Configure>", lambda _e: self._draw_preload_bar())
        self.preload_bar.bind("<Motion>", self._preload_hover)
        self.preload_bar.bind("<Leave>", self._preload_leave)
        self.preload_box = tk.Text(
            pre,
            height=7,
            bg=FIELD,
            fg="#d9cdef",
            insertbackground=PINK,
            relief="flat",
            font=("Consolas", 9),
            wrap="none",
            padx=10,
            pady=6,
            highlightthickness=1,
            highlightbackground=BORDER,
        )
        self.preload_box.pack(fill="x")
        self.preload_box.insert("end", "Hier erscheint live, was Victory beim Vorladen tut.\n")
        self.preload_box.configure(state="disabled")
        Toggle(
            pre,
            self.preload_then_play,
            tr("Danach direkt spielen"),
            tr("Startet das Spiel automatisch, sobald das Vorladen fertig ist."),
            wrap=600,
        ).pack(fill="x", pady=(12, 0))

        # 4 · Programm & Updates
        prog = self._card(inner, "4", tr("Programm"), tr("Welche victory.exe gestartet wird."))
        runner_grid = tk.Frame(prog, bg=SURFACE)
        runner_grid.pack(fill="x")
        self.note_runner = self._choice(
            runner_grid, tr("Starten mit"), self.runner, (("release", tr("Release (Spielordner)")), ("built", tr("Selbst gebaut"))), 0, 0
        )
        self.note_runner.configure(wraplength=600)
        release_row = tk.Frame(prog, bg=SURFACE)
        release_row.pack(fill="x")
        release_text = tk.Frame(release_row, bg=SURFACE)
        release_text.pack(side="left", fill="x", expand=True)
        self.release_title = tk.Label(release_text, bg=SURFACE, fg=TEXT, font=(FONT_SEMI, 11), anchor="w")
        self.release_title.pack(fill="x")
        self.release_sub = tk.Label(release_text, bg=SURFACE, fg=MUTED, font=(FONT, 9), anchor="w", justify="left", wraplength=520)
        self.release_sub.pack(fill="x")
        self.release_btn = HoverButton(release_row, tr("Release prüfen"), self.check_release)
        self.release_btn.pack(side="right")

        tk.Frame(prog, bg=BORDER, height=1).pack(fill="x", pady=14)
        build_row = tk.Frame(prog, bg=SURFACE)
        build_row.pack(fill="x")
        build_text = tk.Frame(build_row, bg=SURFACE)
        build_text.pack(side="left", fill="x", expand=True)
        self.build_title = tk.Label(build_text, bg=SURFACE, fg=TEXT, font=(FONT_SEMI, 11), anchor="w")
        self.build_title.pack(fill="x")
        self.build_sub = tk.Label(build_text, bg=SURFACE, fg=MUTED, font=(FONT, 9), anchor="w", justify="left")
        self.build_sub.pack(fill="x")
        self.build_btn = HoverButton(build_row, tr("Bauen"), self.start_build, kind="accent")
        self.build_btn.pack(side="right")
        self.progress = tk.Canvas(prog, height=6, bg=SURFACE_HI, highlightthickness=0, bd=0)

        tk.Frame(prog, bg=BORDER, height=1).pack(fill="x", pady=14)
        update_row = tk.Frame(prog, bg=SURFACE)
        update_row.pack(fill="x")
        update_text = tk.Frame(update_row, bg=SURFACE)
        update_text.pack(side="left", fill="x", expand=True)
        self.update_title = tk.Label(update_text, text=tr("Quellcode von GitHub"), bg=SURFACE, fg=TEXT, font=(FONT_SEMI, 11), anchor="w")
        self.update_title.pack(fill="x")
        self.update_sub = tk.Label(update_text, bg=SURFACE, fg=MUTED, font=(FONT, 9), anchor="w", justify="left", wraplength=520)
        self.update_sub.pack(fill="x")
        self.update_btn = HoverButton(update_row, tr("Jetzt prüfen"), self.kick_update)
        self.update_btn.pack(side="right")
        Toggle(
            prog,
            self.auto_update,
            tr("Quellcode automatisch aktualisieren"),
            tr("Prüft alle 10 Minuten auf neuen Quellcode. Gebaut wird automatisch nur, wenn „Selbst gebaut“ gewählt ist."),
            wrap=600,
        ).pack(fill="x", pady=(14, 0))

        # Erweitert
        adv, _ = self._expander(inner, tr("Erweiterte Einstellungen"))
        self._path_field(
            adv,
            tr("Cache-Ordner"),
            self.cache_dir,
            lambda: self.browse_dir(self.cache_dir),
            tr("Leer lassen = Standard (%LOCALAPPDATA%\\victory\\cache). Hier landen umgewandelte Daten."),
        )
        self._path_field(
            adv,
            tr("Spielstände"),
            self.data_dir,
            lambda: self.browse_dir(self.data_dir),
            tr("Leer lassen = Standard (%LOCALAPPDATA%\\victory\\data). Spielstände, Einstellungen und crashes.log."),
        )
        more = tk.Frame(adv, bg=SURFACE)
        more.pack(fill="x", pady=(4, 0))
        self.note_build = self._choice(
            more, tr("Build-Art (selbst gebaut)"), self.build, (("release", "Release"), ("diag", tr("Diagnose"))), 0, 0
        )
        self.note_build.configure(
            text=tr("Diagnose ist langsamer, kann aber mit VICTORY_D3D12_DEBUG=1 den fehlerhaften Grafikbefehl benennen."), wraplength=600
        )
        Toggle(adv, self.always_on_top, tr("Fenster immer im Vordergrund"), command=self.apply_chrome).pack(anchor="w", pady=(0, 12))
        links = tk.Frame(adv, bg=SURFACE)
        links.pack(fill="x")
        HoverButton(links, tr("Victory-Ordner öffnen"), lambda: os.startfile(HOME)).pack(side="left")
        HoverButton(links, tr("Spiel-Logs"), self.open_play_logs).pack(side="left", padx=(8, 0))
        HoverButton(links, tr("Absturzprotokoll"), self.open_crash_log).pack(side="left", padx=(8, 0))
        HoverButton(links, tr("Absturz kopieren"), self.copy_crash_report).pack(side="left", padx=(8, 0))
        HoverButton(links, tr("GitHub-Seite"), lambda: webbrowser.open(REPO_PAGE)).pack(side="left", padx=(8, 0))

        # Protokoll
        log_body, self.log_head = self._expander(inner, tr("Protokoll"))
        self.log = tk.Text(
            log_body,
            height=10,
            bg=FIELD,
            fg="#d9cdef",
            insertbackground=PINK,
            relief="flat",
            font=("Consolas", 9),
            wrap="word",
            padx=10,
            pady=8,
            highlightthickness=1,
            highlightbackground=BORDER,
        )
        self.log.pack(fill="both", expand=True)
        self.log.configure(state="disabled")

        # Fußleiste
        self.footer = tk.Frame(self.root, bg=SURFACE, highlightthickness=1, highlightbackground=BORDER)
        inner_footer = tk.Frame(self.footer, bg=SURFACE)
        inner_footer.pack(fill="x", padx=24, pady=14)
        status_box = tk.Frame(inner_footer, bg=SURFACE)
        status_box.pack(side="left", fill="x", expand=True)
        self.status_title = tk.Label(status_box, bg=SURFACE, fg=TEXT, font=(FONT_SEMI, 11), anchor="w")
        self.status_title.pack(fill="x")
        self.status_sub = tk.Label(status_box, bg=SURFACE, fg=MUTED, font=(FONT, 9), anchor="w")
        self.status_sub.pack(fill="x")
        self.play_btn = GradientButton(inner_footer, tr("SPIELEN  ▶"), self.start_game)
        self.play_btn.pack(side="right")
        HoverButton(inner_footer, tr("Kompakt-Ansicht"), self.toggle_overlay, kind="ghost").pack(side="right", padx=(0, 12))

        # Kompakt-Overlay
        self.mini = tk.Frame(self.root, bg=BG)
        self.mini_strip = tk.Canvas(self.mini, height=5, bg=BG, highlightthickness=0, bd=0)
        self.mini_strip.pack(fill="x")
        self.mini_strip.bind("<Configure>", self._draw_strip)
        mini_row = tk.Frame(self.mini, bg=BG)
        mini_row.pack(fill="both", expand=True, padx=16, pady=10)
        self.mini_play = GradientButton(mini_row, tr("SPIELEN  ▶"), self.start_game, width=140, height=38, font_size=10)
        self.mini_play.pack(side="right")
        HoverButton(mini_row, tr("Einrichten"), self.toggle_overlay).pack(side="right", padx=(0, 10))
        self.mini_flag = tk.Canvas(mini_row, width=40, height=40, bg=BG, highlightthickness=0, bd=0, cursor="hand2")
        self.mini_flag.pack(side="right", padx=(0, 8))
        HoverButton(mini_row, tr("Update"), self.update_launcher, kind="ghost").pack(side="right", padx=(0, 8))
        self.mini_flag.bind("<Button-1>", lambda _e: self.toggle_language())
        self._paint_flag(self.mini_flag, 20, 20)
        mini_text = tk.Frame(mini_row, bg=BG)
        mini_text.pack(side="left", fill="x", expand=True)
        tk.Label(mini_text, text="VICTORY", bg=BG, fg=PINK, font=(FONT_BLACK, 13), anchor="w").pack(fill="x")
        self.mini_status = tk.Label(mini_text, bg=BG, fg=MUTED, font=(FONT, 9), anchor="w")
        self.mini_status.pack(fill="x")

    # ---------- window ----------

    def _draw_strip(self, event) -> None:
        if event.width < 2:
            return
        image = hstrip(SUNSET[1:], event.width, 5)
        self.mini_strip._hold = image
        if getattr(self.mini_strip, "_line", None) is None:
            self.mini_strip._line = self.mini_strip.create_image(0, 0, image=image, anchor="nw")
        else:
            self.mini_strip.itemconfig(self.mini_strip._line, image=image)

    def apply_chrome(self, initial: bool = False) -> None:
        self.root.attributes("-topmost", bool(self.always_on_top.get() or self.overlay.get()))
        for widget in (self.header, self.chips, self.body, self.footer, self.mini):
            widget.pack_forget()
        if self.overlay.get():
            if not initial:
                self.normal_geometry = self.root.geometry()
            self.mini.pack(fill="both", expand=True)
            self.root.minsize(420, 70)
            self.root.geometry("600x82")
        else:
            self.footer.pack(fill="x", side="bottom")
            self.header.pack(fill="x")
            self.chips.pack(fill="x", padx=24, pady=(14, 10))
            self.body.pack(fill="both", expand=True, padx=(24, 8))
            self.root.minsize(760, 480)
            if self.normal_geometry:
                self.root.geometry(self.normal_geometry)
            else:
                height = min(940, self.root.winfo_screenheight() - 90)
                self.root.geometry(f"920x{height}+60+20")

    def toggle_language(self) -> None:
        if self.busy and self.busy != "preload":
            messagebox.showinfo("Victory", tr("Es läuft gerade schon etwas. Bitte kurz warten."))
            return
        if self.busy == "preload":
            self.cancel_preload()
        self.settings["lang"] = "en" if LANG == "de" else "de"
        self.save_now()
        self._restart()

    def _restart(self) -> None:
        script = str((HOME / "launcher.py").resolve())
        os.execv(sys.executable, [sys.executable, script])

    def toggle_overlay(self) -> None:
        self.overlay.set(not self.overlay.get())
        self.apply_chrome()
        self.save_now()

    def on_close(self) -> None:
        if self.busy == "preload":
            if not messagebox.askyesno("Victory", tr("Das Vorladen läuft noch. Abbrechen und schließen?\n\nWas fertig ist, bleibt erhalten.")):
                return
            self.cancel_preload()
        try:
            self.save_now()
        except Exception as exc:
            log_line(f"save on close failed: {exc}")
        self.root.destroy()

    # ---------- live state ----------

    def _readiness(self, data: dict) -> tuple[bool, str, str]:
        if self._play_alive():
            return False, tr("Läuft gerade"), tr("Das Spiel ist offen. F1 = Einstellungen, F3 = Statistik.")
        if self.busy == "preload":
            return False, tr("Shader werden vorgeladen …"), self.preload.label()
        game = data["game_dir"]
        if not game:
            return False, tr("Wähle zuerst dein Spiel"), tr("Schritt 1: Spielordner auswählen.")
        if not Path(game).is_dir():
            return False, tr("Spielordner nicht gefunden"), tr("Prüfe den Pfad in Schritt 1.")
        if inside_repo(game) or inside_repo(data["exe"]):
            return False, tr("Falscher Ordner"), tr("Das Spiel darf nicht im Victory-Quellordner liegen.")
        if not data["exe"] or not Path(data["exe"]).is_file():
            return False, tr("Spieldatei fehlt"), tr("Wähle die .exe in Schritt 1.")
        if data["runner"] == "built":
            if self.busy == "build":
                return False, tr("Wird gebaut …"), self.build_line or tr("Das dauert beim ersten Mal ein paar Minuten.")
            if not victory_exe(data["build"]).is_file():
                return False, tr("Programm noch nicht gebaut"), tr("Schritt 3: auf „Bauen“ klicken oder „Release“ wählen.")
        else:
            exe = release_exe(data)
            if not exe or not exe.is_file():
                return False, tr("victory.exe fehlt im Spielordner"), tr("Schritt 3: „Release laden“ klicken oder „Selbst gebaut“ wählen.")
            if self.busy == "release":
                return False, tr("Release wird geladen …"), self.update_text
        m = {key: var.get() for key, var in self.menu_vars.items()}
        series_s = m["VICTORY_MENU_CONSOLE"] == "series-s"
        bits = ["Release" if data["runner"] == "release" else tr("Selbst gebaut"), "Series S" if series_s else "Series X"]
        if series_s:
            bits.append(
                {"1080": "1080 DLAA", "720": "720", "626": "626", "540": "540"}.get(m.get("VICTORY_MENU_S_RES", "720"), "")
            )
        else:
            bits.append({"1440": "1440p", "1080to1440": "1080p → 1440p", "4k": "4K"}.get(m["VICTORY_MENU_RES"], ""))
        if m["VICTORY_MENU_DLSS"] != "off" and has_nvidia_files(data):
            bits.append("DLSS")
            if m["VICTORY_MENU_FRAMEGEN"] != "0":
                kind = {"dlss": "DLSS-FG", "fsr": "FSR-FG"}.get(m["VICTORY_MENU_FG_TYPE"], "FG")
                bits.append(f"{kind} {m['VICTORY_MENU_FRAMEGEN']}×")
            if m["VICTORY_MFG_UNLOCKER"] == "1":
                bits.append("MFG Unlocker")
        if m.get("VICTORY_MNK") == "1":
            bits.append("MnK")
        if data.get("framegen_ready"):
            bits.append("FG-ready")
        fps = m["VICTORY_MENU_FPS"]
        bits.append(tr("ohne FPS-Limit") if fps == "1000" else f"{fps} FPS")
        return True, tr("Bereit zum Spielen"), " · ".join(bits)

    def refresh(self) -> None:
        data = self.collect()

        game = data["game_dir"]
        if not game:
            self.hint_game.configure(text=tr("Noch nicht gewählt."), fg=FAINT)
        elif not Path(game).is_dir():
            self.hint_game.configure(text=tr("✕  Ordner nicht gefunden."), fg=BAD)
        elif inside_repo(game):
            self.hint_game.configure(text=tr("✕  Darf nicht im Victory-Quellordner liegen."), fg=BAD)
        else:
            self.hint_game.configure(text=tr("✓  Ordner gefunden."), fg=OK)

        exe = data["exe"]
        if not exe:
            self.hint_exe.configure(text=tr("Wird beim Wählen des Ordners automatisch gesucht."), fg=FAINT)
        elif not Path(exe).is_file():
            self.hint_exe.configure(text=tr("✕  Datei nicht gefunden."), fg=BAD)
        else:
            self.hint_exe.configure(text=f"✓  {Path(exe).name}", fg=OK)

        m = {key: var.get() for key, var in self.menu_vars.items()}
        self.note_console.configure(text=CONSOLE_TEXT.get(m["VICTORY_MENU_CONSOLE"], ""))
        series_s = m["VICTORY_MENU_CONSOLE"] == "series-s"
        res_cell = getattr(self.note_res, "cell", None)
        s_res_cell = getattr(self.note_s_res, "cell", None)
        if series_s:
            if res_cell is not None:
                res_cell.grid_remove()
            if s_res_cell is not None:
                s_res_cell.grid(row=0, column=1, sticky="nw", padx=(0, 24), pady=(0, 14))
            self.note_s_res.configure(text=S_RES_TEXT.get(m.get("VICTORY_MENU_S_RES", "720"), ""))
        else:
            if s_res_cell is not None:
                s_res_cell.grid_remove()
            if res_cell is not None:
                res_cell.grid(row=0, column=1, sticky="nw", padx=(0, 24), pady=(0, 14))
            self.note_res.configure(text=RES_TEXT.get(m["VICTORY_MENU_RES"], ""))
        self.note_runner.configure(text=RUNNER_TEXT.get(data["runner"], ""))
        fg_note = FG_TYPE_TEXT.get(m["VICTORY_MENU_FG_TYPE"], "")
        if m["VICTORY_MENU_FG_TYPE"] == "fsr" and m["VICTORY_MENU_FRAMEGEN"] not in ("0", "2"):
            fg_note += tr(" Mehr als 2× wird auf 2× begrenzt.")
        if m["VICTORY_MENU_FG_TYPE"] != "dlss" and m["VICTORY_MENU_DLSS"] == "off":
            fg_note += tr(" Mit DLSS aus bleibt FSR 3 abgeschaltet.")
        self.note_fg_type.configure(text=fg_note)
        self.note_fullscreen.configure(
            text=tr("Randloses Vollbild statt Fenster.") if m["VICTORY_FULLSCREEN"] == "1" else tr("Läuft im Fenster.")
        )
        active = PERFORMANCE_PRESETS.get(self.settings.get("performance_preset") or "")
        if active:
            self.preset_note.configure(
                text=tr("Aktiv: {name} — {blurb}").format(name=tr(active["label"]), blurb=tr(active["blurb"]))
            )
        else:
            self.preset_note.configure(
                text=tr("Ein Klick setzt Grafik, Bildqualität und Engine & Tempo. Danach kannst du noch nachjustieren.")
            )
        self.note_mnk.configure(
            text=MNK_TEXT
            if m.get("VICTORY_MNK") == "1"
            else tr("Aus: Controller. An: Maus/Tastatur (Neustart nötig).")
        )
        self.note_framegen_ready.configure(
            text=FRAMEGEN_READY_TEXT if self.framegen_ready.get() == "1" else tr("Frame Generation nur über F1 / Menü, ohne Vorbereitung.")
        )
        self.note_tearing.configure(
            text=TEARING_TEXT if self.tearing.get() != "0" else tr("Present wartet auf den Bildschirm-Refresh.")
        )

        amd = has_amd_files()
        if self.busy == "fsr":
            self.amd_title.configure(text=tr("AMD-Dateien werden geladen …"))
            self.amd_sub.configure(text=tr("Läuft im eigenen Fenster (von AMDs GitHub)."))
        elif amd:
            self.amd_title.configure(text=tr("AMD-FSR-3-Dateien vorhanden"))
            self.amd_sub.configure(text=tr("FSR 3 Frame Generation ist für Karten ohne DLSS Frame Generation verfügbar."))
        else:
            self.amd_title.configure(text=tr("AMD-FSR-3-Dateien fehlen"))
            self.amd_sub.configure(text=tr("Nur nötig für FSR 3 Frame Generation (ältere Karten). Sonst wird beim Start gefragt."))
        self.amd_btn.configure(text=tr("Neu laden") if amd else tr("Herunterladen"))
        self.amd_btn.set_enabled(not self.busy and bool(self._tool_exe(data)))

        nvidia = has_nvidia_files(data)
        if self.busy == "dlss":
            self.nvidia_title.configure(text=tr("NVIDIA-Dateien werden geladen …"))
            self.nvidia_sub.configure(text=tr("Läuft im eigenen Fenster (etwa 70 MB von NVIDIAs GitHub)."))
        elif nvidia:
            self.nvidia_title.configure(text=tr("NVIDIA-Dateien vorhanden"))
            self.nvidia_sub.configure(text=tr("DLSS und Frame Generation sind verfügbar."))
        else:
            self.nvidia_title.configure(text=tr("NVIDIA-Dateien fehlen"))
            self.nvidia_sub.configure(text=tr("Ohne sie gibt es kein DLSS und keine Frame Generation. Das Spiel läuft trotzdem."))
        self.nvidia_btn.configure(text=tr("Neu laden") if nvidia else tr("Herunterladen"))
        self.nvidia_btn.set_enabled(not self.busy and bool(self._tool_exe(data)))

        release = release_exe(data)
        tag = self.settings.get("release_tag") or ""
        if release and release.is_file():
            stamp = datetime.fromtimestamp(release.stat().st_mtime).strftime("%d.%m.%Y, %H:%M")
            self.release_title.configure(text=tr("Release {tag}").format(tag=tag) if tag else tr("Release im Spielordner"))
            self.release_sub.configure(text=self.release_text or tr("victory.exe vom {stamp}").format(stamp=stamp))
            self.release_btn.configure(text=tr("Release prüfen"))
        else:
            self.release_title.configure(text=tr("Keine victory.exe im Spielordner"))
            self.release_sub.configure(text=self.release_text or tr("Lädt die neueste Release von GitHub in deinen Spielordner."))
            self.release_btn.configure(text=tr("Release laden"))
        self.release_btn.set_enabled(not self.busy and bool(game) and Path(game).is_dir() and not self._play_alive())

        if not game:
            self.chip_game.set(tr("Nicht gewählt"), FAINT)
        elif Path(game).is_dir() and exe and Path(exe).is_file():
            self.chip_game.set(Path(exe).name, OK)
        else:
            self.chip_game.set(tr("Prüfen"), BAD)

        exe_path = victory_exe(data["build"])
        local_sha = self.settings.get("local_sha") or ""
        built_sha = self.settings.get("built_sha") or ""
        if self.busy == "build":
            self.chip_build.set(tr("Wird gebaut …"), WARN)
            self.build_title.configure(text=tr("Wird gebaut …"))
            self.build_sub.configure(text=self.build_line or tr("Rust übersetzt Victory. Beim ersten Mal dauert das ein paar Minuten."))
            self.build_btn.set_enabled(False)
            if not self.progress.winfo_ismapped():
                self.progress.pack(fill="x", pady=(12, 0), after=self.build_title.master.master)
        else:
            if self.progress.winfo_ismapped():
                self.progress.pack_forget()
            self.build_btn.set_enabled(bool((REPO / "Cargo.toml").is_file()) and self.busy != "update")
            if not CARGO.is_file():
                self.chip_build.set(tr("Rust fehlt"), BAD)
                self.build_title.configure(text=tr("Rust ist nicht installiert"))
                self.build_sub.configure(text=tr("Einmal installieren: winget install --id Rustlang.Rustup -e  (plus MSVC-Buildtools)"))
                self.build_btn.configure(text=tr("Bauen"))
            elif not exe_path.is_file():
                self.chip_build.set(tr("Nicht gebaut"), WARN)
                self.build_title.configure(text=tr("Noch nicht gebaut"))
                self.build_sub.configure(text=tr("Einmal auf „Bauen“ klicken. Danach geht es bei jedem Start sofort."))
                self.build_btn.configure(text=tr("Bauen"))
            elif local_sha and built_sha and built_sha != local_sha:
                self.chip_build.set(tr("Neu bauen"), WARN)
                self.build_title.configure(text=tr("Update geladen, noch nicht gebaut"))
                self.build_sub.configure(text=tr("Gebaut ist {old}, neu ist {new}.", old=short_sha(built_sha), new=short_sha(local_sha)))
                self.build_btn.configure(text=tr("Jetzt neu bauen"))
            else:
                stamp = datetime.fromtimestamp(exe_path.stat().st_mtime).strftime("%d.%m.%Y, %H:%M")
                self.chip_build.set(tr("Bereit"), OK)
                self.build_title.configure(text=tr("Programm ist gebaut"))
                kind = tr("Diagnose") if data["build"] == "diag" else "Release"
                self.build_sub.configure(text=tr("{kind}-Build vom {stamp}").format(kind=kind, stamp=stamp))
                self.build_btn.configure(text=tr("Neu bauen"))

        if data["runner"] == "release":
            if release and release.is_file():
                self.chip_build.set(tr("Release {tag}").format(tag=tag) if tag else "Release", OK)
            else:
                self.chip_build.set(tr("victory.exe fehlt"), BAD)

        self.chip_update.set(
            short_sha(local_sha) if local_sha else tr("Nicht installiert"),
            self.update_color if local_sha else FAINT,
        )
        self.update_sub.configure(text=self.update_text)
        self.update_btn.set_enabled(not self.busy)

        self._refresh_preload(data)

        ready, title, sub = self._readiness(data)
        self.status_title.configure(text=title, fg=OK if ready else TEXT)
        self.status_sub.configure(text=sub)
        label = tr("SPIELEN  ▶") if ready else (tr("LÄUFT …") if self._play_alive() else tr("SPIELEN  ▶"))
        self.play_btn.set_state(label, ready)
        self.mini_play.set_state(label, ready)
        self.mini_status.configure(text=title)
        self._draw_bell()

    def _tick(self) -> None:
        self.refresh()
        self.root.after(700, self._tick)

    def _animate(self) -> None:
        if self.busy != "build":
            self.progress.delete("all")
            self._prog_band = None
            return
        self.anim = (self.anim + 0.012) % 1.3
        c = self.progress
        w = max(1, c.winfo_width())
        band = max(48, int(w * 0.28))
        image = hstrip(BUTTON_STOPS, band, 6)
        self._prog_hold = image
        x = int((self.anim - 0.3) * w)
        if self._prog_band is None:
            self._prog_band = c.create_image(x, 0, image=image, anchor="nw")
        else:
            c.coords(self._prog_band, x, 0)
            c.itemconfig(self._prog_band, image=image)
        self.root.after(30, self._animate)

    def write(self, text: str) -> None:
        self.log.configure(state="normal")
        self.log.insert("end", text + "\n")
        self.log.see("end")
        self.log.configure(state="disabled")
        log_line(text)

    # ---------- browsing ----------

    def browse_dir(self, variable: tk.StringVar) -> None:
        current = variable.get().strip()
        chosen = filedialog.askdirectory(initialdir=current or str(Path.home()))
        if chosen:
            variable.set(str(Path(chosen)))

    def browse_game(self) -> None:
        self.browse_dir(self.game_dir)
        folder = self.game_dir.get().strip()
        if folder:
            current = self.exe.get().strip()
            if not current or not Path(current).is_file() or Path(current).parent != Path(folder):
                found = find_executable(Path(folder))
                if found:
                    self.exe.set(found)
            self._place_release()

    def browse_exe(self) -> None:
        current = self.exe.get().strip()
        initial = str(Path(current).parent) if current else (self.game_dir.get().strip() or str(Path.home()))
        chosen = filedialog.askopenfilename(initialdir=initial, filetypes=[(tr("Programm"), "*.exe"), ("Alle Dateien", "*.*")])
        if not chosen:
            return
        self.exe.set(str(Path(chosen)))
        if not self.game_dir.get().strip():
            self.game_dir.set(str(Path(chosen).parent))
        self._place_release()

    def _place_release(self) -> None:
        folder = self.game_dir.get().strip()
        if not folder or self.runner.get() != "release":
            return
        try:
            copied = place_release(Path(folder))
        except OSError:
            return
        if not copied:
            return
        tag_file = HOME / "release-tag.txt"
        if tag_file.is_file() and not (self.settings.get("release_tag") or "").strip():
            self.settings["release_tag"] = tag_file.read_text(encoding="utf-8").strip()
            save_settings(self.settings)
        self.release_text = tr("victory.exe liegt im Spielordner.")
        self.write(self.release_text)
        self.refresh()

    def export_save_now(self) -> None:
        self.save_now()
        try:
            path = export_save(self.collect())
        except FileNotFoundError:
            messagebox.showinfo("Victory", tr("Kein Spielstand gefunden.") if self.game_dir.get().strip() else tr("Zuerst den Spielordner wählen."))
            return
        except OSError as exc:
            messagebox.showerror("Victory", tr("Konnte nicht starten: {exc}").format(exc=exc))
            return
        self.write(tr("Spielstand exportiert: {path}", path=path))
        messagebox.showinfo("Victory", tr("Spielstand exportiert: {path}", path=path))

    def import_save(self) -> None:
        self.save_now()
        data = self.collect()
        if not data.get("game_dir"):
            messagebox.showinfo("Victory", tr("Zuerst den Spielordner wählen."))
            return
        names = list_saves(data)
        if not names:
            messagebox.showinfo("Victory", tr("Im Ordner „Saves“ liegt noch kein Spielstand."))
            return
        pick = tk.Toplevel(self.root)
        pick.title(tr("Spielstand wählen"))
        pick.configure(bg=SURFACE)
        pick.transient(self.root)
        pick.grab_set()
        tk.Label(
            pick,
            text=tr("Der Spielstand wird beim nächsten Start eingesetzt. Der jetzige wird vorher als Zip gesichert."),
            bg=SURFACE,
            fg=MUTED,
            font=(FONT, 9),
            wraplength=420,
            justify="left",
        ).pack(fill="x", padx=16, pady=(14, 8))
        box = tk.Listbox(pick, bg=FIELD, fg=TEXT, font=(FONT, 10), height=min(8, len(names)), selectmode="browse", activestyle="none", highlightthickness=0, bd=0)
        for name in names:
            box.insert("end", name)
        box.selection_set(0)
        box.pack(fill="both", expand=True, padx=16)
        row = tk.Frame(pick, bg=SURFACE)
        row.pack(fill="x", padx=16, pady=14)

        def use() -> None:
            chosen = box.get(box.curselection()) if box.curselection() else ""
            pick.destroy()
            if not chosen:
                return
            try:
                stage_save(self.collect(), chosen)
            except (FileNotFoundError, ValueError, OSError, zipfile.BadZipFile):
                messagebox.showerror("Victory", tr("Das ist kein Spielstand."))
                return
            self.write(tr("Spielstand bereit: {name}", name=chosen))
            messagebox.showinfo("Victory", tr("Spielstand bereit: {name}", name=chosen))

        HoverButton(row, tr("Abbrechen"), pick.destroy, kind="ghost").pack(side="right")
        HoverButton(row, tr("Spielstand importieren"), use, kind="accent").pack(side="right", padx=(0, 8))
        pick.geometry("460x280")
        box.bind("<Double-Button-1>", lambda _e: use())

    def _data_dir(self) -> Path:
        return Path(self.data_dir.get().strip() or os.path.join(os.environ.get("LOCALAPPDATA", ""), "victory", "data"))

    def _newest_crash_log(self) -> Path | None:
        data_dir = self._data_dir()
        logs = [p for p in [data_dir / "crashes.log", *data_dir.glob("*/crashes.log")] if p.is_file()]
        return max(logs, key=lambda p: p.stat().st_mtime, default=None)

    def open_crash_log(self) -> None:
        crash = self._newest_crash_log()
        if crash:
            os.startfile(crash)
        elif self._data_dir().is_dir():
            os.startfile(self._data_dir())
        else:
            messagebox.showinfo("Victory", tr("Noch kein Absturzprotokoll vorhanden. Gut so."))

    def copy_crash_report(self) -> None:
        crash = self._newest_crash_log()
        if not crash:
            messagebox.showinfo("Victory", tr("Noch kein Absturzprotokoll vorhanden. Gut so."))
            return
        lines = crash.read_text(encoding="utf-8", errors="replace").splitlines()
        stamps = [int(s) for line in lines for s in line.replace(",", " ").split() if s.isdigit() and len(s) == 10]
        start = 0
        if stamps:
            newest = str(max(stamps))
            start = next(i for i, line in enumerate(lines) if newest in line)
        when = datetime.fromtimestamp(crash.stat().st_mtime).strftime("%d.%m.%Y %H:%M:%S")
        parts = [f"== Letzter Absturz ({crash}, geschrieben {when}) ==", "\n".join(lines[start:]).strip()]

        play_log = newest_play_log()
        if play_log:
            rows = play_log.read_text(encoding="utf-8", errors="replace").splitlines()
            parts += [f"== {play_log.name} (Anfang und Ende) ==", "\n".join(rows[:1] + ["…"] + rows[1:][-80:])]

        launcher_log = HOME / "launcher.log"
        if launcher_log.is_file():
            tail = launcher_log.read_text(encoding="utf-8", errors="replace").splitlines()[-6:]
            parts += ["== launcher.log (Ende) ==", "\n".join(tail)]

        runs = sorted((self._data_dir() / "runs").glob("*-failed.csv"), key=lambda p: p.stat().st_mtime)
        if runs:
            parts += [f"== {runs[-1].name} ==", runs[-1].read_text(encoding="utf-8", errors="replace").strip()]

        monitor = HOME / "monitor.csv"
        if monitor.is_file():
            rows = monitor.read_text(encoding="utf-8-sig", errors="replace").splitlines()
            samples = [r for r in rows[1:] if r and not r.startswith("#")]
            if samples:
                pid = samples[-1].split(",")[1]
                run = [r for r in samples if r.split(",")[1] == pid]
                step = max(1, len(run) // 20)
                picked = run[::step] + ([run[-1]] if (len(run) - 1) % step else [])
                parts += [f"== monitor.csv (letzter Lauf, {len(run)} Messungen) ==", "\n".join(rows[:1] + picked)]

        data = self.collect()
        keys = ("runner", "build", "release_tag", "local_sha", "built_sha")
        lines = [f"{k}: {data.get(k)}" for k in keys] + [f"nvidia_files: {has_nvidia_files(data)}"]
        if MENU_FILE.is_file():
            lines += MENU_FILE.read_text(encoding="utf-8", errors="replace").splitlines()
        parts += ["== Einstellungen ==", "\n".join(lines)]

        self.root.clipboard_clear()
        self.root.clipboard_append("\n\n".join(parts) + "\n")
        self.root.update()
        self.write(tr("Absturzbericht in die Zwischenablage kopiert."))
        messagebox.showinfo("Victory", tr("Absturzbericht kopiert. Einfach im Chat einfügen (Strg+V)."))

    # ---------- events ----------

    def _drain(self) -> None:
        try:
            while True:
                kind, payload = self.events.get_nowait()
                self._on_event(kind, payload)
        except queue.Empty:
            pass
        self.root.after(100, self._drain)

    def _on_event(self, kind: str, payload) -> None:
        if kind == "preload-line":
            self._on_preload_line(payload)
            return
        if kind == "preload-count":
            if self.busy == "preload":
                self.preload.observe(*payload)
                self._refresh_preload(self.collect())
            return
        if kind == "preload-end":
            self._on_preload_end(payload)
        elif kind == "news":
            self._on_news(payload)
        elif kind == "log":
            self.write(payload)
        elif kind == "update-text":
            self.update_text, self.update_color = payload
        elif kind == "progress":
            self.update_text = tr("Lade neue Version … {percent} %", percent=int(payload * 100))
            self.update_color = WARN
        elif kind == "build-line":
            self.write(payload)
            nice = friendly_cargo_line(payload)
            if nice:
                self.build_line = nice
        elif kind == "build-done":
            self.busy = ""
            self.build_line = ""
            if payload:
                self.settings["built_sha"] = self.build_started_sha or self.settings.get("local_sha") or ""
                save_settings(self.settings)
                self.write(tr("Build fertig."))
            self._try_apply_pending()
        elif kind == "idle":
            self.busy = ""
        elif kind == "error":
            was_launcher = self.busy == "launcher"
            self.busy = ""
            self.write(payload)
            if was_launcher:
                self._draw_update_btn()
            messagebox.showerror("Victory", payload)
        elif kind == "launcher-same":
            self.busy = ""
            self.settings["launcher_sha"] = payload["sha"]
            save_settings(self.settings)
            self._draw_update_btn()
            messagebox.showinfo("Victory", tr("Der Launcher ist aktuell."))
        elif kind == "launcher-ready":
            self._offer_launcher_update(payload)
        elif kind == "updated":
            self.busy = ""
            self.settings["local_sha"] = payload["sha"]
            self.settings["last_message"] = payload.get("message") or ""
            save_settings(self.settings)
            if (REPO / "Cargo.toml").is_file():
                write_victory_toml(self.collect())
            self.update_text = tr("Neue Version installiert: {message}", message=payload.get("message") or short_sha(payload["sha"]))
            self.update_color = OK
            self.write(tr("Update installiert: {sha} {message}", sha=short_sha(payload["sha"]), message=payload.get("message") or "").rstrip())
            if self.runner.get() == "built" and self.auto_update.get() and CARGO.is_file() and not self._play_alive():
                self.root.after(300, lambda: self.start_build(auto=True))
        elif kind == "same":
            self.busy = ""
            self.settings["local_sha"] = payload["sha"]
            self.settings["last_message"] = payload.get("message") or ""
            save_settings(self.settings)
            when = datetime.now().strftime("%H:%M")
            message = payload.get("message") or ""
            self.update_text = tr("Aktuell (geprüft um {when})").format(when=when) + (tr("  ·  Letzte Änderung: {message}").format(message=message) if message else "")
            self.update_color = OK
        elif kind == "release-info":
            self.busy = ""
            self._offer_release(payload)
        elif kind == "release-text":
            self.release_text = payload
        elif kind == "release-done":
            self.busy = ""
            self.settings["release_tag"] = payload
            save_settings(self.settings)
            self.release_text = f"Release {payload} installiert."
            self.write(f"Release {payload} in den Spielordner geladen.")
        elif kind == "need-apply":
            self.pending_zip = Path(payload["zip"])
            self.pending_sha = payload["sha"]
            self.pending_message = payload.get("message") or ""
            self.busy = ""
            self.update_text = tr("Neue Version geladen. Wird installiert, sobald Spiel und Build fertig sind.")
            self.update_color = WARN
            self._try_apply_pending()
        self.refresh()

    # ---------- updates ----------

    def _startup_update(self) -> None:
        if self.auto_update.get():
            self.kick_update()
            return
        if not (REPO / "Cargo.toml").is_file():
            self.update_text = tr("Zum Spielen reicht die Release. Quellcode nur, wenn du selbst bauen willst.")
            self.update_color = FAINT
            self.refresh()
            return
        self.update_text = tr("Automatische Updates sind aus. Klick „Jetzt prüfen“.")
        self.update_color = FAINT
        self.refresh()

    def _schedule_update(self) -> None:
        if self.auto_update.get() and not self.busy:
            self.kick_update()
        self.root.after(CHECK_MS, self._schedule_update)

    def kick_update(self) -> None:
        if self.busy:
            return
        self.busy = "update"
        self.update_text = tr("Prüfe GitHub …")
        self.update_color = WARN
        self.refresh()
        threading.Thread(target=self._update_worker, daemon=True).start()

    def _update_worker(self) -> None:
        try:
            installed = (REPO / "Cargo.toml").is_file()
            local_sha = self.settings.get("local_sha") or ""
            try:
                head = github_head()
            except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
                if installed:
                    self.events.put(("log", tr("GitHub nicht erreichbar: {exc}").format(exc=exc)))
                    self.events.put(("update-text", (tr("GitHub gerade nicht erreichbar. Es wird später erneut geprüft."), WARN)))
                    self.events.put(("idle", None))
                    return
                if not LOCAL_ZIP.is_file():
                    raise RuntimeError(tr("GitHub ist nicht erreichbar und die Zip in Downloads fehlt.")) from exc
                self.events.put(("log", tr("GitHub nicht erreichbar ({exc}). Installiere die Zip aus Downloads.").format(exc=exc)))
                extract_source(LOCAL_ZIP, REPO)
                self.events.put(("updated", {"sha": "local-zip", "message": tr("aus Downloads installiert")}))
                return

            remote = head["sha"]
            if installed and local_sha == remote:
                self.events.put(("same", head))
                return

            archive = HOME / "_update.zip"
            self.events.put(("log", tr("Lade {sha}: {message}", sha=short_sha(remote), message=head.get("message") or "")))
            download_zip(archive, lambda fraction: self.events.put(("progress", fraction)))
            if self._play_alive() or self.busy == "build":
                self.events.put(("need-apply", {"zip": str(archive), "sha": remote, "message": head.get("message") or ""}))
                return
            extract_source(archive, REPO)
            archive.unlink(missing_ok=True)
            self.events.put(("updated", head))
        except Exception as exc:
            log_line(traceback.format_exc())
            self.events.put(("error", tr("Update fehlgeschlagen: {exc}").format(exc=exc)))

    def _try_apply_pending(self) -> None:
        if not self.pending_zip or self.busy or self._play_alive():
            return
        archive, sha, message = self.pending_zip, self.pending_sha, self.pending_message
        self.pending_zip = None
        self.busy = "update"
        self.update_text = tr("Installiere neue Version …")
        self.update_color = WARN

        def worker() -> None:
            try:
                extract_source(archive, REPO)
                archive.unlink(missing_ok=True)
                self.events.put(("updated", {"sha": sha, "message": message}))
            except Exception as exc:
                log_line(traceback.format_exc())
                self.events.put(("error", tr("Update fehlgeschlagen: {exc}").format(exc=exc)))

        threading.Thread(target=worker, daemon=True).start()

    # ---------- notifications ----------

    def _fetch_news(self, schedule: bool = True) -> None:
        def worker() -> None:
            try:
                self.events.put(("news", github_news()))
            except Exception as exc:
                log_line(f"news: {exc}")

        threading.Thread(target=worker, daemon=True).start()
        if schedule:
            self.root.after(CHECK_MS, self._fetch_news)

    def _on_news(self, payload: dict) -> None:
        self.news = payload
        s = self.settings
        if not s.get("news_seen_at"):
            # First time: what is installed counts as read, everything after it is new.
            local = s.get("local_sha") or ""
            match = next((c for c in payload["commits"] if c["id"] == local), None)
            items = self._news_items()
            s["news_seen_at"] = match["date"] if match else (items[0]["date"] if items else "")
            save_settings(s)
        release = payload.get("release")
        exe = release_exe(self.collect())
        if release and not s.get("release_tag") and exe and exe.is_file():
            # A victory.exe downloaded after the release came out is that release.
            try:
                published = datetime.fromisoformat(release["date"].replace("Z", "+00:00")).timestamp()
            except ValueError:
                published = 0
            if published and exe.stat().st_mtime >= published:
                s["release_tag"] = release["tag"]
                save_settings(s)
        if self.news_panel:
            self.news_unread_shown |= {i["id"] for i in self._news_unread()}
            self._mark_news_read()
            self._build_news_panel()
        self.bell_key = None

    def _news_items(self) -> list[dict]:
        if not self.news:
            return []
        items = list(self.news["commits"]) + ([self.news["release"]] if self.news.get("release") else [])
        return sorted(items, key=lambda i: i["date"], reverse=True)

    def _news_unread(self) -> list[dict]:
        seen = self.settings.get("news_seen_at") or ""
        return [i for i in self._news_items() if i["date"] > seen]

    def _news_actions(self) -> list[tuple]:
        """Updates that can be done right now: (title, text, button, command)."""
        if not self.news:
            return []
        s = self.settings
        runner = self.runner.get()
        local, built = s.get("local_sha") or "", s.get("built_sha") or ""
        commits = self.news["commits"]
        actions = []
        if runner == "built":
            if commits and commits[0]["id"] != local and self.busy != "update":
                actions.append((tr("Neuer Quellcode auf GitHub"), commits[0]["title"], tr("Aktualisieren"), self.kick_update))
            elif local and built != local and self.busy != "build":
                actions.append(
                    (
                        tr("Update geladen, noch nicht gebaut"),
                        tr("Gebaut ist {old}, neu ist {new}.", old=short_sha(built), new=short_sha(local)),
                        tr("Jetzt neu bauen"),
                        self.start_build,
                    )
                )
        release = self.news.get("release")
        if (
            runner == "release"
            and release
            and release.get("asset")
            and release["tag"] != (s.get("release_tag") or "")
            and self.busy != "release"
        ):
            actions.append(
                (
                    tr("Neue Release {tag}", tag=release["tag"]),
                    tr("Die fertige victory.exe für deinen Spielordner."),
                    tr("Laden"),
                    lambda asset=release["asset"]: self._offer_release(asset, confirm=False),
                )
            )
        return actions

    def _bell_badge(self) -> str:
        if self._news_actions():
            return "!"
        unread = len(self._news_unread())
        return "" if not unread else ("9+" if unread > 9 else str(unread))

    def _draw_bell(self) -> None:
        c = self.header
        w = c.winfo_width()
        if w < 10:
            return
        badge = self._bell_badge()
        if self.bell_shown is not None and badge != self.bell_shown:
            self.bell_pop_at = time.monotonic()
        self.bell_shown = badge
        opened = self.news_panel is not None
        key = (w, badge, opened)
        if key == self.bell_key:
            return
        self.bell_key = key
        c.delete("bell")
        bx, by = w - 46, 38
        tags = ("bell",)
        c.create_oval(bx - 21, by - 21, bx + 21, by + 21, fill="#2b0b4d", outline=PINK if opened else "#ffd9ec", width=2 if opened else 1, tags=tags)
        c.create_oval(bx - 2, by - 14, bx + 2, by - 10, fill="#ffffff", outline="", tags=tags)
        c.create_polygon(
            bx - 9, by + 6, bx - 8, by - 2, bx - 6, by - 9, bx, by - 11, bx + 6, by - 9, bx + 8, by - 2, bx + 9, by + 6,
            fill="#ffffff", outline="", smooth=True, tags=tags,
        )
        c.create_line(bx - 10, by + 6, bx + 10, by + 6, fill="#ffffff", width=4, capstyle="round", tags=tags)
        c.create_oval(bx - 3, by + 8, bx + 3, by + 14, fill="#ffffff", outline="", tags=tags)
        if badge:
            half = 9 if len(badge) == 1 else 12
            x, y = bx + 15, by - 15
            c.create_oval(x - half, y - 9, x + half, y + 9, fill="#ff3b30", outline="#2b0b4d", width=2, tags=tags)
            c.create_text(x, y, text=badge, fill="#ffffff", font=(FONT_BLACK, 9), tags=tags)
        age = time.monotonic() - self.bell_pop_at
        if 0 < age < 0.42:
            t = age / 0.42
            radius = 22 + 18 * ease_out(t)
            c.create_oval(
                bx - radius, by - radius, bx + radius, by + radius,
                outline=lerp("#ffffff", "#ff2e88", t), width=2, tags=tags,
            )
            self.bell_key = None
            self.root.after(16, self._draw_bell)
        c.tag_bind("bell", "<Button-1>", lambda _e: self.toggle_news())
        c.tag_bind("bell", "<Enter>", lambda _e: c.configure(cursor="hand2"))
        c.tag_bind("bell", "<Leave>", lambda _e: c.configure(cursor=""))

    def _paint_flag(self, canvas, cx: float, cy: float, tags: tuple = ()) -> None:
        canvas.create_oval(cx - 18, cy - 18, cx + 18, cy + 18, fill="#2b0b4d", outline="#ffd9ec", width=1, tags=tags)
        x, y, w, h = cx - 11, cy - 7, 22, 14
        if LANG == "de":
            band = h / 3
            canvas.create_rectangle(x, y, x + w, y + band, fill="#000000", outline="", tags=tags)
            canvas.create_rectangle(x, y + band, x + w, y + 2 * band, fill="#DD0000", outline="", tags=tags)
            canvas.create_rectangle(x, y + 2 * band, x + w, y + h, fill="#FFCE00", outline="", tags=tags)
        else:
            canvas.create_rectangle(x, y, x + w, y + h, fill="#012169", outline="", tags=tags)
            canvas.create_line(x, y, x + w, y + h, fill="#ffffff", width=3, tags=tags)
            canvas.create_line(x + w, y, x, y + h, fill="#ffffff", width=3, tags=tags)
            canvas.create_line(x, y, x + w, y + h, fill="#C8102E", width=1, tags=tags)
            canvas.create_line(x + w, y, x, y + h, fill="#C8102E", width=1, tags=tags)
            canvas.create_rectangle(x, cy - 2.2, x + w, cy + 2.2, fill="#ffffff", outline="", tags=tags)
            canvas.create_rectangle(cx - 2.2, y, cx + 2.2, y + h, fill="#ffffff", outline="", tags=tags)
            canvas.create_rectangle(x, cy - 1.2, x + w, cy + 1.2, fill="#C8102E", outline="", tags=tags)
            canvas.create_rectangle(cx - 1.2, y, cx + 1.2, y + h, fill="#C8102E", outline="", tags=tags)
        canvas.create_rectangle(x, y, x + w, y + h, outline="#1a1020", width=1, tags=tags)

    def _draw_update_btn(self) -> None:
        c = self.header
        width = c.winfo_width()
        if width < 10:
            return
        c.delete("launcher-update")
        label = "…" if self.busy == "launcher" else tr("Update")
        text_w = tkfont.Font(family=FONT_SEMI, size=10).measure(label)
        pill_w = text_w + 28
        right = width - 132
        left = right - pill_w
        top, bottom = 24, 52
        tags = ("launcher-update",)
        c.create_oval(left, top, left + 28, bottom, fill="#2b0b4d", outline="#ffd9ec", width=1, tags=tags)
        c.create_oval(right - 28, top, right, bottom, fill="#2b0b4d", outline="#ffd9ec", width=1, tags=tags)
        c.create_rectangle(left + 14, top, right - 14, bottom, fill="#2b0b4d", outline="", tags=tags)
        c.create_line(left + 14, top, right - 14, top, fill="#ffd9ec", tags=tags)
        c.create_line(left + 14, bottom, right - 14, bottom, fill="#ffd9ec", tags=tags)
        c.create_text((left + right) / 2, 38, text=label, fill="#ffffff", font=(FONT_SEMI, 10), tags=tags)
        c.tag_bind("launcher-update", "<Button-1>", lambda _e: self.update_launcher())
        c.tag_bind("launcher-update", "<Enter>", lambda _e: c.configure(cursor="hand2"))
        c.tag_bind("launcher-update", "<Leave>", lambda _e: c.configure(cursor=""))

    def update_launcher(self) -> None:
        if self.busy or self._play_alive():
            messagebox.showinfo("Victory", tr("Es läuft gerade schon etwas. Bitte kurz warten."))
            return
        self.busy = "launcher"
        self._draw_update_btn()
        self.write(tr("Prüfe den Launcher auf GitHub …"))
        threading.Thread(target=self._launcher_update_worker, daemon=True).start()

    def _launcher_update_worker(self) -> None:
        folder = HOME / "_launcher_update"
        try:
            head = launcher_head()
            remote = head.get("sha") or ""
            if remote and remote == (self.settings.get("launcher_sha") or ""):
                self.events.put(("launcher-same", head))
                return
            if folder.exists():
                shutil.rmtree(folder, ignore_errors=True)
            download_launcher(folder)
            changed = False
            for name in ("launcher.py", "backend.py", "i18n.py"):
                current = HOME / name
                downloaded = folder / name
                if not current.is_file() or current.read_bytes() != downloaded.read_bytes():
                    changed = True
                    break
            if not changed:
                shutil.rmtree(folder, ignore_errors=True)
                self.events.put(("launcher-same", head))
                return
            self.events.put(("launcher-ready", head))
        except Exception as exc:
            log_line(traceback.format_exc())
            shutil.rmtree(folder, ignore_errors=True)
            self.events.put(("error", tr("Launcher-Update fehlgeschlagen: {exc}").format(exc=exc)))

    def _offer_launcher_update(self, payload: dict) -> None:
        folder = HOME / "_launcher_update"
        short = short_sha(payload.get("sha") or "")
        message = payload.get("message") or ""
        ok = messagebox.askyesno(
            "Victory",
            tr(
                "Neue Launcher-Version auf GitHub ({sha}). {message}\n\nJetzt laden und den Launcher neu starten?",
                sha=short,
                message=message,
            ),
        )
        if not ok:
            self.busy = ""
            shutil.rmtree(folder, ignore_errors=True)
            self._draw_update_btn()
            return
        if self._play_alive() or self.busy == "preload":
            self.busy = ""
            self._draw_update_btn()
            messagebox.showinfo("Victory", tr("Es läuft gerade schon etwas. Bitte kurz warten."))
            return
        try:
            apply_launcher_update(folder, HOME)
            shutil.rmtree(folder, ignore_errors=True)
            self.settings["launcher_sha"] = payload.get("sha") or ""
            save_settings(self.settings)
            self.write(tr("Launcher aktualisiert. Starte neu …"))
            self.root.after(200, self._restart)
        except Exception as exc:
            log_line(traceback.format_exc())
            self.busy = ""
            self._draw_update_btn()
            messagebox.showerror("Victory", tr("Launcher-Update fehlgeschlagen: {exc}").format(exc=exc))

    def _draw_flag(self) -> None:
        c = self.header
        width = c.winfo_width()
        if width < 10:
            return
        c.delete("flag")
        self._paint_flag(c, width - 100, 38, ("flag",))
        c.tag_bind("flag", "<Button-1>", lambda _e: self.toggle_language())
        c.tag_bind("flag", "<Enter>", lambda _e: c.configure(cursor="hand2"))
        c.tag_bind("flag", "<Leave>", lambda _e: c.configure(cursor=""))

    def toggle_news(self) -> None:
        if self.news_panel:
            self.close_news()
        else:
            self.open_news()

    def open_news(self) -> None:
        self.news_unread_shown = {i["id"] for i in self._news_unread()}
        self._mark_news_read()
        self._build_news_panel()
        if not self.news:
            self._fetch_news(schedule=False)
        self.bell_key = None
        self._draw_bell()

    def close_news(self) -> None:
        if not self.news_panel:
            return
        self.news_panel.destroy()
        self.news_panel = None
        self.news_unread_shown = set()
        self.bell_key = None
        self._draw_bell()

    def _mark_news_read(self) -> None:
        items = self._news_items()
        if items and items[0]["date"] > (self.settings.get("news_seen_at") or ""):
            self.settings["news_seen_at"] = items[0]["date"]
            save_settings(self.settings)

    def _news_action(self, command) -> None:
        self.close_news()
        command()
        self.refresh()

    def _build_news_panel(self) -> None:
        if self.news_panel:
            self.news_panel.destroy()
        width = 420
        panel = tk.Frame(self.root, bg=SURFACE, highlightthickness=1, highlightbackground=PINK)
        panel.place(relx=1.0, x=-22, y=66, anchor="ne", width=width)
        self.news_panel = panel

        head = tk.Frame(panel, bg=SURFACE)
        head.pack(fill="x", padx=16, pady=(14, 10))
        tk.Label(head, text=tr("Neuigkeiten"), bg=SURFACE, fg=TEXT, font=(FONT_SEMI, 13)).pack(side="left")
        close = tk.Label(head, text="✕", bg=SURFACE, fg=MUTED, font=(FONT_SEMI, 11), cursor="hand2")
        close.pack(side="right")
        close.bind("<Button-1>", lambda _e: self.close_news())
        github = tk.Label(head, text="GitHub ↗", bg=SURFACE, fg=PINK, font=(FONT_SEMI, 9), cursor="hand2")
        github.pack(side="right", padx=(0, 14))
        github.bind("<Button-1>", lambda _e: webbrowser.open(REPO_PAGE))
        tk.Frame(panel, bg=BORDER, height=1).pack(fill="x")

        canvas = tk.Canvas(panel, bg=SURFACE, highlightthickness=0, bd=0)
        canvas.pack(fill="both", expand=True)
        inner = tk.Frame(canvas, bg=SURFACE)
        canvas.create_window(0, 0, window=inner, anchor="nw", width=width - 2)
        self.news_canvas = canvas

        for title, text, button, command in self._news_actions():
            box = tk.Frame(inner, bg="#2a1238", highlightthickness=1, highlightbackground=PINK)
            box.pack(fill="x", padx=12, pady=(12, 0))
            mark = tk.Canvas(box, width=26, height=26, bg="#2a1238", highlightthickness=0, bd=0)
            mark.grid(row=0, column=0, rowspan=2, padx=(12, 10), pady=12, sticky="n")
            mark.create_oval(1, 1, 25, 25, fill="#ff3b30", outline="")
            mark.create_text(13, 13, text="!", fill="#ffffff", font=(FONT_BLACK, 11))
            tk.Label(box, text=title, bg="#2a1238", fg=TEXT, font=(FONT_SEMI, 10), anchor="w").grid(
                row=0, column=1, sticky="w", pady=(10, 0)
            )
            tk.Label(
                box, text=text, bg="#2a1238", fg=MUTED, font=(FONT, 9), anchor="w", justify="left", wraplength=230
            ).grid(row=1, column=1, sticky="w", pady=(0, 10))
            box.columnconfigure(1, weight=1)
            HoverButton(box, button, lambda c=command: self._news_action(c), kind="accent", padx=12, pady=5).grid(
                row=0, column=2, rowspan=2, padx=12
            )

        items = self._news_items()
        caption = tr("NEUESTE ÄNDERUNGEN") if items else (tr("LÄDT VON GITHUB …") if self.news is None else tr("KEINE NEUIGKEITEN"))
        tk.Label(inner, text=caption, bg=SURFACE, fg=FAINT, font=(FONT_SEMI, 8), anchor="w").pack(
            fill="x", padx=16, pady=(14, 4)
        )
        for item in items:
            self._news_row(inner, item, width)

        inner.update_idletasks()
        full = inner.winfo_reqheight() + 8
        canvas.configure(
            height=min(full, max(220, self.root.winfo_height() - 160)), scrollregion=(0, 0, width, full)
        )
        if not getattr(self, "news_wheel_bound", False):
            self.root.bind_all("<MouseWheel>", self._news_wheel, add="+")
            self.news_wheel_bound = True
        panel.place_configure(y=46)

        def frame(t: float, panel=panel) -> None:
            if self.news_panel is panel:
                panel.place_configure(y=46 + 20 * t)

        glide(panel, "slide", 0.26, frame)

    def _news_row(self, parent, item: dict, width: int) -> None:
        unread = item["id"] in self.news_unread_shown
        row = tk.Frame(parent, bg=SURFACE, cursor="hand2")
        row.pack(fill="x", padx=6)
        dot = tk.Canvas(row, width=10, height=10, bg=SURFACE, highlightthickness=0, bd=0)
        dot.grid(row=0, column=0, padx=(10, 8), pady=(14, 0), sticky="n")
        if unread:
            dot.create_oval(1, 1, 9, 9, fill=PINK, outline="")
        widgets = [row, dot]
        title = tk.Label(
            row, text=item["title"], bg=SURFACE, fg=TEXT, font=(FONT_SEMI, 10), anchor="w", justify="left",
            wraplength=width - 70,
        )
        title.grid(row=0, column=1, sticky="w", pady=(10, 0))
        release = item["kind"] == "release"
        meta_text = ("RELEASE  ·  " if release else f"{item['id'][:7]}  ·  ") + relative_time(item["date"])
        meta = tk.Label(row, text=meta_text, bg=SURFACE, fg=TEAL if release else FAINT, font=(FONT_SEMI, 8), anchor="w")
        meta.grid(row=1, column=1, sticky="w")
        widgets += [title, meta]
        if item.get("excerpt"):
            excerpt = tk.Label(
                row, text=item["excerpt"], bg=SURFACE, fg=MUTED, font=(FONT, 9), anchor="w", justify="left",
                wraplength=width - 70,
            )
            excerpt.grid(row=2, column=1, sticky="w", pady=(2, 0))
            widgets.append(excerpt)
        tk.Frame(row, bg=SURFACE, height=10).grid(row=3, column=1)
        row.columnconfigure(1, weight=1)
        tk.Frame(parent, bg=BORDER, height=1).pack(fill="x", padx=16)

        tone = {"color": SURFACE}

        def paint(color: str) -> None:
            for widget in widgets:
                widget.configure(bg=color)

        def fade(target: str) -> None:
            start = tone["color"]

            def frame(t: float, start: str = start, target: str = target) -> None:
                tone["color"] = lerp(start, target, t)
                paint(tone["color"])

            glide(row, "bg", 0.14, frame)

        for widget in widgets:
            widget.bind("<Enter>", lambda _e: fade(SURFACE_HI))
            widget.bind("<Leave>", lambda _e: fade(SURFACE))
            widget.bind("<Button-1>", lambda _e, url=item["url"]: webbrowser.open(url))

    def _news_wheel(self, event) -> None:
        if not self.news_panel or not str(event.widget).startswith(str(self.news_panel)):
            return
        self.news_canvas.yview_scroll(int(-event.delta / 120) * 3, "units")

    # ---------- release ----------

    def check_release(self) -> None:
        if self.busy or self._play_alive():
            return
        self.busy = "release"
        self.release_text = tr("Frage GitHub nach der neuesten Release …")
        self.refresh()

        def worker() -> None:
            try:
                self.events.put(("release-info", github_release()))
            except Exception as exc:
                log_line(traceback.format_exc())
                self.events.put(("release-text", ""))
                self.events.put(("error", tr("Release-Abfrage fehlgeschlagen: {exc}").format(exc=exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _offer_release(self, release: dict, confirm: bool = True) -> None:
        exe = release_exe(self.collect())
        if not exe:
            return
        installed = self.settings.get("release_tag") or ""
        if exe.is_file() and installed == release["tag"]:
            self.release_text = tr("Aktuell: {tag} ist die neueste Release.", tag=release["tag"])
            return
        if exe.is_file() and confirm:
            known = tr("Installiert: {installed}.").format(installed=installed) if installed else tr("Welche Version im Spielordner liegt, ist unbekannt.")
            if not messagebox.askyesno("Victory", tr("Neueste Release: {tag}\n{known}\n\nJetzt in den Spielordner laden?", tag=release["tag"], known=known)):
                self.release_text = tr("Neueste Release: {tag} (nicht geladen).", tag=release["tag"])
                return
        self.busy = "release"
        self.release_text = tr("Lade {tag} …", tag=release["tag"])

        def worker() -> None:
            try:
                install_release(
                    release,
                    exe,
                    lambda fraction: self.events.put(("release-text", tr("Lade {tag} … {percent} %", tag=release["tag"], percent=int(fraction * 100)))),
                )
                self.events.put(("release-done", release["tag"]))
            except Exception as exc:
                log_line(traceback.format_exc())
                self.events.put(("release-text", ""))
                self.events.put(("error", tr("Release-Download fehlgeschlagen: {exc}").format(exc=exc)))

        threading.Thread(target=worker, daemon=True).start()

    # ---------- NVIDIA files ----------

    def _tool_exe(self, data: dict) -> Path | None:
        for exe in (runner_exe(data), release_exe(data), victory_exe("release"), victory_exe("diag")):
            if exe and exe.is_file():
                return exe
        return None

    def get_dlss(self) -> None:
        self._fetch_files("get-dlss", "dlss", tr("NVIDIA-Dateien"))

    def get_fsr(self) -> None:
        self._fetch_files("get-fsr", "fsr", tr("AMD-Dateien"))

    def _fetch_files(self, command: str, busy: str, label: str) -> None:
        exe = self._tool_exe(self.collect())
        if self.busy or not exe:
            return
        try:
            self.dlss_proc = subprocess.Popen(
                [str(exe), command], cwd=exe.parent, creationflags=subprocess.CREATE_NEW_CONSOLE
            )
        except OSError as exc:
            messagebox.showerror("Victory", tr("Konnte nicht starten: {exc}").format(exc=exc))
            return
        self.busy = busy
        self.write(f"{exe} {command}")
        self.refresh()
        self.root.after(1000, lambda: self._watch_fetch(label))

    def _watch_fetch(self, label: str) -> None:
        if self.dlss_proc and self.dlss_proc.poll() is None:
            self.root.after(1000, lambda: self._watch_fetch(label))
            return
        code = self.dlss_proc.poll() if self.dlss_proc else None
        self.busy = ""
        self.write(tr("{label}: fertig (Code {code}).").format(label=label, code=code))
        if code not in (0, None):
            messagebox.showwarning("Victory", tr("Download der {label} fehlgeschlagen (Code {code}).").format(label=label, code=code))
        self.refresh()

    def open_play_logs(self) -> None:
        if PLAY_LOGS.is_dir():
            os.startfile(PLAY_LOGS)
        elif VICTORY_HOME.is_dir():
            os.startfile(VICTORY_HOME)
        else:
            messagebox.showinfo("Victory", tr("Noch keine Spiel-Logs vorhanden."))

    # ---------- shader preload ----------

    def start_preload(self) -> None:
        if self.busy:
            messagebox.showinfo("Victory", tr("Es läuft gerade schon etwas. Bitte kurz warten."))
            return
        self.save_now()
        data = self.collect()
        ready, title, sub = self._readiness(data)
        if not ready:
            messagebox.showinfo("Victory", f"{title}\n\n{sub}")
            return
        command = preload_command(data)
        self.preload = PreloadProgress(int(self.settings.get("preload_shaders") or 0))
        self.preload_child = 0
        self.preload_cancelled = False
        self.preload_began = self.preload_phase_began = time.monotonic()
        self.preload_box.configure(state="normal")
        self.preload_box.delete("1.0", "end")
        self.preload_box.configure(state="disabled")
        self._preload_log("> " + " ".join(command))
        self.write("Shader vorladen: " + " ".join(command))
        watcher = PreloadWatcher(data.get("cache_dir") or "")
        quiet = quiet_children()
        try:
            proc = subprocess.Popen(
                command,
                cwd=Path(command[0]).parent,
                env=play_env(data),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except OSError as exc:
            messagebox.showerror("Victory", tr("Konnte nicht starten: {exc}").format(exc=exc))
            return
        finally:
            restore_errors(quiet)
        silence_process(proc.pid)
        self.preload_proc = proc
        self.busy = "preload"
        self.refresh()
        self.root.after(40, self._animate_preload)
        threading.Thread(target=self._preload_reader, args=(proc,), daemon=True).start()
        threading.Thread(target=self._preload_counter, args=(watcher,), daemon=True).start()

    def _preload_counter(self, watcher: PreloadWatcher) -> None:
        while self.busy == "preload":
            phase = self.preload.phase
            files = watcher.shader_files() if phase in ("start", "shaders") else None
            self.events.put(("preload-count", (files, watcher.warm_lines())))
            time.sleep(0.25)

    def _preload_reader(self, proc: subprocess.Popen) -> None:
        # `victory play --preload` sets up the game's settings, runs `victory preload` as a child
        # and then starts the game. Once the child runs, the parent is ended: the child keeps the
        # settings and goes on alone, and no game starts.
        handed_over = False
        assert proc.stdout is not None
        for raw in proc.stdout:
            line = raw.rstrip()
            self.events.put(("preload-line", line))
            if not handed_over and line.startswith("Preloading shaders"):
                kids = child_pids(proc.pid)
                if kids:
                    self.preload_child = kids[0]
                    silence_process(kids[0])
                    proc.kill()
                    handed_over = True
            if not handed_over and "Starting the game." in line:
                kill_tree(proc.pid)
                handed_over = True
        self.events.put(("preload-end", proc.wait()))

    def cancel_preload(self) -> None:
        if self.busy != "preload":
            return
        self.preload_cancelled = True
        if self.preload_child:
            kill_tree(self.preload_child)
        if self.preload_proc and self.preload_proc.poll() is None:
            kill_tree(self.preload_proc.pid)
        self._preload_log(tr("Abgebrochen."))

    def _preload_log(self, text: str) -> None:
        box = self.preload_box
        box.configure(state="normal")
        box.insert("end", text + "\n")
        lines = int(box.index("end-1c").split(".")[0])
        if lines > 400:
            box.delete("1.0", f"{lines - 400}.0")
        box.see("end")
        box.configure(state="disabled")

    def _on_preload_line(self, line: str) -> None:
        before = self.preload.phase
        self.preload.feed(line)
        if self.preload.phase != before:
            self.preload_phase_began = time.monotonic()
        if line.strip():
            self._preload_log(line)
            log_line(f"preload: {line}")

    def _on_preload_end(self, code) -> None:
        self.busy = ""
        self.preload_proc = None
        minutes = (time.monotonic() - self.preload_began) / 60
        p = self.preload
        if self.preload_cancelled:
            self.preload_result = (tr("Vorladen abgebrochen"), tr("Was fertig ist, bleibt. Beim nächsten Mal geht es dort weiter."))
        elif p.result == "ok":
            if p.shaders_found:
                self.settings["preload_shaders"] = p.shaders_found
                save_settings(self.settings)
            self.preload_result = (
                tr("Shader vorgeladen"),
                tr("Fertig in {minutes} min. Nach einem Victory-Update oder neuen Grafiktreiber erneut vorladen.", minutes=f"{minutes:.1f}"),
            )
            self.write(tr("Shader vorgeladen in {minutes} min.", minutes=f"{minutes:.1f}"))
            if self.preload_then_play.get():
                self._preload_log(tr("Starte das Spiel …"))
                self.root.after(600, self.start_game)
        else:
            self.preload_result = (tr("Vorladen fehlgeschlagen"), tr("Code {code}. Die Ausgabe steht in der Box darunter.").format(code=code))
            self.write(tr("Vorladen fehlgeschlagen (Code {code}).").format(code=code))
            hint = ""
            if p.phase == "start":
                hint = tr("\n\nIst die victory.exe zu alt für --preload? Unter „Programm“ die Release prüfen.")
            messagebox.showwarning("Victory", tr("Das Vorladen ist nicht durchgelaufen (Code {code}).{hint}").format(code=code, hint=hint))
        self._draw_preload_bar()

    def _refresh_preload(self, data: dict) -> None:
        if self.busy == "preload":
            fraction = self.preload.fraction()
            percent = "" if fraction is None else f"  ·  {int(fraction * 100)} %"
            self.preload_title.configure(text=self.preload.label() + percent)
            elapsed = time.monotonic() - self.preload_began
            sub = tr("Läuft seit {time}", time=f"{int(elapsed // 60)}:{int(elapsed % 60):02d}")
            sub += "  ·  " + self._playable_text()
            self.preload_sub.configure(text=sub)
            self.preload_btn.set_enabled(False)
            self.preload_cancel_btn.set_enabled(True)
        else:
            title, sub = self.preload_result
            self.preload_title.configure(text=title)
            self.preload_sub.configure(
                text=sub or tr("Beim ersten Mal dauert es lange. Abgebrochen geht es beim nächsten Mal dort weiter.")
            )
            ready = self._readiness(data)[0]
            self.preload_btn.set_enabled(not self.busy and ready)
            self.preload_cancel_btn.set_enabled(False)

    def _animate_preload(self) -> None:
        self.preload_anim = (self.preload_anim + 0.01) % 1.0
        self._draw_preload_bar()
        if self.busy == "preload":
            self.root.after(40, self._animate_preload)

    def _playable_text(self) -> str:
        """WoW-style: a rough time until the game runs smoothly, then until the rest is packed."""
        p = self.preload
        fraction = p.fraction()
        minutes = playable_minutes(
            fraction,
            time.monotonic() - self.preload_began,
            p.phase,
            p.done,
            p.total,
            time.monotonic() - self.preload_phase_began,
        )
        if fraction is not None and fraction >= 0.85:
            if minutes is None or minutes <= 0:
                return tr("Jetzt spielbar")
            if minutes < 1:
                return tr("Jetzt spielbar · Rest unter einer Minute")
            return tr("Jetzt spielbar · Rest etwa {time}", time=self._span_text(minutes))
        if minutes is None:
            return tr("Spielbar wird geschätzt …")
        if minutes < 1:
            return tr("Spielbar in unter einer Minute")
        return tr("Spielbar in etwa {time}", time=self._span_text(minutes))

    @staticmethod
    def _span_text(minutes: float) -> str:
        if minutes >= 90:
            return tr("{n} Std.", n=max(1, round(minutes / 60)))
        return tr("{n} Min.", n=max(1, round(minutes)))

    def _preload_hover(self, event) -> None:
        width = max(1, self.preload_bar.winfo_width())
        x = event.x / width
        section = "shaders" if x < 0.25 else ("warm" if x < 0.85 else "library")
        if section != self.preload_hover:
            self.preload_hover = section
            self._draw_preload_bar()

    def _preload_leave(self, _event=None) -> None:
        if self.preload_hover is not None:
            self.preload_hover = None
            self._draw_preload_bar()

    def _draw_preload_bar(self) -> None:
        c = self.preload_bar
        c.delete("all")
        w = c.winfo_width()
        if w < 4:
            return
        running = self.busy == "preload"
        fraction = self.preload.fraction() if (running or self.preload.result) else 0.0
        top, bar_h = 28, 16
        track = SURFACE_HI
        c.create_rectangle(0, top, w, top + bar_h, fill=track, outline="")
        sections = (
            ("shaders", 0.0, 0.25, tr("Shader"), tr("Shader übersetzen: jedes Programm einmal umwandeln und speichern.")),
            ("warm", 0.25, 0.85, tr("Pipelines"), tr("Pipelines bauen: ab hier ist das Spiel flüssig spielbar.")),
            ("library", 0.85, 1.0, tr("Bibliothek"), tr("Pipeline-Bibliothek: packt die Pipelines für schnellere spätere Starts.")),
        )
        fill = hstrip(SUNSET[1:] + (YELLOW,), w, bar_h)
        self._preload_fill = fill
        c.create_image(0, top, image=fill, anchor="nw")
        if fraction is None:
            span = 0.25 * w
            band = max(24, int(span * 0.28))
            sweep = hstrip(BUTTON_STOPS, band, bar_h)
            self._preload_sweep = sweep
            c.create_image(int((self.preload_anim * 1.3 - 0.3) * span), top, image=sweep, anchor="nw")
            c.create_rectangle(int(span), top, w, top + bar_h, fill=track, outline="")
        else:
            filled = int(w * max(0.0, min(1.0, fraction)))
            if running and filled > 8:
                band = 36
                sweep = hstrip((PINK, "#ffffff", PINK), band, bar_h)
                self._preload_sweep = sweep
                c.create_image(int(self.preload_anim * (filled + band)) - band, top, image=sweep, anchor="nw")
            if filled < w:
                c.create_rectangle(filled, top, w, top + bar_h, fill=track, outline="")
        # Cuts between the three sections. A line drops from each cut to the names.
        label_y = top + bar_h + 22
        for edge in (0.25, 0.85):
            x = int(w * edge)
            c.create_rectangle(x - 1, top, x + 2, top + bar_h, fill=SURFACE, outline="")
            c.create_line(x, top + bar_h, x, label_y - 2, fill=TEAL if edge == 0.85 else FAINT)
        play_x = int(w * 0.85)
        c.create_polygon(
            play_x, top - 1,
            play_x + 5, top - 6,
            play_x, top - 11,
            play_x - 5, top - 6,
            fill=TEAL, outline="",
        )
        c.create_text(play_x, 1, text=tr("Spielbar"), anchor="n", fill=TEAL, font=(FONT_SEMI, 8))
        hint = tr("Die Markierung „Spielbar“ ist der Punkt, ab dem das Spiel flüssig läuft.")
        phase = self.preload.phase
        for key, start, end, name, sentence in sections:
            x0, x1 = int(w * start), int(w * end)
            hot = self.preload_hover == key
            if hot:
                c.create_rectangle(x0, top, x1, top + bar_h, outline=PINK, width=1)
                hint = sentence
            if hot or phase == key:
                color = PINK if hot else TEXT
            elif phase == "done" or (fraction or 0) >= end:
                color = MUTED
            else:
                color = FAINT
            c.create_text((x0 + x1) / 2, label_y, text=name, anchor="n", fill=color, font=(FONT_SEMI, 9))
        c.create_text(8, label_y + 20, text=hint, anchor="nw", fill=MUTED, font=(FONT, 8), width=max(20, w - 16))

    # ---------- build ----------

    def start_build(self, auto: bool = False) -> None:
        if self.busy:
            if not auto:
                messagebox.showinfo("Victory", tr("Es läuft gerade schon etwas. Bitte kurz warten."))
            return
        if not (REPO / "Cargo.toml").is_file():
            if not auto:
                messagebox.showerror("Victory", tr("Victory ist noch nicht heruntergeladen."))
            return
        if not CARGO.is_file():
            if not auto:
                messagebox.showerror(
                    "Victory",
                    tr("Rust fehlt.\n\nEinmal in PowerShell ausführen:\nwinget install --id Rustlang.Rustup -e\n\nAußerdem werden die Visual-Studio-Buildtools mit „Desktopentwicklung mit C++“ gebraucht."),
                )
            return
        if cargo_build_running():
            if not auto:
                messagebox.showinfo("Victory", tr("Es baut schon ein anderer Vorgang. Warte, bis er fertig ist."))
            return
        self.save_now()
        command = cargo_command(self.collect()["build"])
        self.busy = "build"
        self.build_line = tr("Starte Rust …")
        self.build_started_sha = self.settings.get("local_sha") or ""
        self.write(" ".join(command))
        self.refresh()
        self.root.after(30, self._animate)
        threading.Thread(target=self._build_worker, args=(command,), daemon=True).start()

    def _build_worker(self, command: list[str]) -> None:
        try:
            proc = subprocess.Popen(
                command,
                cwd=REPO,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
            assert proc.stdout is not None
            for line in proc.stdout:
                self.events.put(("build-line", line.rstrip()))
            code = proc.wait()
            if code != 0:
                self.events.put(("build-done", False))
                if code in (3221225786, -1073741510):
                    message = tr("Der Build wurde abgebrochen, weil schon ein anderer Build lief.")
                else:
                    message = tr("Der Build ist fehlgeschlagen (Code {code}). Details stehen unten im „Protokoll“.").format(code=code)
                self.events.put(("error", message))
                return
            self.events.put(("build-done", True))
        except Exception as exc:
            log_line(traceback.format_exc())
            self.events.put(("build-done", False))
            self.events.put(("error", tr("Build konnte nicht starten: {exc}").format(exc=exc)))

    # ---------- play ----------

    def open_bindings(self) -> None:
        try:
            path = ensure_bindings_file()
            os.startfile(path)  # noqa: S606 — Windows opens with the default editor
        except OSError as exc:
            messagebox.showerror("Victory", tr("Konnte bindings.ini nicht öffnen: {exc}").format(exc=exc))

    def start_game(self) -> None:
        self.save_now()
        data = self.collect()
        ready, title, sub = self._readiness(data)
        if not ready:
            messagebox.showinfo("Victory", f"{title}\n\n{sub}")
            return
        preloaded = self.preload.result == "ok" or int(self.settings.get("preload_shaders") or 0) > 0
        if not preloaded and not messagebox.askyesno(
            "Victory",
            tr("Die Shader sind noch nicht vorgeladen. Das Spiel kann dann ruckeln, weil es sie erst beim Spielen baut.\n\nTrotzdem jetzt spielen?"),
        ):
            return
        if self.menu_vars["VICTORY_MNK"].get() == "1":
            try:
                ensure_bindings_file()
            except OSError:
                pass
        command = play_command(data)
        self.write(tr("Starte ") + " ".join(command))
        try:
            self.play_proc = subprocess.Popen(
                command,
                cwd=Path(command[0]).parent,
                env=play_env(data),
                creationflags=subprocess.CREATE_NEW_CONSOLE,
            )
        except OSError as exc:
            messagebox.showerror("Victory", tr("Konnte nicht starten: {exc}").format(exc=exc))
            return
        self.refresh()
        self.root.after(1000, self._watch_play)

    def _watch_play(self) -> None:
        if self._play_alive():
            self.root.after(1000, self._watch_play)
            return
        code = self.play_proc.poll() if self.play_proc else None
        self.write(tr("Spiel beendet (Code {code}).").format(code=code))
        self.reload_menu()
        if code not in (0, None):
            messagebox.showwarning(
                "Victory",
                tr("Das Spiel wurde mit Code {code} beendet.\n\nUnter „Erweiterte Einstellungen“ → „Absturz kopieren“ landet der Bericht in der Zwischenablage.", code=code),
            )
        self.refresh()
        self._try_apply_pending()

    def run(self) -> None:
        self.root.mainloop()


def main() -> None:
    if "--install-only" in sys.argv:
        head = github_head()
        archive = HOME / "_update.zip"
        print(f"downloading {head['sha'][:7]} {head.get('message') or ''}")
        download_zip(archive, lambda fraction: print(f"{int(fraction * 100)}%", end="\r", flush=True))
        print()
        extract_source(archive, REPO)
        archive.unlink(missing_ok=True)
        settings = load_settings()
        settings["local_sha"] = head["sha"]
        settings["last_message"] = head.get("message") or ""
        save_settings(settings)
        print(f"installed {head['sha']}")
        return
    if "--self-test" in sys.argv:
        sample = dict(DEFAULTS)
        sample["game_dir"] = r"D:\spiele\titel"
        sample["exe"] = r"D:\spiele\titel\game_scarlett_master.exe"
        sample["cache_dir"] = r"D:\cache"
        assert play_command(sample) == [r"D:\spiele\titel\victory.exe"]
        sample["runner"] = "built"
        assert play_command(sample)[1:] == ["play", sample["exe"]]
        env = play_env(sample)
        assert env["VICTORY_CACHE_DIR"] == r"D:\cache"
        assert not any(k.startswith("VICTORY_") and k != "VICTORY_CACHE_DIR" for k in env)
        assert toml_string(r"D:\spiele\titel") == r"'D:\spiele\titel'"
        import i18n

        previous_lang = i18n.LANG
        i18n.LANG = "de"
        assert friendly_cargo_line("   Compiling victory-gpu v0.1.0 (x)") == "Übersetze victory-gpu …"
        i18n.LANG = "en"
        assert tr("Bereit zum Spielen") == "Ready to play"
        assert friendly_cargo_line("   Compiling victory-gpu v0.1.0 (x)") == "Compiling victory-gpu …"
        i18n.LANG = previous_lang
        import backend
        import tempfile

        saved_menu = backend.MENU_FILE
        with tempfile.TemporaryDirectory() as folder:
            backend.MENU_FILE = Path(folder) / "victory-settings.txt"
            backend.MENU_FILE.write_text("VICTORY_MENU_DLSS=off\r\nVICTORY_WATER_LIGHT=0\r\n", encoding="utf-8")
            menu = backend.read_menu()
            assert menu["VICTORY_MENU_FG_TYPE"] == "auto" and menu["VICTORY_WATER_LIGHT"] == "0"
            assert menu["VICTORY_MENU_S_RES"] == "720"
            menu["VICTORY_WATER_LIGHT"] = ""
            menu["VICTORY_MENU_S_RES"] = "540"
            backend.write_menu(menu)
            lines = backend.MENU_FILE.read_text(encoding="utf-8").splitlines()
            assert "VICTORY_WATER_LIGHT=" in lines and not any(l.startswith("VICTORY_MFG_UNLOCKER") for l in lines)
            assert "VICTORY_MENU_S_RES=540" in lines
            assert backend.S_RES_TO_DLSS["540"] == "performance"
            assert backend.DLSS_TO_S_RES["dlaa"] == "1080"
            assert menu["VICTORY_AMBIENT"] == "0.8" and menu["VICTORY_RELAY"] == "2"
            menu["VICTORY_EARLY_DEPTH"] = ""
            menu["VICTORY_BVH_BUILDER"] = "1"
            backend.write_menu(menu)
            lines = backend.MENU_FILE.read_text(encoding="utf-8").splitlines()
            assert "VICTORY_EARLY_DEPTH=" in lines and "VICTORY_BVH_BUILDER=1" in lines
        backend.MENU_FILE = saved_menu

        sample["slot_evict"] = "0"
        sample["allocator_trim"] = ""
        sample["budget_pack"] = "0"
        sample["tearing"] = "0"
        with tempfile.TemporaryDirectory() as folder:
            backend.MENU_FILE = Path(folder) / "victory-settings.txt"
            backend.MENU_FILE.write_text("# test\r\nVICTORY_MENU_DLSS=quality\r\n", encoding="utf-8")
            backend.sync_file_overrides(sample)
            lines = backend.MENU_FILE.read_text(encoding="utf-8").splitlines()
            assert "VICTORY_SLOT_EVICT=0" in lines and "VICTORY_BUDGET_PACK=0" in lines
            assert "VICTORY_TEARING=0" in lines
            assert not any(l.startswith("VICTORY_ALLOCATOR_TRIM") for l in lines)
            sample["slot_evict"] = ""
            sample["tearing"] = ""
            backend.sync_file_overrides(sample)
            lines = backend.MENU_FILE.read_text(encoding="utf-8").splitlines()
            assert not any(l.startswith("VICTORY_SLOT_EVICT") for l in lines)
            assert not any(l.startswith("VICTORY_TEARING") for l in lines)
        backend.MENU_FILE = saved_menu

        sample["runner"] = "release"
        sample["framegen_ready"] = True
        assert play_command(sample) == [r"D:\spiele\titel\victory.exe", "play", "--framegen-ready"]
        sample["framegen_ready"] = False
        assert play_command(sample) == [r"D:\spiele\titel\victory.exe"]
        assert preload_command(sample) == [r"D:\spiele\titel\victory.exe", "play", "--preload"]
        assert "VICTORY_MNK" in backend.MENU_KEYS
        assert backend.BINDINGS_FILE.name == "bindings.ini"
        assert set(backend.PERFORMANCE_PRESETS) == {"schwach", "mittel", "stark"}
        for preset in backend.PERFORMANCE_PRESETS.values():
            assert set(preset["menu"]) == backend.PRESET_MENU_KEYS
            for key, value in preset["menu"].items():
                assert key in backend.MENU_KEYS
                allowed = backend.MENU_KEYS[key][1]
                assert allowed is None or value in allowed, f"{key}={value!r}"
            for flag in ("slot_evict", "allocator_trim", "budget_pack", "tearing", "framegen_ready"):
                assert flag in preset["launcher"]
        weak = backend.PERFORMANCE_PRESETS["schwach"]["menu"]
        mid = backend.PERFORMANCE_PRESETS["mittel"]["menu"]
        strong = backend.PERFORMANCE_PRESETS["stark"]["menu"]
        assert weak["VICTORY_MENU_CONSOLE"] == "series-s" and weak["VICTORY_MENU_S_RES"] == "540"
        assert weak["VICTORY_MENU_FRAMEGEN"] == "2" and weak["VICTORY_ASYNC_SUBMIT"] == "1"
        assert weak["VICTORY_AMBIENT"] == "" and weak["VICTORY_THIN"] == "1"
        assert backend.PERFORMANCE_PRESETS["schwach"]["launcher"]["framegen_ready"] is True
        assert mid["VICTORY_AMBIENT"] == "0.8" and mid["VICTORY_ASYNC_SUBMIT"] == "1"
        assert strong["VICTORY_MENU_CONSOLE"] == "series-x" and strong["VICTORY_MENU_DLSS"] == "dlaa"
        assert strong["VICTORY_AMBIENT"] == "1" and strong["VICTORY_LEAVE_OUT"] == ""
        assert strong["VICTORY_WC_NO_BACK"] == "" and strong["VICTORY_THIN"] == ""
        assert backend.PERFORMANCE_PRESETS["stark"]["launcher"]["tearing"] == "0"
        p = PreloadProgress(shader_total=20000)
        assert p.fraction() == 0.0
        p.feed("Preloading shaders: every shader of the title is translated, then ...")
        p.feed("10000 shaders in the cache, 12 s")
        assert p.child_started and abs(p.fraction() - 0.125) < 1e-9
        p.feed("19876 shaders in the cache, 3 do not translate, 30 s")
        p.feed("84000 pipelines known, 0 made before (abcd), 2 bad; 80000 to make, 10 processes")
        p.feed("40000 of 80000, 300 s")
        i18n.LANG = "de"
        assert abs(p.fraction() - 0.55) < 1e-9 and p.label() == "Pipelines bauen  ·  40.000 / 80.000"
        assert abs(playable_minutes(0.55, 400, "warm", 40000, 80000, 300) - 5) < 1e-6
        assert playable_minutes(0.05, 10, "shaders", 100, 20000, 5) is None
        assert playable_minutes(None, 100, "shaders", 0, 0, 0) is None
        assert save_place("saves/slot/hero") == Path("saves/slot/hero")
        assert save_place("SettingsProfileSettings~0123456789abcdef/secret") is None
        with tempfile.TemporaryDirectory() as save_folder:
            root = Path(save_folder)
            game = root / "game"
            game.mkdir()
            (game / "MicrosoftGame.config").write_text("<Game><TitleId>639AA8DD</TitleId></Game>", encoding="utf-8")
            slot = root / "data" / "639AA8DD" / "saves" / "slot"
            slot.mkdir(parents=True)
            (slot / "hero").write_text("ok", encoding="utf-8")
            settings_dir = root / "data" / "639AA8DD" / "saves" / "SettingsProfileSettings~0123456789abcdef"
            settings_dir.mkdir()
            (settings_dir / "secret").write_text("no", encoding="utf-8")
            (root / "data" / "639AA8DD" / "storage").mkdir()
            (root / "data" / "639AA8DD" / "storage" / "a.bin").write_bytes(b"xyz")
            sample_save = {"game_dir": str(game), "data_dir": str(root / "data")}
            made = export_save(sample_save)
            with zipfile.ZipFile(made) as archive:
                packed = archive.namelist()
            assert any(name.endswith("hero") for name in packed) and not any("SettingsProfile" in name for name in packed)
            assert list_saves(sample_save) == [made.name]
            stage_save({"game_dir": str(game), "data_dir": str(root / "fresh")}, made.name)
            assert (root / "fresh" / "639AA8DD" / "import-pending" / "saves" / "slot" / "hero").is_file()
        with tempfile.TemporaryDirectory() as release_folder:
            root = Path(release_folder)
            game = root / "game"
            game.mkdir()
            staged = root / "victory.exe"
            staged.write_bytes(b"x" * 1_000_001)
            assert place_release(game, staged)
            assert (game / "victory.exe").stat().st_size == 1_000_001
            assert place_release(game, staged) is False
        assert not backend.launcher_file_ok("launcher.py", b"nope")
        assert backend.launcher_file_ok("launcher.py", b"class Launcher:\n" + b"x" * 1000)
        assert backend.launcher_file_ok("backend.py", b"def load_settings():\n pass\ndef save_settings():\n pass\n" + b"y" * 500)
        assert backend.launcher_file_ok("i18n.py", b"def tr(text):\n return text\n" + b"z" * 200)
        with tempfile.TemporaryDirectory() as launcher_folder:
            root = Path(launcher_folder)
            src = root / "src"
            dest = root / "dest"
            src.mkdir()
            dest.mkdir()
            good_launcher = b"class Launcher:\n" + b"x" * 1200
            good_backend = b"def load_settings():\n pass\ndef save_settings():\n pass\n" + b"y" * 500
            good_i18n = b"def tr(text):\n return text\n" + b"z" * 200
            (src / "launcher.py").write_bytes(good_launcher)
            (src / "backend.py").write_bytes(good_backend)
            (src / "i18n.py").write_bytes(good_i18n)
            (src / "GUIDE.txt").write_text("guide", encoding="utf-8")
            backend.apply_launcher_update(src, dest)
            assert (dest / "launcher.py").read_bytes() == good_launcher
            assert (dest / "GUIDE.txt").read_text(encoding="utf-8") == "guide"
            (src / "launcher.py").write_bytes(b"tiny")
            try:
                backend.apply_launcher_update(src, dest)
            except RuntimeError:
                pass
            else:
                raise SystemExit("bad launcher file was applied")
            assert (dest / "launcher.py").read_bytes() == good_launcher
        p.feed("80000 made in 600 s (0 have no host pipeline, 0 ended their process); ms each: median 1.0")
        p.feed("into the pipeline library: 2500 pipelines (loading and slow ones), 10 threads")
        p.feed("500 of 2500 in the library, 5 s")
        assert abs(p.fraction() - 0.88) < 1e-9
        p.feed("2490 of 2500 in the pipeline library in 25 s")
        assert p.result == "ok" and p.fraction() == 1.0 and p.shaders_found == 19876

        p = PreloadProgress()
        p.observe(500, 0)
        p.feed("Preloading shaders: ...")
        p.observe(537, 0)
        assert p.done == 37
        p.observe(9000, 0)
        assert p.done == 999
        p.feed("1000 shaders in the cache, 4 s")
        p.observe(9003, 0)
        assert p.done == 1003
        p.feed("1003 shaders in the cache, 2 do not translate, 5 s")
        p.observe(None, 10)
        p.feed("9 pipelines known, 0 made before (x), 0 bad; 100 to make, 2 processes")
        p.observe(None, 52)
        assert p.phase == "warm" and p.done == 42
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "shaders" / "ab").mkdir(parents=True)
            (Path(folder) / "pipelines").mkdir()
            done = Path(folder) / "pipelines" / "warm-done.txt"
            done.write_text("old 1\nold 2\n", encoding="utf-8")
            w = PreloadWatcher(folder)
            (Path(folder) / "shaders" / "ab" / "cdef").write_bytes(b"x")
            (Path(folder) / "shaders" / "ab" / ".tmp-1-2").write_bytes(b"x")
            with done.open("a", encoding="utf-8") as f:
                f.write("fp k1\nfp k2\nfp k3")
            assert w.shader_files() == 1 and w.warm_lines() == 2
            with done.open("a", encoding="utf-8") as f:
                f.write("\n")
            assert w.warm_lines() == 3
        print("self-test ok")
        return
    Launcher().run()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        log_line(traceback.format_exc())
        raise
