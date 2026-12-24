# DanSparkling MOD Pack (v0.8.0)

> **Download latest**: [Releases](https://github.com/TUdoudoubudou/DanSparkling-Mod/releases/latest) (`DanSparkling_Mod_v0.8.0.zip`)

The official game servers are shut down, and the vanilla game cannot replace the player character. This pack makes the game run fully offline and adds VRM avatar replacement, VR full-body tracking, custom songs, and a browser-based chart editor.

> This pack **does not include the game itself** or any VRM model. You need DanSparkling 0.5.9 and your own VRM model.

## What's Included

| Component | Path | Description |
|---|---|---|
| Offline patch + local server | `_offline_mod\`, `install.bat` | Rewrites the API base URL to `127.0.0.1:8080` and serves account, tracks, levels, currency, etc. locally, with everything unlocked (27 shop backgrounds, 10 currency/buff goods, 13 wardrobe categories with 355 costumes, 4 in-game items — all free to pick and wear). Scores are saved to `_offline_mod\scores.json`. |
| VrmMod | `VrmMod.dll`, `_vrm_mod\` | Replace the player with any `.vrm` / `.glb` / `.gltf` model; SteamVR / OpenVR full-body tracking; no accidental SteamVR launch when no headset is present. |
| SongMod | `SongMod.dll`, `_custom_songs\` | Loads custom songs (audio, preview, cover, chart) at runtime from a dedicated folder with its own log. |
| OfflineFix | `OfflineFix.dll` | Safety net that suppresses residual disconnect popups / auto-quit caused by local-server hiccups and logs diagnostics to `_offline_mod\offline_fix.log`. |
| Chart editor | `启动谱面编辑器.bat`, `song_editor\index.html` | Browser editor for game CSV charts; can read and write the game's song folder directly through the local server. |

Shared libraries: `0Harmony.dll`, `NVorbis.dll`, `NLayer.dll` (copied into `DanSparkling_Data\Managed\` by the installer).

## Requirements

- Windows 10 / 11 with Steam signed in (the game reads the Steam account ID)
- Python 3 with `Add python.exe to PATH` enabled
- DanSparkling 0.5.9
- Optional: VR headset + controllers + SteamVR (OpenVR)

## Install & Launch

1. Extract **all files and folders** into the game root folder (next to `DanSparkling.exe`).
2. Run `install.bat`:
   - Patches `DanSparkling_Data\Managed\Assembly-CSharp.dll` for offline use (backup `.orig` created automatically);
   - Copies the mod DLLs and shared libraries into `Managed\`;
   - Migrates legacy `_vrm_mod\custom_songs\` to `_custom_songs\`;
   - Registers the modules in `ScriptingAssemblies.json` / `RuntimeInitializeOnLoads.json` (originals backed up in `_vrm_mod\backup\`);
   Wait for `Install complete!`.
3. Launch the game with `_offline_mod\start_game.bat` (clears port 8080, starts the local server, then launches `DanSparkling.exe`).
   **Always start via this script** — launching directly from Steam will not reach the local server.

## VrmMod: Adding a Model

- **Recommended**: press `F1` in game → click **Choose model file...** on the left and pick a local `.vrm` / `.glb` / `.gltf` file. It is copied to `_vrm_mod\models\`, replaces the avatar immediately, and is remembered on the next launch (`model` in `_vrm_mod\config.json`).
- **Manual**: drop `.vrm` / `.glb` / `.gltf` files into `_vrm_mod\models\`, then select one in the F1 **Model** list (or press **Reload model**); the folder is also scanned at game start.
- Models use their embedded textures (duplicate outline meshes from MMD conversions are filtered automatically). If loading fails, check `_vrm_mod\mod.log`.
- If the avatar is too big/small, offset, or facing backwards, adjust the left-side controls: **Scale** (click **Auto** to fit height automatically — recommended), **Offset Y**, **Yaw** (around 180° when facing away), **Shader** (`toon` default; try `standard` if dark/grey, `emissive` for unlit models). Settings are saved automatically.

## VrmMod: Using VR

1. You need an OpenVR-compatible headset + controllers (optionally Vive Trackers) and SteamVR installed.
2. Start the game with `_offline_mod\start_game.bat`, then press `F1`.
3. In the right column click **VR Tracking: ON**. If SteamVR is not running it will be launched on demand (never launched without a headset). The status line shows `OpenVR: connected` and the number of tracked joints; after calibration the webcam calibration screen is skipped automatically.
4. Once ready, use the VR controllers / trackers bound to hands and feet to click in-game buttons and notes (`VR hands/legs active (6/6)` means hand/foot input is ready).
5. Fine-tuning:
   - **Recenter**: re-center using the current headset position/facing;
   - **Mirror L/R**: default `ON` = your right hand drives the avatar's hand on the right side of the screen (face-to-face view); `OFF` = same-side anatomical mapping;
   - **Joint bindings**: 13 joints (Head / Chest / Hips / L/R Shoulder / Elbow / Hand / Knee / Foot). Defaults: Head → HMD, L/R Hand → controllers, others unbound. Click a row to choose `None` / `Auto` / a specific device serial. To use feet/knees for input, bind L/R Knee and L/R Foot to trackers (or controllers).
6. Click **VR Tracking: OFF** to release SteamVR and return to the webcam flow. With no VR hardware, just leave it `OFF` (SteamVR is never auto-launched).

## In-Game Menu (F1)

- **Choose model file...**: pick a local `.vrm` / `.glb` / `.gltf` file; it is copied to `_vrm_mod\models\` and applied immediately.
- **Model / Scale / Offset Y / Yaw / Shader**: switch models, adjust scale, vertical offset, yaw, and shader (`toon` default; try `standard` if dark; `emissive` for unlit models). `Auto` restores automatic height fit. Changes are saved to `_vrm_mod\config.json`.
- **VR Tracking**: `ON/OFF` (SteamVR is only initialized when enabled); `Recenter`; `Mirror L/R`; `Joint bindings` to assign head, chest, hips, shoulders, elbows, hands, knees and feet to specific controllers or trackers; `UI / Note input` shows interaction status.

## Adding Custom Songs

Create one subfolder per song under `_custom_songs\`, then restart the game. Songs appear at the end of the song select list (asset IDs 900+):

```
_custom_songs\
  01_my_song\
    song.json    required: {"title": "My Song", "artist": "Artist", "levels": {"ez": 2, "nm": 5, "hd": 8}}
    audio.ogg    required: .ogg / .mp3 / .wav
    chart.csv    chart file (written by the editor)
    cover.jpg    cover art, 2:1 landscape (2048x1024 recommended)
    intro.wav    optional: song-select preview clip (silent if omitted)
```

Only `title` and `artist` are required; other files are found by default names. Delete the whole folder to remove a song.

## Chart Editor

- **Recommended**: double-click `启动谱面编辑器.bat` in the game root. It starts the local server and opens `http://127.0.0.1:8080/editor/`. Once the status bar shows the local server is connected, **＋ New Song**, **💾 Save**, and **Delete Song** read/write the actual `_custom_songs\` folders. Restart the game to play.
- **Standalone**: open `song_editor\index.html` in Chrome / Edge (single offline file). Without the local server you can grant folder access manually or download a finished `.zip`.
- Editor UI language (中文 / English / 日本語) is selectable in **⚙ Settings**. Common shortcuts: `V` select, `1–4` note tools, `Q/W/E` hand/knee/foot, `Z/X` octave row, `Space` play/pause, `G` grid, `Ctrl+Z / Ctrl+Y` undo/redo.
- Full editor documentation is in `使用说明.txt` (Chinese, section 7).

## Uninstall

Close the game and run `uninstall.bat`: removes the copied DLLs and restores `ScriptingAssemblies.json`, `RuntimeInitializeOnLoads.json`, and `Assembly-CSharp.dll.orig`. Personal data folders (`_vrm_mod`, `_custom_songs`, `_offline_mod`, `song_editor`) are kept.

## Troubleshooting

1. **Python not found**: install Python 3 with `Add python.exe to PATH`, reopen the terminal; use `_offline_mod\start_game_console.bat` to see errors.
2. **Stuck at verification / cannot enter**: make sure Steam is signed in and you launched via `start_game.bat`; check `_offline_mod\server.log`.
3. **F1 does nothing**: focus the game window; fully restart the game after installation.
4. **Model not replaced**: press F1 → `Choose model file...`; check `_vrm_mod\mod.log`.
5. **Custom song missing / silent**: ensure the folder is under `_custom_songs\`, `song.json` is UTF-8 with `title`/`artist`, and restart the game after adding/removing songs; check `_custom_songs\mod.log` and `/song/gettracks` in `server.log`.
6. **Port 8080 occupied**: run `_offline_mod\cleanup.bat` to stop leftover server processes.

---

For personal use and study only; not for commercial use. See `使用说明.txt` (full Chinese manual), `README_CN.md`, and `README_JP.md`.
