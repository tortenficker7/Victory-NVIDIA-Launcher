"""Settings, GitHub updates, cargo builds and launch environment for the Victory launcher.

The game itself is never downloaded. Paths point at a copy the user already has.
"""

from __future__ import annotations

import ctypes
import json
import os
import re
import shutil
import subprocess
import urllib.error
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path

from i18n import tr

HOME = Path(__file__).resolve().parent
REPO = HOME / "repo"
SETTINGS_PATH = HOME / "settings.json"
LOG_PATH = HOME / "launcher.log"
LOCAL_ZIP = Path(r"C:\Users\Stevus\Downloads\VIctory-NVIDIA-main.zip")

REPO_PAGE = "https://github.com/trustno1-coder/VIctory-NVIDIA"
LAUNCHER_PAGE = "https://github.com/tortenficker7/Victory-NVIDIA-Launcher"
# Launcher package version (GitHub release / ZIP). Bump when shipping an update.
LAUNCHER_VERSION = "1.6.0"
LAUNCHER_COMMIT = "https://api.github.com/repos/tortenficker7/Victory-NVIDIA-Launcher/commits/main"
LAUNCHER_RAW = "https://raw.githubusercontent.com/tortenficker7/Victory-NVIDIA-Launcher/main/"
LAUNCHER_FILES = ("launcher.py", "backend.py", "i18n.py")
LAUNCHER_EXTRA = ("Start.bat", "GUIDE.txt", "README.md")
API_COMMIT = "https://api.github.com/repos/trustno1-coder/VIctory-NVIDIA/commits/main"
API_RELEASE = "https://api.github.com/repos/trustno1-coder/VIctory-NVIDIA/releases/latest"
ZIP_URL = "https://codeload.github.com/trustno1-coder/VIctory-NVIDIA/zip/refs/heads/main"
API_COMMITS = "https://api.github.com/repos/trustno1-coder/VIctory-NVIDIA/commits?per_page=15"
CHECK_MS = 10 * 60 * 1000
CARGO = Path.home() / ".cargo" / "bin" / "cargo.exe"

# Where `victory play` keeps everything (settings of the F1 menu, logs, NVIDIA's files).
VICTORY_HOME = Path(os.environ.get("LOCALAPPDATA", "")) / "victory"
MENU_FILE = VICTORY_HOME / "victory-settings.txt"
BINDINGS_FILE = VICTORY_HOME / "bindings.ini"
PLAY_LOGS = VICTORY_HOME / "logs"
NVIDIA_DIR = VICTORY_HOME / "nvidia-sdk" / "Streamline" / "bin" / "x64"
AMD_DIR = VICTORY_HOME / "amd-fidelityfx"
AMD_FILES = ("amd_fidelityfx_loader_dx12.dll", "amd_fidelityfx_framegeneration_dx12.dll")

# The F1 menu's choices: key, default, allowed values. An empty value is "unset" for the game.
MENU_KEYS = {
    "VICTORY_MENU_CONSOLE": ("series-x", ("series-x", "series-s")),
    "VICTORY_MENU_RES": ("1440", ("1440", "1080to1440", "4k")),
    # Series S picture size (v2026.11.28.01): maps to DLSS mode. Output stays 1920x1080.
    "VICTORY_MENU_S_RES": ("720", ("1080", "720", "626", "540")),
    "VICTORY_MENU_DLSS": ("quality", ("off", "dlaa", "quality", "balanced", "performance")),
    "VICTORY_MENU_FRAMEGEN": ("0", ("0", "2", "3", "4", "5", "6")),
    "VICTORY_MENU_FG_TYPE": ("auto", ("auto", "dlss", "fsr")),
    "VICTORY_MENU_FPS": ("1000", None),
    "VICTORY_DLSS_PRESET": ("", ("", "k", "j", "m", "l")),
    "VICTORY_MFG_UNLOCKER": ("", ("", "1")),
    "VICTORY_WATER_LIGHT": ("", ("", "0")),
    "VICTORY_FULLSCREEN": ("", ("", "1")),
    # v2026.11.28.02 / .03 — mouse and keyboard (ItsMK1), capture, layout, HUD.
    "VICTORY_MNK": ("", ("", "1")),
    "VICTORY_MOUSE_CAPTURE": ("", ("", "1")),
    "VICTORY_IME_ENGLISH": ("", ("", "1")),
    "VICTORY_FPS_LINE": ("1", ("1", "0")),
    "VICTORY_PANEL": ("0", ("0", "1")),
    # Picture / lighting (F1) — defaults match victory.exe SETTINGS.
    "VICTORY_AMBIENT": ("0.8", ("0.8", "1", "0.5", "")),
    "VICTORY_AMBIENT_SPECULAR": ("1", ("1", "")),
    "VICTORY_AMBIENT_AIR": ("1.5", ("1.5", "1", "2", "")),
    "VICTORY_BVH_BUILDER": ("", ("", "1")),
    "VICTORY_LEAVE_OUT": (
        "02384a60fda6f2d0,731a39171b568298",
        ("02384a60fda6f2d0,731a39171b568298", ""),
    ),
    "VICTORY_SOFT_VIEWS": ("copies", ("copies", "")),
    # Engine / performance (F1) — set before start; most need a restart.
    "VICTORY_EARLY_DEPTH": ("1", ("1", "")),
    "VICTORY_WC_NO_BACK": ("1", ("1", "")),
    "VICTORY_TEXTURE_NO_WAIT": ("1", ("1", "")),
    "VICTORY_RELAY": ("2", ("2", "1", "0")),
    "VICTORY_CARD_STEPS": ("2", ("2", "1", "0")),
    "VICTORY_INDIRECT_BATCH": ("2", ("2", "1", "0")),
    "VICTORY_CARD_BUFFERS_MIN_KB": ("64", ("64", "1024")),
    "VICTORY_PORT_CONSTANTS": ("", ("", "1")),
    "VICTORY_THIN": ("1", ("1", "")),
    "VICTORY_JOIN_PARTS": ("8", ("8", "")),
    "VICTORY_ASYNC_SUBMIT": ("", ("", "1")),
    # v2026.11.29.03 — wave64 folding for compute shaders (trees / FPS trade-off).
    # "" = selective (engine default), "0" = never fold, "1" = fold all.
    "VICTORY_WAVE_FOLDED": ("", ("", "0", "1")),
}

# Empty value must be written so victory play clears the SETTINGS default (F1 OFF).
CLEARABLE_DEFAULTS = {
    "VICTORY_AMBIENT",
    "VICTORY_AMBIENT_SPECULAR",
    "VICTORY_AMBIENT_AIR",
    "VICTORY_LEAVE_OUT",
    "VICTORY_SOFT_VIEWS",
    "VICTORY_EARLY_DEPTH",
    "VICTORY_WC_NO_BACK",
    "VICTORY_TEXTURE_NO_WAIT",
    "VICTORY_THIN",
    "VICTORY_JOIN_PARTS",
}

# Defaults written the first time bindings.ini is opened (same as victory.exe).
DEFAULT_BINDINGS = """# Edit while the game is closed, or save for your next launch.
# Multiple keys for one button are separated by commas. Mouse1 = left, Mouse2 = right.
# A-Z, 0-9, named keys below, or Windows virtual key codes such as 0xA2.
# Sensitivity is stick deflection per cursor pixel over an 8 ms polling interval.
Sensitivity = 0.135
MoveUp = W
MoveDown = S
MoveLeft = A
MoveRight = D
RT = Mouse1
LT = Mouse2
A = Shift, Enter
B = R, Backspace
X = Space
Y = F
LB = Tab
RB = Q
LS = Ctrl
RS = Mouse3
Menu = Esc
View = V
DpadUp = Up
DpadDown = Down
DpadLeft = Left
DpadRight = Right
"""

# Launcher toggles that victory.exe reads from victory-settings.txt (not VICTORY_MENU_*).
# UI "" = engine default (line removed); "0" turns the feature off.
FILE_OVERRIDES = {
    "slot_evict": "VICTORY_SLOT_EVICT",
    "allocator_trim": "VICTORY_ALLOCATOR_TRIM",
    "budget_pack": "VICTORY_BUDGET_PACK",
    "tearing": "VICTORY_TEARING",
}

# F1 Series S picture ↔ DLSS (same pairing as victory.exe v2026.11.28.01).
S_RES_TO_DLSS = {"1080": "dlaa", "720": "quality", "626": "balanced", "540": "performance"}
DLSS_TO_S_RES = {value: key for key, value in S_RES_TO_DLSS.items()}

LEAVE_OUT_SKIP = "02384a60fda6f2d0,731a39171b568298"

# MnK / layout stay user-owned; every performance preset must set the rest.
PRESET_SKIP_KEYS = frozenset(
    {
        "VICTORY_MNK",
        "VICTORY_MOUSE_CAPTURE",
        "VICTORY_IME_ENGLISH",
        "VICTORY_MFG_UNLOCKER",
    }
)
PRESET_MENU_KEYS = frozenset(MENU_KEYS) - PRESET_SKIP_KEYS

# Built-in performance presets applied before start (menu + launcher overrides).
# Each preset sets Graphics + Bildqualität + Engine & Tempo + memory/present flags.
PERFORMANCE_PRESETS = {
    "schwach": {
        "label": "Schwach",
        "blurb": "Kartoffel-PCs: Series S 540p, Effekte aus, Engine auf Tempo, Frame-Gen 2× auf ~30 Basis-FPS.",
        "menu": {
            "VICTORY_MENU_CONSOLE": "series-s",
            "VICTORY_MENU_S_RES": "540",
            "VICTORY_MENU_RES": "1080to1440",
            "VICTORY_MENU_DLSS": "performance",
            "VICTORY_MENU_FRAMEGEN": "2",
            "VICTORY_MENU_FG_TYPE": "auto",
            "VICTORY_MENU_FPS": "30",
            "VICTORY_DLSS_PRESET": "",
            "VICTORY_WATER_LIGHT": "0",
            "VICTORY_FULLSCREEN": "1",
            "VICTORY_FPS_LINE": "1",
            "VICTORY_PANEL": "0",
            # Bildqualität — strip lighting / haze for FPS
            "VICTORY_AMBIENT": "",
            "VICTORY_AMBIENT_SPECULAR": "",
            "VICTORY_AMBIENT_AIR": "",
            "VICTORY_BVH_BUILDER": "",
            "VICTORY_LEAVE_OUT": LEAVE_OUT_SKIP,
            "VICTORY_SOFT_VIEWS": "copies",
            # Engine & Tempo — max speed knobs; Async helps Frame-Gen
            "VICTORY_EARLY_DEPTH": "1",
            "VICTORY_WC_NO_BACK": "1",
            "VICTORY_TEXTURE_NO_WAIT": "1",
            "VICTORY_RELAY": "2",
            "VICTORY_CARD_STEPS": "2",
            "VICTORY_INDIRECT_BATCH": "2",
            "VICTORY_CARD_BUFFERS_MIN_KB": "1024",
            "VICTORY_PORT_CONSTANTS": "",
            "VICTORY_THIN": "1",
            "VICTORY_JOIN_PARTS": "8",
            "VICTORY_ASYNC_SUBMIT": "1",
            "VICTORY_WAVE_FOLDED": "0",
        },
        "launcher": {
            "slot_evict": "",
            "allocator_trim": "",
            "budget_pack": "",
            "tearing": "",
            "framegen_ready": True,
        },
    },
    "mittel": {
        "label": "Mittel",
        "blurb": "Ausgewogen: Series S 720p, Standard-Licht, Tempo + Async, Frame-Gen 2×, 60 FPS.",
        "menu": {
            "VICTORY_MENU_CONSOLE": "series-s",
            "VICTORY_MENU_S_RES": "720",
            "VICTORY_MENU_RES": "1440",
            "VICTORY_MENU_DLSS": "quality",
            "VICTORY_MENU_FRAMEGEN": "2",
            "VICTORY_MENU_FG_TYPE": "auto",
            "VICTORY_MENU_FPS": "60",
            "VICTORY_DLSS_PRESET": "",
            "VICTORY_WATER_LIGHT": "",
            "VICTORY_FULLSCREEN": "1",
            "VICTORY_FPS_LINE": "1",
            "VICTORY_PANEL": "0",
            # Bildqualität — engine defaults
            "VICTORY_AMBIENT": "0.8",
            "VICTORY_AMBIENT_SPECULAR": "1",
            "VICTORY_AMBIENT_AIR": "1.5",
            "VICTORY_BVH_BUILDER": "",
            "VICTORY_LEAVE_OUT": LEAVE_OUT_SKIP,
            "VICTORY_SOFT_VIEWS": "copies",
            # Engine & Tempo — balanced
            "VICTORY_EARLY_DEPTH": "1",
            "VICTORY_WC_NO_BACK": "1",
            "VICTORY_TEXTURE_NO_WAIT": "1",
            "VICTORY_RELAY": "2",
            "VICTORY_CARD_STEPS": "2",
            "VICTORY_INDIRECT_BATCH": "2",
            "VICTORY_CARD_BUFFERS_MIN_KB": "64",
            "VICTORY_PORT_CONSTANTS": "",
            "VICTORY_THIN": "1",
            "VICTORY_JOIN_PARTS": "8",
            "VICTORY_ASYNC_SUBMIT": "1",
            "VICTORY_WAVE_FOLDED": "",
        },
        "launcher": {
            "slot_evict": "",
            "allocator_trim": "",
            "budget_pack": "",
            "tearing": "",
            "framegen_ready": True,
        },
    },
    "stark": {
        "label": "Stark",
        "blurb": "Starke PCs: Series X 1440p DLAA, volle Bildqualität, Engine auf Bildtreue, Frame-Gen.",
        "menu": {
            "VICTORY_MENU_CONSOLE": "series-x",
            "VICTORY_MENU_RES": "1440",
            "VICTORY_MENU_S_RES": "1080",
            "VICTORY_MENU_DLSS": "dlaa",
            "VICTORY_MENU_FRAMEGEN": "2",
            "VICTORY_MENU_FG_TYPE": "auto",
            "VICTORY_MENU_FPS": "1000",
            "VICTORY_DLSS_PRESET": "",
            "VICTORY_WATER_LIGHT": "",
            "VICTORY_FULLSCREEN": "1",
            "VICTORY_FPS_LINE": "1",
            "VICTORY_PANEL": "0",
            # Bildqualität — max lighting / haze in
            "VICTORY_AMBIENT": "1",
            "VICTORY_AMBIENT_SPECULAR": "1",
            "VICTORY_AMBIENT_AIR": "2",
            "VICTORY_BVH_BUILDER": "",
            "VICTORY_LEAVE_OUT": "",
            "VICTORY_SOFT_VIEWS": "copies",
            # Engine & Tempo — fidelity over aggressive skips
            "VICTORY_EARLY_DEPTH": "1",
            "VICTORY_WC_NO_BACK": "",
            "VICTORY_TEXTURE_NO_WAIT": "1",
            "VICTORY_RELAY": "2",
            "VICTORY_CARD_STEPS": "2",
            "VICTORY_INDIRECT_BATCH": "2",
            "VICTORY_CARD_BUFFERS_MIN_KB": "64",
            "VICTORY_PORT_CONSTANTS": "1",
            "VICTORY_THIN": "",
            "VICTORY_JOIN_PARTS": "8",
            "VICTORY_ASYNC_SUBMIT": "1",
            "VICTORY_WAVE_FOLDED": "1",
        },
        "launcher": {
            "slot_evict": "",
            "allocator_trim": "",
            "budget_pack": "",
            "tearing": "0",
            "framegen_ready": True,
        },
    },
}

DEFAULTS = {
    "game_dir": "",
    "exe": "",
    "cache_dir": "",
    "data_dir": "",
    "runner": "release",
    "build": "release",
    "auto_update": False,
    "always_on_top": False,
    "overlay": False,
    "local_sha": "",
    "built_sha": "",
    "last_message": "",
    "release_tag": "",
    "preload_then_play": True,
    "preload_shaders": 0,
    "news_seen_at": "",
    "lang": "",
    "launcher_sha": "",
    # Memory packing in victory.exe defaults ON; "0" turns a part off at play.
    "slot_evict": "",
    "allocator_trim": "",
    "budget_pack": "",
    # Immediate present (v2026.11.27.10); "0" waits for the display refresh.
    "tearing": "",
    # --framegen-ready: FG prepared but off, switchable in F1 (costs FPS).
    "framegen_ready": False,
    "performance_preset": "",
}


def log_line(text: str) -> None:
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with LOG_PATH.open("a", encoding="utf-8") as handle:
            handle.write(f"[{stamp}] {text}\n")
    except OSError:
        pass


def load_settings() -> dict:
    data = dict(DEFAULTS)
    if SETTINGS_PATH.is_file():
        try:
            stored = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            log_line(f"settings unreadable: {exc}")
            stored = {}
        if isinstance(stored, dict):
            data.update({k: stored[k] for k in DEFAULTS if k in stored})
    return data


def save_settings(data: dict) -> None:
    payload = {k: data.get(k, DEFAULTS[k]) for k in DEFAULTS}
    temporary = SETTINGS_PATH.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    temporary.replace(SETTINGS_PATH)


def toml_string(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def write_victory_toml(data: dict) -> Path:
    REPO.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Written by the Victory launcher. Paths stay outside the repository.",
        "",
        "[paths]",
    ]
    if data.get("game_dir"):
        lines.append(f"game_dir = {toml_string(data['game_dir'])}")
    if data.get("cache_dir"):
        lines.append(f"cache_dir = {toml_string(data['cache_dir'])}")
    if data.get("data_dir"):
        lines.append(f"data_dir = {toml_string(data['data_dir'])}")
    lines.append("test_titles = []")
    lines.append("")
    path = REPO / "victory.toml"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def inside_repo(path: str) -> bool:
    if not path:
        return False
    try:
        Path(path).resolve().relative_to(REPO.resolve())
        return True
    except ValueError:
        return False


def play_env(data: dict) -> dict:
    """`victory play` clears every other VICTORY_ variable and sets its own.

    Path folders are kept (KEPT list in play.rs). Memory / tearing overrides are
    written into victory-settings.txt via sync_file_overrides — not the env.
    """
    env = {k: v for k, v in os.environ.items() if not k.startswith("VICTORY_")}
    if data.get("cache_dir"):
        env["VICTORY_CACHE_DIR"] = data["cache_dir"]
    if data.get("data_dir"):
        env["VICTORY_DATA_DIR"] = data["data_dir"]
    return env


def sync_file_overrides(data: dict) -> None:
    """Write or remove non-menu play switches in victory-settings.txt."""
    try:
        lines = MENU_FILE.read_text(encoding="utf-8").splitlines()
    except OSError:
        lines = ["# Saved by the Victory launcher and the F1 menu"]
    drop = {env_key for env_key in FILE_OVERRIDES.values()}
    kept = [line for line in lines if line.partition("=")[0].strip() not in drop]
    for setting_key, env_key in FILE_OVERRIDES.items():
        value = data.get(setting_key) or ""
        if value == "0":
            kept.append(f"{env_key}=0")
    MENU_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary = MENU_FILE.with_suffix(".tmp")
    temporary.write_text("\r\n".join(kept) + "\r\n", encoding="utf-8", newline="")
    temporary.replace(MENU_FILE)


def ensure_bindings_file() -> Path:
    """Create bindings.ini with victory.exe defaults if it is missing."""
    BINDINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    if not BINDINGS_FILE.is_file():
        BINDINGS_FILE.write_text(DEFAULT_BINDINGS, encoding="utf-8", newline="\n")
    return BINDINGS_FILE


def read_menu() -> dict:
    values = {key: default for key, (default, _) in MENU_KEYS.items()}
    try:
        lines = MENU_FILE.read_text(encoding="utf-8").splitlines()
    except OSError:
        return values
    for line in lines:
        key, sep, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if key == "VICTORY_MENU_FRAMEGEN" and value == "1":
            value = "2"
        if sep and key in MENU_KEYS:
            allowed = MENU_KEYS[key][1]
            if allowed is None or value in allowed:
                values[key] = value
    return values


# Save sharing, the same rules as the F1 menu: `saves` and `storage` under the
# title's data folder, zipped into `Saves` beside the game. The game's own
# settings container is never part of a shared save.
_SAVE_PARTS = ("saves", "storage")
_SAVE_SETTINGS = "SettingsProfileSettings"
_SAVE_USER = "0009000000000001"
_SAVE_SCID = "00000000-0000-0000-0000-00007952987a"
_SAVE_PENDING = "import-pending"


def data_root(data: dict) -> Path:
    custom = (data.get("data_dir") or "").strip()
    if custom:
        return Path(custom)
    return Path(os.environ.get("LOCALAPPDATA", "")) / "victory" / "data"


def title_id(game_dir: Path) -> str | None:
    """The title id from MicrosoftGame.config, as victory prints it (`639AA8DD`)."""
    try:
        text = (game_dir / "MicrosoftGame.config").read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)
    found = re.search(r"<TitleId>\s*([0-9A-Fa-f]+)\s*</TitleId>", text)
    if not found:
        return None
    return f"{int(found.group(1), 16):08X}"


def save_data_dir(data: dict) -> Path | None:
    root = data_root(data)
    game = Path((data.get("game_dir") or "").strip())
    titled = title_id(game) if game else None
    if titled:
        return root / titled
    if not root.is_dir():
        return None
    found = [path for path in root.iterdir() if path.is_dir() and (path / "saves").is_dir()]
    return found[0] if len(found) == 1 else None


def save_share_dir(data: dict) -> Path | None:
    game = Path((data.get("game_dir") or "").strip())
    return game / "Saves" if game else None


def _is_settings(name: str) -> bool:
    return name.startswith(_SAVE_SETTINGS)


def _is_container(name: str) -> bool:
    kind, _, ident = name.partition("~")
    return bool(kind) and len(ident) == 16 and all(c in "0123456789abcdefABCDEF" for c in ident)


def save_place(name: str) -> Path | None:
    """Where one zip entry goes under the title's data folder. None: not part of the save."""
    parts = [part for part in name.replace("\\", "/").split("/") if part and part != "."]
    for part in parts:
        if part == ".." or any(c in part for c in '<>:"|?*') or part.endswith((" ", ".")) or any(ord(c) < 32 for c in part):
            raise ValueError(name)
    if any(_is_settings(part) for part in parts):
        return None

    def found(test) -> int | None:
        return next((i for i, part in enumerate(parts[:3]) if test(part)), None)

    for index, part in enumerate(parts[:2]):
        if part.lower() in _SAVE_PARTS:
            return Path(*parts[index:])
    at = found(lambda part: part.lower() == _SAVE_USER.lower())
    leading = ["saves"]
    if at is None:
        at = found(lambda part: part.lower() == _SAVE_SCID.lower())
        if at is not None:
            leading.append(_SAVE_USER)
        else:
            at = found(_is_container)
            if at is None:
                return None
            leading.extend([_SAVE_USER, _SAVE_SCID])
    return Path(*leading, *parts[at:])


def _save_files(folder: Path, prefix: str, out: list[tuple[str, Path]]) -> None:
    for entry in folder.iterdir():
        if _is_settings(entry.name):
            continue
        rel = f"{prefix}/{entry.name}" if prefix else entry.name
        if entry.is_dir():
            _save_files(entry, rel, out)
        elif entry.is_file():
            out.append((rel.replace("\\", "/"), entry))


def export_save(data: dict) -> Path:
    folder = save_data_dir(data)
    share = save_share_dir(data)
    if folder is None or not (folder / "saves").is_dir():
        raise FileNotFoundError("no save yet")
    if share is None:
        raise FileNotFoundError("no game folder")
    files: list[tuple[str, Path]] = []
    for part in _SAVE_PARTS:
        source = folder / part
        if source.is_dir():
            _save_files(source, part, files)
    if not files:
        raise FileNotFoundError("no save yet")
    share.mkdir(parents=True, exist_ok=True)
    name = datetime.now().strftime("%Y-%m-%d %H-%M-%S")
    target = share / f"{name}.zip"
    partial = share / f"{name}.zip.part"
    with zipfile.ZipFile(partial, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for arc, path in files:
            archive.write(path, arc)
    partial.replace(target)
    return target


def list_saves(data: dict) -> list[str]:
    share = save_share_dir(data)
    if share is None or not share.is_dir():
        return []
    found = []
    for entry in share.iterdir():
        if entry.is_file() and entry.suffix.lower() == ".zip":
            found.append(entry)
        elif entry.is_dir() and (entry / "saves").is_dir():
            found.append(entry)
    found.sort(key=lambda path: path.stat().st_mtime, reverse=True)
    return [path.name for path in found]


def stage_save(data: dict, name: str) -> Path:
    """Puts `name` from `Saves` into `import-pending`. The game applies it at the next start."""
    folder = save_data_dir(data)
    share = save_share_dir(data)
    if folder is None or share is None:
        raise FileNotFoundError("no game folder")
    source = share / name
    pending = folder / _SAVE_PENDING
    if pending.exists():
        shutil.rmtree(pending)
    try:
        if source.is_file():
            _unzip_save(source, pending)
        elif (source / "saves").is_dir():
            for part in _SAVE_PARTS:
                if (source / part).is_dir():
                    _copy_save(source / part, pending / part)
        else:
            raise FileNotFoundError(name)
        if not (pending / "saves").is_dir():
            raise FileNotFoundError("no saves folder")
    except Exception:
        if pending.exists():
            shutil.rmtree(pending, ignore_errors=True)
        raise
    return pending


def _copy_save(source: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for entry in source.iterdir():
        if _is_settings(entry.name):
            continue
        dest = target / entry.name
        if entry.is_dir():
            _copy_save(entry, dest)
        elif entry.is_file():
            shutil.copy2(entry, dest)


def _unzip_save(source: Path, pending: Path) -> None:
    with zipfile.ZipFile(source) as archive:
        infos = archive.infolist()
        total = sum(info.file_size for info in infos)
        if total > 1 << 30:
            raise ValueError("save zip is too large")
        placed = []
        for info in infos:
            at = save_place(info.filename)
            if at is not None:
                placed.append((info, at))
        if not any(str(at).replace("\\", "/").startswith("saves") for _, at in placed):
            raise FileNotFoundError("no saves folder")
        for info, at in placed:
            path = pending / at
            if info.is_dir() or info.filename.endswith("/"):
                path.mkdir(parents=True, exist_ok=True)
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as incoming, path.open("wb") as out:
                shutil.copyfileobj(incoming, out)


def write_menu(values: dict) -> None:
    """Sets the F1 menu's choices, keeping every other line of its file."""
    try:
        lines = MENU_FILE.read_text(encoding="utf-8").splitlines()
    except OSError:
        lines = ["# Saved by the Victory launcher and the F1 menu"]
    present = {line.partition("=")[0].strip() for line in lines if "=" in line}
    # A key that was never in the file stays out while unset: `victory play` asks some
    # questions (MFG Unlocker) only while no choice is saved. Keys in CLEARABLE_DEFAULTS
    # must write an empty value so the engine drops its built-in ON/default.
    filtered = {}
    for key, value in values.items():
        if key not in MENU_KEYS:
            continue
        if value or key in present or key in CLEARABLE_DEFAULTS:
            filtered[key] = value
    kept = [line for line in lines if line.strip() and line.partition("=")[0].strip() not in filtered]
    kept += [f"{key}={value}" for key, value in filtered.items()]
    MENU_FILE.parent.mkdir(parents=True, exist_ok=True)
    temporary = MENU_FILE.with_suffix(".tmp")
    temporary.write_text("\r\n".join(kept) + "\r\n", encoding="utf-8", newline="")
    temporary.replace(MENU_FILE)


def victory_exe(build: str) -> Path:
    folder = "diag" if build == "diag" else "release"
    return REPO / "target" / folder / "victory.exe"


def release_exe(data: dict) -> Path | None:
    game = data.get("game_dir") or ""
    return Path(game) / "victory.exe" if game else None


def runner_exe(data: dict) -> Path | None:
    if data.get("runner") == "built":
        return victory_exe(data.get("build") or "release")
    return release_exe(data)


def play_command(data: dict) -> list[str]:
    exe = runner_exe(data)
    ready = bool(data.get("framegen_ready"))
    if data.get("runner") == "built":
        command = [str(exe), "play", data["exe"]]
        if ready:
            command.append("--framegen-ready")
        return command
    # A start without arguments is a double click: the title beside the program.
    if ready:
        return [str(exe), "play", "--framegen-ready"]
    return [str(exe)]


def has_nvidia_files(data: dict) -> bool:
    if (NVIDIA_DIR / "sl.interposer.dll").is_file():
        return True
    exe = runner_exe(data)
    if not exe:
        return False
    beside = exe.parent
    return (beside / "sl.interposer.dll").is_file() or (
        beside / "nvidia-sdk" / "Streamline" / "bin" / "x64" / "sl.interposer.dll"
    ).is_file()


def preload_command(data: dict) -> list[str]:
    """`victory play --preload`: the preload gets the very settings the game starts with
    (translations depend on them) and is run by the program that plays (the driver keeps
    its pipelines by program path)."""
    exe = runner_exe(data)
    if data.get("runner") == "built":
        return [str(exe), "play", data["exe"], "--preload"]
    return [str(exe), "play", "--preload"]


def child_pids(pid: int) -> list[int]:
    try:
        output = subprocess.check_output(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                f"Get-CimInstance Win32_Process -Filter \"ParentProcessId = {int(pid)}\" | "
                "Select-Object -ExpandProperty ProcessId",
            ],
            text=True,
            timeout=15,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except (subprocess.SubprocessError, OSError):
        return []
    return [int(line) for line in output.split() if line.strip().isdigit()]


# Windows shows "could not be started (0xc0000142)" when a process is killed while it is
# still starting. Children inherit this mode, so cancel stays quiet.
_QUIET_ERRORS = 0x0001 | 0x0002 | 0x8000


def quiet_children() -> tuple:
    """Processes this thread starts now will not pop that box. Returns state for `restore_errors`."""
    kernel = ctypes.windll.kernel32
    old_thread = ctypes.c_uint(0)
    kernel.SetThreadErrorMode.argtypes = [ctypes.c_uint, ctypes.POINTER(ctypes.c_uint)]
    kernel.SetThreadErrorMode.restype = ctypes.c_int
    ok = bool(kernel.SetThreadErrorMode(_QUIET_ERRORS, ctypes.byref(old_thread)))
    old_process = int(kernel.SetErrorMode(_QUIET_ERRORS))
    return ok, int(old_thread.value), old_process


def restore_errors(state: tuple) -> None:
    ok, old_thread, old_process = state
    kernel = ctypes.windll.kernel32
    if ok:
        dummy = ctypes.c_uint(0)
        kernel.SetThreadErrorMode(old_thread, ctypes.byref(dummy))
    kernel.SetErrorMode(old_process)


def silence_process(pid: int) -> None:
    """Same suppression for processes this one starts afterwards."""
    kernel = ctypes.windll.kernel32
    kernel.OpenProcess.restype = ctypes.c_void_p
    kernel.OpenProcess.argtypes = [ctypes.c_uint, ctypes.c_int, ctypes.c_uint]
    kernel.CloseHandle.argtypes = [ctypes.c_void_p]
    handle = kernel.OpenProcess(0x0200, 0, int(pid))  # PROCESS_SET_INFORMATION
    if not handle:
        return
    mode = ctypes.c_uint(_QUIET_ERRORS)
    ctypes.windll.ntdll.NtSetInformationProcess(handle, 12, ctypes.byref(mode), ctypes.sizeof(mode))
    kernel.CloseHandle(handle)


def _direct_children(pid: int) -> list[int]:
    """One snapshot of who was started by `pid`. Faster than asking PowerShell."""
    kernel = ctypes.windll.kernel32
    TH32CS_SNAPPROCESS = 0x00000002

    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [
            ("dwSize", ctypes.c_uint),
            ("cntUsage", ctypes.c_uint),
            ("th32ProcessID", ctypes.c_uint),
            ("th32DefaultHeapID", ctypes.c_size_t),
            ("th32ModuleID", ctypes.c_uint),
            ("cntThreads", ctypes.c_uint),
            ("th32ParentProcessID", ctypes.c_uint),
            ("pcPriClassBase", ctypes.c_long),
            ("dwFlags", ctypes.c_uint),
            ("szExeFile", ctypes.c_wchar * 260),
        ]

    kernel.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    kernel.Process32FirstW.argtypes = [ctypes.c_void_p, ctypes.POINTER(PROCESSENTRY32W)]
    kernel.Process32NextW.argtypes = [ctypes.c_void_p, ctypes.POINTER(PROCESSENTRY32W)]
    snap = kernel.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    if not snap or snap == ctypes.c_void_p(-1).value:
        return child_pids(pid)
    found: list[int] = []
    entry = PROCESSENTRY32W()
    entry.dwSize = ctypes.sizeof(PROCESSENTRY32W)
    ok = kernel.Process32FirstW(snap, ctypes.byref(entry))
    while ok:
        if entry.th32ParentProcessID == pid:
            found.append(int(entry.th32ProcessID))
        ok = kernel.Process32NextW(snap, ctypes.byref(entry))
    kernel.CloseHandle(snap)
    return found


def _end_process(pid: int) -> None:
    subprocess.run(
        ["taskkill", "/F", "/PID", str(int(pid))],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )


def kill_tree(pid: int) -> None:
    """End `pid` first, then what it started.

    `taskkill /T` kills the children first. Victory then starts new ones in their place,
    and each of those dies while starting and pops the 0xc0000142 box.
    """
    pid = int(pid)
    pending = [pid]
    seen = {pid}
    index = 0
    while index < len(pending):
        for child in _direct_children(pending[index]):
            if child not in seen:
                seen.add(child)
                pending.append(child)
        index += 1
    for target in pending:
        _end_process(target)


class PreloadProgress:
    """Reads `victory preload`'s lines: shaders translated, pipelines made, the library."""

    WEIGHTS = {"shaders": (0.0, 0.25), "warm": (0.25, 0.60), "library": (0.85, 0.15)}
    NAMES = {
        "start": "Startet …",
        "shaders": "Shader übersetzen",
        "warm": "Pipelines bauen",
        "library": "Pipeline-Bibliothek",
        "done": "Fertig",
    }

    def __init__(self, shader_total: int = 0) -> None:
        self.phase = "start"
        self.done = 0
        self.total = 0
        self.shader_total = shader_total
        self.shaders_found = 0
        self.result = ""  # "ok", "stopped" or "failed" once victory says so
        self.child_started = False
        # Counted on disk between victory's lines (every 1000): new shader files, new warm lines.
        self.files = 0
        self.files_at_report = -1
        self.warm_lines = 0
        self.warm_base = 0
        self.reported = 0

    def observe(self, files: int | None, warm_lines: int) -> None:
        """What `PreloadWatcher` counted: single steps between victory's own reports."""
        if files is not None:
            self.files = files
            if self.files_at_report < 0:
                self.files_at_report = files
            if self.phase == "shaders":
                # A cached shader leaves no new file: past the last report, at most 999 more.
                live = self.reported + min(999, max(0, files - self.files_at_report))
                self.done = max(self.done, live if not self.total else min(live, self.total))
        self.warm_lines = warm_lines
        if self.phase == "warm" and self.total:
            self.done = max(self.done, min(self.total, warm_lines - self.warm_base))

    def feed(self, line: str) -> None:
        text = line.strip()
        if text.startswith("Preloading shaders"):
            self.child_started = True
            self.phase, self.done, self.total = "shaders", 0, self.shader_total
            self.reported, self.files_at_report = 0, self.files if self.files else -1
            return
        if m := re.match(r"^(\d+) shaders in the cache, (\d+) do not translate", text):
            self.shaders_found = int(m.group(1))
            self.done = self.total = self.shaders_found
            return
        if m := re.match(r"^(\d+) shaders in the cache, \d+ s$", text):
            self.phase, self.reported, self.files_at_report = "shaders", int(m.group(1)), self.files
            self.done = max(self.done, self.reported)
            return
        if m := re.match(r"^\d+ pipelines known, .*; (\d+) to make", text):
            self.phase, self.done, self.total = "warm", 0, int(m.group(1))
            self.warm_base = self.warm_lines
            return
        if m := re.match(r"^(\d+) of (\d+), \d+ s$", text):
            self.phase, self.total = "warm", int(m.group(2))
            self.done = max(self.done, int(m.group(1)))
            return
        if m := re.match(r"^(\d+) made in \d+ s", text):
            self.phase = "warm"
            self.done = self.total = max(self.total, int(m.group(1)))
            return
        if m := re.match(r"^into the pipeline library: (\d+) pipelines", text):
            self.phase, self.done, self.total = "library", 0, int(m.group(1))
            return
        if m := re.match(r"^(\d+) of (\d+) in the (pipeline )?library", text):
            self.phase, self.done, self.total = "library", int(m.group(1)), int(m.group(2))
            if m.group(3):
                self.phase, self.result = "done", "ok"
            return
        if text.startswith("Shaders preloaded in"):
            self.phase, self.result = "done", "ok"
        elif text.startswith("The preload stopped"):
            self.result = "stopped"
        elif text.startswith("The preload did not start"):
            self.result = "failed"

    def fraction(self) -> float | None:
        """0..1 over all phases; None while the current phase has no known end."""
        if self.phase == "done":
            return 1.0
        if self.phase not in self.WEIGHTS:
            return 0.0
        start, span = self.WEIGHTS[self.phase]
        if not self.total:
            return None if self.phase == "shaders" else start + span
        return start + span * min(1.0, self.done / self.total)

    def label(self) -> str:
        name = tr(self.NAMES.get(self.phase, self.phase))
        if self.phase in ("start", "done"):
            return name
        if self.total:
            return f"{name}  ·  {self.done:,} / {self.total:,}".replace(",", ".")
        return f"{name}  ·  {self.done:,}".replace(",", ".")


# Shaders and pipelines are what the game needs before it runs smoothly.
# The library only packs them for faster starts after that.
PLAYABLE_AT = 0.85


def playable_minutes(fraction, elapsed, phase, done, total, phase_time) -> float | None:
    """Rough minutes until the game is playable, or until the library finishes once it is.

    None until a pace can be read. The pace of the current section is used once it
    has been running a moment; before that, the pace of the whole bar.
    """
    if fraction is None or fraction <= 0 or fraction > 1:
        return None
    target = 1.0 if fraction >= PLAYABLE_AT else PLAYABLE_AT
    if fraction >= target:
        return 0.0
    if phase in PreloadProgress.WEIGHTS and done and total and phase_time >= 12:
        _start, span = PreloadProgress.WEIGHTS[phase]
        covered = span * min(1.0, done / total)
        if covered >= 0.02:
            return (target - fraction) * (phase_time / covered) / 60
    if elapsed >= 20 and fraction >= 0.02:
        return (target - fraction) * (elapsed / fraction) / 60
    return None


class PreloadWatcher:
    """Counts on disk what the preload makes one by one: shader files in the cache, and the
    lines `victory warm` appends to `warm-done.txt` / `warm-bad.txt` for every pipeline."""

    def __init__(self, cache_dir: str) -> None:
        root = Path(cache_dir) if cache_dir else VICTORY_HOME / "cache"
        self.shaders = root / "shaders"
        self.warm_files = [root / "pipelines" / "warm-done.txt", root / "pipelines" / "warm-bad.txt"]
        self.offsets = {path: self._size(path) for path in self.warm_files}
        self.lines = 0
        self.shards: dict[str, tuple[int, int]] = {}

    @staticmethod
    def _size(path: Path) -> int:
        try:
            return path.stat().st_size
        except OSError:
            return 0

    def shader_files(self) -> int:
        # 256 shard folders: only those whose time changed are listed again.
        try:
            with os.scandir(self.shaders) as shards:
                for shard in shards:
                    if not shard.is_dir():
                        continue
                    stamp = shard.stat().st_mtime_ns
                    known = self.shards.get(shard.path)
                    if known and known[0] == stamp:
                        continue
                    with os.scandir(shard.path) as entries:
                        count = sum(1 for e in entries if not e.name.startswith(".tmp-"))
                    self.shards[shard.path] = (stamp, count)
        except OSError:
            pass
        return sum(count for _, count in self.shards.values())

    def warm_lines(self) -> int:
        """New lines since this watcher was made."""
        for path in self.warm_files:
            size = self._size(path)
            start = self.offsets[path]
            if size < start:
                start = 0
            if size > start:
                try:
                    with path.open("rb") as handle:
                        handle.seek(start)
                        chunk = handle.read(size - start)
                except OSError:
                    continue
                # Only up to the last whole line; the rest is read next time.
                whole = chunk.rfind(b"\n") + 1
                self.lines += chunk.count(b"\n", 0, whole)
                self.offsets[path] = start + whole
        return self.lines


def has_amd_files() -> bool:
    return all((AMD_DIR / name).is_file() for name in AMD_FILES)


def newest_play_log() -> Path | None:
    logs = sorted(PLAY_LOGS.glob("play-*.log"), key=lambda p: p.stat().st_mtime) if PLAY_LOGS.is_dir() else []
    return logs[-1] if logs else None


def cargo_build_running() -> bool:
    """True when a cargo build of this repo is already holding the target lock."""
    try:
        output = subprocess.check_output(
            [
                "powershell",
                "-NoProfile",
                "-Command",
                "Get-CimInstance Win32_Process -Filter \"Name = 'cargo.exe'\" | "
                "Select-Object -ExpandProperty CommandLine",
            ],
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=8,
        )
    except (subprocess.SubprocessError, OSError):
        return False
    for line in output.splitlines():
        lowered = line.lower()
        if "build" in lowered and "-p victory" in lowered:
            return True
    return False


def cargo_command(build: str) -> list[str]:
    cargo = str(CARGO if CARGO.is_file() else "cargo")
    if build == "diag":
        return [cargo, "build", "--profile", "diag", "-p", "victory", "--features", "diagnostics"]
    return [cargo, "build", "--release", "--locked", "-p", "victory"]


def github_head() -> dict:
    request = urllib.request.Request(
        API_COMMIT,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": "victory-launcher",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    commit = payload.get("commit") or {}
    return {
        "sha": payload.get("sha") or "",
        "message": ((commit.get("message") or "").splitlines() or [""])[0],
        "date": ((commit.get("committer") or {}).get("date") or ""),
    }


def launcher_head() -> dict:
    """Newest commit of the launcher repository (not the Victory engine)."""
    request = urllib.request.Request(
        LAUNCHER_COMMIT,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "victory-launcher"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    commit = payload.get("commit") or {}
    return {
        "sha": payload.get("sha") or "",
        "message": ((commit.get("message") or "").splitlines() or [""])[0],
    }


def launcher_file_ok(name: str, data: bytes) -> bool:
    """Reject a download that is empty, binary, or not this launcher."""
    if not data or b"\x00" in data[:200]:
        return False
    text = data.decode("utf-8", errors="replace")
    if name == "launcher.py":
        return "class Launcher" in text and len(data) > 1000
    if name == "backend.py":
        return "def load_settings" in text and "def save_settings" in text and len(data) > 500
    if name == "i18n.py":
        return "def tr(" in text and len(data) > 200
    return True


def download_launcher(dest: Path) -> None:
    """Save the launcher files from main into `dest`. Required files are checked first."""
    dest.mkdir(parents=True, exist_ok=True)
    for name in LAUNCHER_FILES + LAUNCHER_EXTRA:
        request = urllib.request.Request(LAUNCHER_RAW + name, headers={"User-Agent": "victory-launcher"})
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                data = response.read()
        except urllib.error.HTTPError as exc:
            if name in LAUNCHER_EXTRA and exc.code == 404:
                continue
            raise
        if name in LAUNCHER_FILES and not launcher_file_ok(name, data):
            raise RuntimeError(tr("Die geladene Datei {name} sieht nicht nach dem Launcher aus.").format(name=name))
        (dest / name).write_bytes(data)


def apply_launcher_update(src: Path, home: Path) -> None:
    """Replace the launcher files in `home` with the checked copies in `src`."""
    for name in LAUNCHER_FILES:
        path = src / name
        if not path.is_file() or not launcher_file_ok(name, path.read_bytes()):
            raise RuntimeError(tr("Die geladene Datei {name} sieht nicht nach dem Launcher aus.").format(name=name))
    for name in LAUNCHER_FILES + LAUNCHER_EXTRA:
        source = src / name
        if not source.is_file():
            continue
        temporary = home / (name + ".new")
        temporary.write_bytes(source.read_bytes())
        temporary.replace(home / name)


def github_release() -> dict:
    request = urllib.request.Request(
        API_RELEASE,
        headers={"Accept": "application/vnd.github+json", "User-Agent": "victory-launcher"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = json.loads(response.read().decode("utf-8"))
    asset = next((a for a in payload.get("assets") or [] if a.get("name") == "victory.exe"), None)
    if not asset:
        raise RuntimeError(tr("Die neueste Release enthält keine victory.exe."))
    return {
        "tag": payload.get("tag_name") or "",
        "url": asset["browser_download_url"],
        "size": int(asset.get("size") or 0),
    }


def _github_json(url: str):
    request = urllib.request.Request(
        url, headers={"Accept": "application/vnd.github+json", "User-Agent": "victory-launcher"}
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.loads(response.read().decode("utf-8"))


def news_excerpt(text: str, limit: int = 240) -> str:
    """The first paragraphs of a commit body or release notes (lines wrapped at 72 joined
    again; a list item starts a new one), without trailers."""
    parts: list[str] = []
    open_part = False
    for raw in text.splitlines():
        line = raw.strip().lstrip("#").strip().replace("**", "").replace("`", "")
        if not line or line.lower().startswith(("co-authored-by", "signed-off-by")):
            open_part = False
            continue
        bullet = line[:2] in ("- ", "* ")
        if bullet:
            line = line[2:].strip()
        if open_part and not bullet:
            parts[-1] += " " + line
        else:
            parts.append(line)
        open_part = True
    joined = " · ".join(parts[:3])
    return joined if len(joined) <= limit else joined[: limit - 1].rstrip() + "…"


def github_news() -> dict:
    """The newest commits and the latest release, for the launcher's notifications."""
    commits = []
    for item in _github_json(API_COMMITS):
        commit = item.get("commit") or {}
        message = (commit.get("message") or "").strip()
        title, _, body = message.partition("\n")
        commits.append(
            {
                "id": item.get("sha") or "",
                "kind": "commit",
                "title": title.strip(),
                "excerpt": news_excerpt(body),
                "date": (commit.get("committer") or {}).get("date") or "",
                "url": item.get("html_url") or REPO_PAGE,
            }
        )
    release = None
    try:
        payload = _github_json(API_RELEASE)
    except urllib.error.HTTPError as exc:
        if exc.code != 404:
            raise
        payload = None
    if payload:
        asset = next((a for a in payload.get("assets") or [] if a.get("name") == "victory.exe"), None)
        tag = payload.get("tag_name") or ""
        release = {
            "id": "release:" + tag,
            "kind": "release",
            "tag": tag,
            "title": f"Release {tag}" + (f" · {payload['name']}" if payload.get("name") and payload["name"] != tag else ""),
            "excerpt": news_excerpt(payload.get("body") or ""),
            "date": payload.get("published_at") or "",
            "url": payload.get("html_url") or REPO_PAGE,
            "asset": {"tag": tag, "url": asset["browser_download_url"], "size": int(asset.get("size") or 0)} if asset else None,
        }
    return {"commits": commits, "release": release}


def relative_time(stamp: str, now: datetime | None = None) -> str:
    try:
        when = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError:
        return ""
    now = now or datetime.now(when.tzinfo)
    seconds = (now - when).total_seconds()
    if seconds < 90:
        return tr("gerade eben")
    if seconds < 3600:
        return tr("vor {n} Min.", n=int(seconds // 60))
    if seconds < 86400:
        return tr("vor {n} Std.", n=int(seconds // 3600))
    days = int(seconds // 86400)
    if days == 1:
        return tr("gestern")
    if days < 7:
        return tr("vor {n} Tagen", n=days)
    return when.astimezone().strftime("%d.%m.%Y")


def runtime_present() -> bool:
    root = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
    return (root / "vcruntime140.dll").is_file() and (root / "vcruntime140_1.dll").is_file()


def prepare_machine() -> None:
    """Installs what Play needs, when it is missing: the C++ runtime and victory.exe."""
    if runtime_present():
        print("Visual C++ runtime is already installed.")
    else:
        print("Installing the Visual C++ runtime...")
        subprocess.run(
            [
                "winget",
                "install",
                "-e",
                "--id",
                "Microsoft.VCRedist.2015+.x64",
                "--accept-package-agreements",
                "--accept-source-agreements",
            ],
            check=False,
        )
    data = load_settings()
    current = Path((data.get("game_dir") or "").strip())
    if _release_installed(current):
        print(f"victory.exe is already in {current}")
        return
    folder = ask_game_folder()
    if folder is None:
        print("No game folder chosen. victory.exe was not installed.")
        return
    if _release_installed(folder):
        print(f"victory.exe is already in {folder}")
        remember_game(folder)
        return
    print(f"Downloading victory.exe into {folder}")
    release = github_release()
    shown = -1

    def progress(fraction: float) -> None:
        nonlocal shown
        percent = int(fraction * 100)
        if percent // 10 != shown:
            shown = percent // 10
            print(f"{percent} %")

    install_release(release, folder / "victory.exe", progress)
    (HOME / "release-tag.txt").write_text(release["tag"] + "\n", encoding="utf-8")
    remember_game(folder, release["tag"])
    print(f"Saved {release['tag']} to {folder / 'victory.exe'}")


def _release_installed(folder: Path) -> bool:
    exe = folder / "victory.exe"
    return folder.is_dir() and exe.is_file() and exe.stat().st_size > 1_000_000


def ask_game_folder() -> Path | None:
    """Asks which game folder victory.exe should be installed into."""
    import tkinter as tk
    from tkinter import filedialog, messagebox

    root = tk.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    root.update()
    messagebox.showinfo(
        "Victory",
        tr("Wähle den Ordner, in dem dein Spiel schon liegt. victory.exe wird direkt dort installiert."),
        parent=root,
    )
    chosen = filedialog.askdirectory(title=tr("Spielordner für victory.exe"), parent=root, mustexist=True)
    root.destroy()
    return Path(chosen) if chosen else None


def remember_game(folder: Path, tag: str = "") -> None:
    data = load_settings()
    data["game_dir"] = str(folder)
    found = find_executable(folder)
    if found:
        data["exe"] = found
    if tag:
        data["release_tag"] = tag
    save_settings(data)


def place_release(game_dir: Path, source: Path | None = None) -> bool:
    """Copies the downloaded victory.exe next to the game, unless one is already there."""
    folder = Path(game_dir)
    dest = folder / "victory.exe"
    if not folder.is_dir() or (dest.is_file() and dest.stat().st_size > 1_000_000):
        return False
    staged = source or (HOME / "victory.exe")
    if not staged.is_file() or staged.stat().st_size <= 1_000_000:
        return False
    shutil.copy2(staged, dest)
    return True


def install_release(release: dict, destination: Path, on_progress=None) -> None:
    temporary = destination.with_name("victory.exe.download")
    download_file(release["url"], temporary, on_progress)
    if release["size"] and temporary.stat().st_size != release["size"]:
        temporary.unlink(missing_ok=True)
        raise RuntimeError(tr("Download unvollständig."))
    temporary.replace(destination)


def download_zip(destination: Path, on_progress=None) -> None:
    download_file(ZIP_URL, destination, on_progress)


def download_file(url: str, destination: Path, on_progress=None) -> None:
    request = urllib.request.Request(url, headers={"User-Agent": "victory-launcher"})
    with urllib.request.urlopen(request, timeout=120) as response:
        total = int(response.headers.get("Content-Length") or 0)
        done = 0
        with destination.open("wb") as output:
            while True:
                chunk = response.read(64 * 1024)
                if not chunk:
                    break
                output.write(chunk)
                done += len(chunk)
                if on_progress and total:
                    on_progress(min(1.0, done / total))


def _zip_prefix(archive: zipfile.ZipFile) -> str:
    for info in archive.infolist():
        name = info.filename.replace("\\", "/")
        if name.endswith("/Cargo.toml") and name.count("/") == 1:
            return name.split("/")[0]
        if name == "Cargo.toml":
            return ""
    raise RuntimeError(tr("Das Update-Archiv enthält kein Cargo.toml."))


def extract_source(archive_path: Path, destination: Path) -> None:
    staging = HOME / "_extract"
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    try:
        with zipfile.ZipFile(archive_path) as archive:
            prefix = _zip_prefix(archive)
            for info in archive.infolist():
                name = info.filename.replace("\\", "/")
                if name.endswith("/"):
                    continue
                if prefix:
                    if not (name == prefix or name.startswith(prefix + "/")):
                        continue
                    relative = name[len(prefix) + 1 :]
                else:
                    relative = name
                if not relative or relative.startswith("/") or ".." in Path(relative).parts:
                    raise RuntimeError(tr("Unsicherer Pfad im Archiv: {name}", name=info.filename))
                target = staging / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(info) as source, target.open("wb") as output:
                    shutil.copyfileobj(source, output)
        if not (staging / "Cargo.toml").is_file():
            raise RuntimeError(tr("Entpackt, aber Cargo.toml fehlt."))
        if not (staging / "scripts" / "play.ps1").is_file():
            raise RuntimeError(tr("Entpackt, aber scripts/play.ps1 fehlt."))
        backup = HOME / "repo.prev"
        if backup.exists():
            shutil.rmtree(backup)
        # Renames only: a folder another process holds open (a shell or a running
        # victory.exe) makes the rename fail before anything is changed, where a
        # copy-and-delete would leave both folders half emptied.
        if destination.exists():
            try:
                os.rename(destination, backup)
            except OSError as exc:
                raise RuntimeError(
                    tr(
                        "{path} ist gerade in Benutzung (offenes Fenster oder laufendes Programm). Nichts wurde verändert.",
                        path=destination,
                    )
                ) from exc
        try:
            os.rename(staging, destination)
        except OSError:
            if backup.exists() and not destination.exists():
                os.rename(backup, destination)
            raise
        if backup.exists():
            if (backup / "victory.toml").is_file():
                shutil.copy2(backup / "victory.toml", destination / "victory.toml")
            if (backup / "target").is_dir():
                os.rename(backup / "target", destination / "target")
            shutil.rmtree(backup, ignore_errors=True)
    finally:
        if staging.exists():
            shutil.rmtree(staging, ignore_errors=True)


def short_sha(sha: str) -> str:
    if not sha or sha == "local-zip":
        return "lokale Zip"
    return sha[:7]


def find_executable(folder: Path) -> str:
    if not folder.is_dir():
        return ""
    preferred = folder / "game_scarlett_master.exe"
    if preferred.is_file():
        return str(preferred)
    found = sorted(p for p in folder.glob("*.exe") if p.name.lower() != "victory.exe")
    return str(found[0]) if found else ""
