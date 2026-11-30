# Victory NVIDIA Launcher

**Version 1.6.0**

A Windows launcher for the [Victory NVIDIA fork](https://github.com/trustno1-coder/VIctory-NVIDIA). It sets up what the program needs, then starts the game from a copy you already have.

The launcher does not contain the game, and it never downloads game files.

Made by T3KKR.

## Download

Download **Victory-Launcher.zip** from the [latest release](https://github.com/tortenficker7/Victory-NVIDIA-Launcher/releases/latest). Unzip it and double-click `Start.bat`.

## Changelog

### 1.6.0

- Synced with victory.exe **v2026.11.29.05** (preload fix, monitor start fix, memory-watch speedups; staged `victory.exe` + `release-tag.txt`).
- **Wave64 Folding** under Engine & Tempo (`VICTORY_WAVE_FOLDED`: Auto / Off / All) — matches F1 trade-off for tree flicker vs FPS since .29.03.
- Ray tracing label/help updated (no longer marked broken; .29 improved RT a lot).
- After updating: run **Preload shaders** once if an older cache only warmed a handful of pipelines.

### 1.5.1

- Synced with victory.exe **v2026.11.28.03** (staged `victory.exe` + `release-tag.txt` in the launcher folder).
- MnK help text matches .03: mouse free while F1 is open; key bindings via F1 → KEY BINDINGS or `bindings.ini`.

### 1.5.0

- Performance presets on the Graphics card: **Low / Medium / High** (Schwach / Mittel / Stark) — one click sets console/resolution/DLSS/frame gen, **Bildqualität** (light/fog/haze/soft views) and **Engine & Tempo** (relay, thin, async, …) plus memory/present flags.

### 1.4.0

- Full F1 picture/engine controls before start: light/reflection/fog estimates, heat haze & decals, soft views, ray tracing toggle.
- Engine speed knobs: early depth, skip copy-backs, texture no-wait, thin lists, relay/card/indirect stages, join parts, constants in place, async submit.
- Empty “off” values for on-by-default switches are written correctly into `victory-settings.txt`.

### 1.3.0

- Mouse and keyboard (`VICTORY_MNK`), mouse capture, English keyboard, FPS line, stats panel — matching F1 in victory.exe v2026.11.28.02 / .03.
- Open `bindings.ini` from the Graphics card (same file F1 → KEY BINDINGS edits).
- Immediate present toggle (`VICTORY_TEARING=0` to wait for refresh) and **Prepare frame gen** (`--framegen-ready`).
- Memory packing / tearing are written into `victory-settings.txt` so `victory play` actually applies them.

### 1.2.0

- Series S picture size in the Graphics card (`VICTORY_MENU_S_RES`: 1080 DLAA / 720 / 626 / 540), paired with DLSS like F1 in victory.exe v2026.11.28.01.
- Memory packing toggles (texture slot eviction, allocator trim, small-buffer packing); on by default, can be turned off for play.
- Window title shows the launcher version.

## What Start.bat sets up

If something is missing, `Start.bat` installs it:

- Python 3
- the Visual C++ runtime
- the latest `victory.exe` from the Victory NVIDIA releases

It asks for the folder your game is already in, then installs `victory.exe` directly there, next to the game. If `victory.exe` is already in that folder, it is left alone. The launcher then opens with that folder filled in.

You still need your own game. Rust is only needed if you choose **Built yourself** instead of the release.

## What the window does

- German or English. It follows the Windows language. The flag next to the bell switches it.
- Finds the game exe in the folder you picked.
- Uses the same graphics options as the F1 menu in the game: console, Series X / Series S picture size, DLSS, frame generation, FPS limit, mouse and keyboard, memory packing, tearing, frame-gen ready, and the other player-facing switches.
- Preloads shaders. The bar shows shaders, pipelines, and the pipeline library, and a rough estimate of when the game is playable.
- Asks before Play if shaders have never been preloaded.
- Shares saves. Export writes a zip into `Saves` inside the game folder. Import is applied the next time the game starts, and the current save is zipped first. The game's own settings container stays out of a shared save.
- Can check for a newer Victory release, or build Victory from source.
- **Update**, at the top next to the flag, checks this repository. After you confirm, it replaces the launcher files and restarts the window. It does not replace `victory.exe` or the game.

## Where files go

| What | Where |
| --- | --- |
| Launcher | the folder you unzipped |
| `victory.exe` | inside your game folder, next to the game exe |
| Cache | `%LOCALAPPDATA%\victory\cache` |
| Saves | `%LOCALAPPDATA%\victory\data` |
| F1 settings | `%LOCALAPPDATA%\victory\victory-settings.txt` |
| Shared save zips | `<game folder>\Saves` |

## Source

The program is Python. No extra packages. Tkinter comes with Python.

| File | What it is |
| --- | --- |
| `launcher.py` | the window |
| `backend.py` | settings, GitHub updates, preload, save sharing |
| `i18n.py` | German and English text |
| `Start.bat` | installs what is missing, then opens the window |
| `GUIDE.txt` | short English setup steps |

## Upstream

This repo is only the launcher. The program it starts is [trustno1-coder/VIctory-NVIDIA](https://github.com/trustno1-coder/VIctory-NVIDIA).

Not affiliated with the game's developer or publisher.
