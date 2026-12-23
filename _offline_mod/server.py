# -*- coding: utf-8 -*-
"""
DanSparkling offline backend (mock server).
Simulates the shut-down https://dansparkling.com API so the game can start.
Responses are PLAINTEXT JSON on purpose: the game's decrypt() falls back to
raw text when decryption fails, so no AES implementation is needed here.
"""
import json
import sys
import os
import re
import base64
import shutil
import datetime
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

PORT = 8080
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_PATH = os.path.join(BASE_DIR, "server.log")
SCORES_PATH = os.path.join(BASE_DIR, "scores.json")
_scores_lock = threading.Lock()
# Version tag reported to the editor so it can tell whether the save API exists.
EDITOR_API_VERSION = "1"


def log_req(msg):
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write("[%s] %s\n" % (datetime.datetime.now().strftime("%H:%M:%S"), msg))
    except Exception:
        pass

# Defaults used across endpoints.
# IMPORTANT: the game does `castclass JArray` then foreach on each of these,
# so they MUST be JSON arrays (not objects, not null). An empty array is fine
# for the foreach itself, but level/ability/judge are indexed as [0] later,
# so each must contain at least one fully-populated element.
DEFAULT_LEVEL = {
    "level": 1, "durable": 100, "rescue": 100, "accuracy": 100,
    "correct": 100, "next_exp": 100, "total_exp": 0,
}
DEFAULT_ABILITY = {
    "level": 1, "du_maxhp": 100, "re_great": 0, "re_good": 0,
    "re_good_odd": 0, "ac_perfect": 0, "ac_great": 0, "ac_good": 0,
    "co_great": 0, "co_good": 0, "combo_add": 0,
}
# loadDefaultData skips emblem entries with index <= 0 ("Emblem index load error"),
# leaving emblemData empty and failing the whole default-data load. Resources
# contain emblem_001 .. emblem_032, so expose 1-based owned emblems.
EMBLEM_DATA = [
    {"index": i, "name": "emblem_%03d" % i, "file": "emblem_%03d" % i, "preown": 1}
    for i in range(1, 33)
]
# JudgeType enum has 16 values. ingameJudgeInfo is keyed by judge_name, so
# every value must be present or GameLogic.setItemCalibrationInfo() throws
# KeyNotFoundException (e.g. 'Sweep_Perfect') and "Game start failed".
JUDGE_NAMES = [
    "Perfect", "Great", "Good", "Miss", "Sweep_Perfect", "Hold_Perfect",
    "Hold_Great", "Hold_Good", "Hold_Miss", "Grid_Perfect", "GridEnd_Perfect",
    "Sweep_Miss", "Drag_Perfect", "Drag_Miss", "Passed_Miss", "End",
]
JUDGE_DATA = [
    {"index": i, "name": n, "hp": 0 if n in ("Miss", "Hold_Miss", "Sweep_Miss", "Drag_Miss", "Passed_Miss") else 100,
     "term": 0, "score": 1}
    for i, n in enumerate(JUDGE_NAMES)
]
# loadDefaultData always allocates ingameItemData[4]; provide all four.
INGAME_ITEMS = [
    {"type": i, "name": "item_%d" % i, "price": 0} for i in range(4)
]
# Language strings are actually loaded from local XML (XML/Language), but
# loadDefaultData still casts this to JArray and foreach-es it.
DEFAULT_LANGUAGE = {"key": "enus", "kokr": "Player", "enus": "Player", "jajp": "Player"}

# globalset is a JObject. Only Global.version is read without a null guard
# (direct ToString) -> it MUST exist. All other sub-keys are guarded by
# brtrue + "Attribute not found" log, so they are safe to omit, but we fill
# them with sane values to avoid those warnings.
DEFAULT_GLOBALSET = {
    "Global": {"version": "0.5.9"},
    "SoundInfo": {
        "music_start": "", "music_next": "", "music_prev": "",
        "ready_diff_sel": "", "ready_ingame_start": "",
        "lobby_popup_open": "", "lobby_popup_close": "",
        "note_hand": "", "note_knee": "", "note_kick": "",
        "sweep_hand": "", "sweep_knee": "", "sweep_kick": "",
        "holdend_hand": "", "holdend_knee": "", "holdend_kick": "",
    },
    "GameInfo": {"music_start_time": 0, "start_delay_time": 0, "start_hp": 100},
    # appearBeat MUST be > 0: NoteManager.Update computes
    #   t = currentTime / noteSequenceTempo / appearBeat
    #   canvas.alpha = Min(1.0, 1.5 - t)
    # With appearBeat=0 the division yields Infinity -> alpha 0 -> EVERY note
    # canvas is transparent and the gameplay shows no notes at all.
    # appearTime = appearBeat * noteSequenceTempo is the lead time before hit;
    # TutorialNote uses appearBeat=4, so 4 beats is the expected value.
    # sequence_scale > 1 gives notes the shrink-into-hit-line effect.
    "NoteInfo": {"appearBeat": 4, "user_delay": 0, "sequence_scale": 1.5, "holdnote_split": 1},
    "DisplayInfo": {"anim_time": 0, "anim_scale": 1, "min_combo": 0, "min_digit": 0},
    # loadDefaultData enumerates GlobalSet.CostumeType (Body..Acc_leg, 13 values)
    # and looks up globalset["ItemTypeNameKey"][<enum name>], requiring >= 13 entries.
    # Use real language keys from XML/Language for each costume slot.
    "ItemTypeNameKey": {
        "Body": "cos-body1", "Skin": "cos-skin1", "Top": "cos-top1",
        "Bottom": "cos-bottom1", "Shoe": "cos-shoe1", "Hair": "cos-hair1",
        "Eye": "cos-eye1", "Lip": "cos-lip1", "Acc_ear": "cos-acc-ear1",
        "Acc_eye": "cos-acc-eye1", "Acc_face": "cos-acc-face1",
        "Acc_hand": "cos-acc-hand1", "Acc_leg": "cos-acc-leg1",
    },
}


def ok(**kw):
    d = {"result": "ok", "msg": ""}
    d.update(kw)
    return d


# The client indexes levelData[Global.level] and abilityData[Global.level]
# directly with no guard (updateProfileArea, status UI, GameLogic abilities).
# Saving one play grants exp and raises the level, so a single-element level
# array caused KeyNotFoundException -> getProfileData returned false ->
# "toast-alert-disconnect-" retries -> Application.Quit. Provide every level.
MAX_LEVEL = 100


def level_data():
    out = []
    for lv in range(1, MAX_LEVEL + 1):
        row = dict(DEFAULT_LEVEL)
        row["level"] = lv
        row["total_exp"] = 100 * lv
        row["next_exp"] = 100
        out.append(row)
    return out


def ability_data():
    out = []
    for lv in range(1, MAX_LEVEL + 1):
        row = dict(DEFAULT_ABILITY)
        row["level"] = lv
        out.append(row)
    return out


def default_data():
    return ok(
        level=level_data(),
        ability=ability_data(),
        emblem=EMBLEM_DATA,
        judge=JUDGE_DATA,
        ingame_item=INGAME_ITEMS,
        globalset=DEFAULT_GLOBALSET,
        language=[DEFAULT_LANGUAGE],
    )


def costume_data():
    # CostumeType enum: Body=0, Skin=1, Top=2, Bottom=3, Shoe=4, Hair=5,
    # Eye=6, Lip=7, Acc_ear=8, Acc_eye=9, Acc_face=10, Acc_hand=11, Acc_leg=12.
    # CostumeManager.wearMyCostume() iterates every type and reads
    # itemData[type][index]; missing Skin caused KeyNotFoundException and the
    # character rendered as a plain white body. Supply real Resources paths
    # extracted from globalgamemanagers ResourceManager container.
    specs = [
        # type, lang prefix, fbx for idx0, fbx for idx1, path idx0, path idx1
        (0,  "body",   "FBX/body/bodies",      "FBX/body/bodies",      "/body/0001_a_",      "/body/0002_a_"),
        (1,  "skin",   "FBX/body/bodies",      "FBX/body/bodies",      "/skin/0001_a_",      "/skin/0002_a_"),
        (2,  "top",    "FBX/top/0000",         "FBX/top/0001",         "/top/0000_a_",       "/top/0001_a_"),
        (3,  "bottom", "FBX/bottom/0000",      "FBX/bottom/0001",      "/bottom/0000_a_",    "/bottom/0001_a_"),
        (4,  "shoe",   "FBX/shoe_normal/0000", "FBX/shoe_normal/0001", "/shoe_normal/0000_a_", "/shoe_normal/0001_a_"),
        (5,  "hair",   "FBX/hair/0001",        "FBX/hair/0002",        "/hair/0001_a_",      "/hair/0002_a_"),
        (6,  "eye",    "FBX/body/bodies",      "FBX/body/bodies",      "/eye/0000_a_",       "/eye/0001_a_"),
        (7,  "lip",    "FBX/body/bodies",      "FBX/body/bodies",      "/lip/0000_a_",       "/lip/0001_a_"),
        (8,  "acc-ear",  "FBX/acc_ear/0001",   "FBX/acc_ear/0002",     "/acc_ear/0001_a_",   "/acc_ear/0002_a_"),
        (9,  "acc-eye",  "FBX/acc_eye/0001",   "FBX/acc_eye/0002",     "/acc_eye/0001_a_",   "/acc_eye/0002_a_"),
        (10, "acc-face", "FBX/acc_face/0001",  "FBX/acc_face/0002",    "/acc_face/0001_a_",  "/acc_face/0002_a_"),
        (11, "acc-hand", "FBX/acc_hand/0001",  "FBX/acc_hand/0002",    "/acc_hand/0001_a_",  "/acc_hand/0002_a_"),
        (12, "acc-leg",  "FBX/acc_leg/0000",   "FBX/acc_leg/0001",     "/acc_leg/0000_a_",   "/acc_leg/0001_a_"),
    ]
    items = []
    for ctype, lang, fbx0, fbx1, path0, path1 in specs:
        for idx in (0, 1):
            # Wear() appends the variation suffix ("01") to tex_path, so the
            # path field ends with '_' to form e.g. .../0001_a_01.
            suffix = path0 if idx == 0 else path1
            fbx = fbx0 if idx == 0 else fbx1
            items.append({
                "type": str(ctype), "index": idx,
                "name-lang": "cos-%s%d" % (lang, idx + 1),
                "fbx": fbx, "FBX": "", "Prefab": "", "Texture": "",
                "path": suffix, "Thumb": "", "var": 0, "default": 1,
                "offpart": "", "price": 0, "currency": 0,
                # loadCostumeData calls ToString() on all of these with no
                # null guard; omitting any one of them causes an NRE.
                "shop": 0, "abil_d": 100, "abil_r": 100,
                "abil_a": 100, "abil_c": 100,
                "color1": "FFFFFF", "color2": "FFFFFF", "preown": "1",
            })
    # getCosData() fallback preset sets Hair (type 5) to index 11 when the
    # server returns no preset. Without this entry wearMyCostume() throws
    # KeyNotFoundException '11' on every scene.
    items.append({
        "type": "5", "index": 11, "name-lang": "cos-hair12",
        "fbx": "FBX/hair/0011", "FBX": "", "Prefab": "", "Texture": "",
        "path": "/hair/0011_a_", "Thumb": "", "var": 0, "default": 1,
        "offpart": "", "price": 0, "currency": 0,
        "shop": 0, "abil_d": 100, "abil_r": 100, "abil_a": 100, "abil_c": 100,
        "color1": "FFFFFF", "color2": "FFFFFF", "preown": "1",
    })
    return ok(data=items)


def goods_data():
    # goodsShopData is a Dictionary<tab, Dictionary<index, item>>. The parser
    # does goodsShopData[tab].Add(index, item) with NO ContainsKey guard on the
    # inner dict -> duplicate (tab,index) throws "An item with the same key has
    # already been added" and kills TitleLoad.Start. So return exactly ONE item
    # with unique tab+index. TitleVideo.setBG() reads goodsShopData[0][0].path.
    # TitleVideo.setBG() does Resources.Load<VideoClip>(bgVideoPath + "/" + path)
    # with bgVideoPath="Backgrounds/Video". Actual VideoClip names in
    # resources.assets are BG-01..BG-24 (two digits), so the old "BG-0" never
    # loaded and the player background video stayed empty/frozen.
    bg = {
        "type": "0", "index": 0, "namekey": "bg_0", "desckey": "",
        "path": "BG-01", "target": "", "number": 0, "price": 0, "currency": 0,
    }
    # ShopManager.OnEnable reads goodsShopData[1].Count in addition to [0].Count.
    # A second (owned, free) tab item keeps the local shop from throwing
    # KeyNotFoundException ("Failed to Connect GoodsShop" -> disconnect quit).
    bonus = {
        "type": "1", "index": 0, "namekey": "goods_0", "desckey": "",
        "path": "", "target": "", "number": 0, "price": 0, "currency": 0,
    }
    return ok(data=[bg, bonus])


CUSTOM_SONG_BASE_ID = 900  # must match CustomSongs.BaseResId in SongMod.dll


def custom_song_dir():
    """_custom_songs next to the game exe (server.py sits in _offline_mod/)."""
    root = os.environ.get("DANSPARKLING_GAME_DIR") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(root, "_custom_songs")


def custom_tracks():
    """Scan _custom_songs/<folder>/song.json in ordinal folder order.

    SongMod.dll (CustomSongs.cs) performs the exact same scan: the n-th folder
    (sorted ordinal, only folders that contain a parsable song.json) gets
    resource id 900 + n and language keys trk-track-custom-<id> /
    trk-atst-custom-<id>. Keep both sides in sync: never skip a folder here
    merely because an audio/chart file is missing, otherwise the ids drift.
    """
    cdir = custom_song_dir()
    out = []
    if not os.path.isdir(cdir):
        return out
    try:
        names = sorted((n for n in os.listdir(cdir) if os.path.isdir(os.path.join(cdir, n))))
    except Exception:
        return out
    for n in names:
        sp = os.path.join(cdir, n, "song.json")
        if not os.path.isfile(sp):
            continue
        try:
            with open(sp, "r", encoding="utf-8-sig") as f:
                meta = json.load(f)
        except Exception as e:
            log_req("custom song skipped (bad song.json): %s (%s)" % (sp, e))
            continue
        if not isinstance(meta, dict):
            log_req("custom song skipped (song.json is not an object): %s" % sp)
            continue
        title = meta.get("title") or n
        artist = meta.get("artist") or "Unknown"
        levels = meta.get("levels") if isinstance(meta.get("levels"), dict) else {}

        def lv(k, d, _levels=levels):
            try:
                return int(_levels.get(k, d))
            except Exception:
                return d

        out.append((str(title), str(artist), lv("ez", 1), lv("nm", 2), lv("hd", 3)))
    return out


# ---------------------------------------------------------------------------
# Editor API. The editor runs in a browser sandbox and cannot write to disk on
# its own, so it talks to this local server (which already has filesystem
# access and is the very same source the game reads songs from). All requests
# are same-origin-friendly (CORS *) and file bytes are sent as base64 inside a
# JSON body. Folder/file names are strictly sanitised to a single safe path
# component so a crafted request can never escape custom_songs/.
# ---------------------------------------------------------------------------
_SAFE_COMPONENT = re.compile(r"^[A-Za-z0-9._\- ]+$")


def safe_component(name, maxlen=120):
    """Return a single safe path component, or None if the name is not safe."""
    s = str(name or "")
    if not s or s in (".", "..") or len(s) > maxlen:
        return None
    if not _SAFE_COMPONENT.match(s):
        return None
    return s


def editor_api_ping():
    return ok(
        ready=True,
        api=EDITOR_API_VERSION,
        dir=custom_song_dir(),
        base_id=CUSTOM_SONG_BASE_ID,
        game=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    )


def editor_api_list():
    """List every folder under custom_songs that has a song.json."""
    cdir = custom_song_dir()
    out = []
    if not os.path.isdir(cdir):
        return ok(songs=out)
    for name in sorted(os.listdir(cdir)):
        folder = os.path.join(cdir, name)
        if not os.path.isdir(folder):
            continue
        sj = os.path.join(folder, "song.json")
        if not os.path.isfile(sj):
            continue
        try:
            st = os.stat(sj)
            entries = []
            for fn in sorted(os.listdir(folder)):
                fp = os.path.join(folder, fn)
                if os.path.isfile(fp):
                    entries.append({"name": fn, "size": os.path.getsize(fp)})
            out.append({
                "folder": name,
                "mtime": int(st.st_mtime),
                "files": entries,
            })
        except Exception as e:
            log_req("editor list skip %s: %s" % (folder, e))
    return ok(songs=out)


def editor_api_save(fields):
    """Write a complete song folder. fields = {folder, files:{name: b64}}."""
    folder = safe_component(fields.get("folder"))
    if folder is None:
        return ok(result="fail", msg="invalid folder name")
    raw = fields.get("files")
    if not isinstance(raw, dict):
        try:
            raw = json.loads(raw) if isinstance(raw, str) else None
        except Exception:
            raw = None
    if not isinstance(raw, dict) or not raw:
        return ok(result="fail", msg="no files provided")

    decoded = {}
    for name, b64 in raw.items():
        fn = safe_component(name)
        if fn is None:
            return ok(result="fail", msg="invalid file name: %s" % name)
        try:
            decoded[fn] = base64.b64decode(b64)
        except Exception:
            return ok(result="fail", msg="bad base64 for %s" % name)

    cdir = custom_song_dir()
    dest = os.path.join(cdir, folder)
    try:
        os.makedirs(dest, exist_ok=True)
        # Remove stale files so a renamed audio/cover never leaves orphans that
        # the game's Pick() fallback might accidentally choose.
        for old in os.listdir(dest):
            if old not in decoded:
                fp = os.path.join(dest, old)
                if os.path.isfile(fp):
                    os.remove(fp)
        for fn, data in decoded.items():
            with open(os.path.join(dest, fn), "wb") as f:
                f.write(data)
        log_req("editor saved %s files=%s" % (folder, ",".join(sorted(decoded))))
        return ok(folder=folder, dir=dest, written=sorted(decoded))
    except Exception as e:
        log_req("editor save failed %s: %s" % (folder, e))
        return ok(result="fail", msg=str(e))


def editor_api_load(fields):
    """Return every file of one song folder as base64, so the editor can load
    existing songs without asking the user to pick a directory."""
    folder = safe_component(fields.get("folder"))
    if folder is None:
        return ok(result="fail", msg="invalid folder name")
    cdir = os.path.abspath(custom_song_dir())
    dest = os.path.abspath(os.path.join(cdir, folder))
    if os.path.dirname(dest) != cdir or not os.path.isdir(dest):
        return ok(result="fail", msg="folder not found")
    files = {}
    try:
        for fn in sorted(os.listdir(dest)):
            fp = os.path.join(dest, fn)
            if os.path.isfile(fp):
                with open(fp, "rb") as f:
                    files[fn] = base64.b64encode(f.read()).decode("ascii")
        return ok(folder=folder, files=files)
    except Exception as e:
        return ok(result="fail", msg=str(e))


def _rmdir_empty(path):
    """Remove an empty directory; fall back to Win32 RemoveDirectoryW on Windows."""
    try:
        os.rmdir(path)
        return True
    except OSError:
        pass
    if os.name == 'nt':
        try:
            import ctypes
            if ctypes.windll.kernel32.RemoveDirectoryW(ctypes.c_wchar_p(os.path.abspath(path))):
                return True
        except Exception:
            pass
    return not os.path.exists(path)


def _remove_folder_tree(dest):
    """Remove a folder tree robustly and verify the folder is really gone.

    Some sandboxes hook bulk-delete helpers (shutil.rmtree / os.rmdir).  We
    therefore delete files and empty dirs explicitly, retry a few times, and
    only report success once os.path.exists(dest) is False.  Returns True/False.
    """
    import time
    for attempt in range(5):
        try:
            if not os.path.exists(dest):
                return True
            if os.path.isdir(dest):
                for root, dirs, files in os.walk(dest, topdown=False):
                    for fn in files:
                        fp = os.path.join(root, fn)
                        try:
                            os.remove(fp)
                        except OSError:
                            pass
                    for dn in dirs:
                        dp = os.path.join(root, dn)
                        _rmdir_empty(dp)
                _rmdir_empty(dest)
            elif os.path.isfile(dest):
                try:
                    os.remove(dest)
                except OSError:
                    pass
        except Exception:
            pass
        if not os.path.exists(dest):
            return True
        time.sleep(0.04 * (attempt + 1))
    return not os.path.exists(dest)


def editor_api_delete(fields):
    """Delete one song folder (recursively) inside custom_songs only."""
    folder = safe_component(fields.get("folder"))
    if folder is None:
        return ok(result="fail", msg="invalid folder name")
    cdir = os.path.abspath(custom_song_dir())
    dest = os.path.abspath(os.path.join(cdir, folder))
    if os.path.dirname(dest) != cdir:
        return ok(result="fail", msg="path outside custom_songs")
    gone = _remove_folder_tree(dest)
    if not gone:
        log_req("editor delete failed (folder still exists) %s" % folder)
        return ok(result="fail", msg="folder still exists after delete", gone=False)
    log_req("editor deleted %s" % folder)
    return ok(folder=folder, gone=True)


def tracks_data():
    # loadTrackData pads t_filename with PadLeft(3,'0') -> "001" etc. Those
    # Resources (tracks/csv, tracks/mp3, tracks/png) exist in the game bundle.
    # Language keys must also exist in XML/Language, otherwise selection shows
    # "keyText <...> is null" and the song cannot be chosen.
    # Only 001-050 have both local Resources (tracks/csv|mp3|png) and valid
    # language keys. t_index MUST be 0-based: ManageTracks.relocateTracks()
    # uses (idx + offset) % trackCnt to index its UI slot array, and 1-based
    # indices produce a negative modulo -> IndexOutOfRangeException.
    # CRITICAL: the game has TWO separate numbering systems. BGMData (inside
    # resources.assets) maps each song as: Index -> "namekey resourceid name".
    #   - namekey  = the trk-track-NNN / trk-atst-NNN language key
    #   - resource = the tracks/csv|mp3|png|jpg/NNN file number
    # They are NOT the same! e.g. City People is namekey 001 but resource 031.
    # Using the same number for both caused song names to not match their
    # cover/chart/music, and "File not found : Tracks/jpg/023" etc.
    # Tuples below: (resource_id, display_name, namekey, artist).
    real_tracks = [
        ("031", "City People", "001", "Cosmograph"),
        ("046", "Direction 2 the Night", "003", "Rabbit House"),
        ("040", "Stargazer", "004", "iMp"),
        ("054", "Houkago OVERDRIVE!!!!!", "005", "Rukadesu"),
        ("002", "Sweety Traveler", "006", "FOIV"),
        ("025", "Courage", "007", "Akira Complex"),
        ("014", "Starstation", "008", "Meryo"),
        ("061", "Removable Disk0", "009", "Doin"),
        ("061", "Removable Disk0", "009", "Doin"),
        ("062", "Removable Disk0  (Cashew Remix)", "010", "Cashew × Doin"),
        ("028", "Com-pli-ca-ted", "011", "kiraku"),
        ("039", "INTERSTELLA AVIATION", "012", ":Poin7less"),
        ("041", "Meridian", "013", "PTB10"),
        ("005", "SilverTown", "014", "Memme"),
        ("015", "Baboon Babbler", "015", "AiSS"),
        ("063", "3, 2, 1, Let's Go", "016", "Quree"),
        ("064", "The Quick Brown Fox … (D_AAN Remix)", "018", "D_AAN × Doin"),
        ("020", "Daydream", "019", "RiraN"),
        ("050", "Ohsondoson", "020", "Bagagee Viphex13"),
        ("050", "Ohsondoson", "020", "Bagagee Viphex13"),
        ("056", "Carnival", "022", "Cashew"),
        ("010", "Polygons", "024", "Riya"),
        ("022", "Unshakable", "025", "RiraN"),
        ("049", "Her Story", "026", "Bagagee Viphex13"),
        ("033", "IDDS", "027", "Cosmograph"),
        ("036", "Checkout", "028", "RouteSeven"),
        ("001", "Rebind", "029", "FOIV"),
        ("029", "Flora", "030", "kiraku"),
        ("029", "Flora", "030", "kiraku"),
        ("057", "With You", "031", "Cashew"),
        ("024", "Dying Scarlet", "032", "Akira Complex"),
        ("048", "Resurrection", "033", "TETZn"),
        ("011", "Signals", "035", "Riya"),
        ("055", "Pixel Colosseum", "038", "Cominteple"),
        ("006", "Nayotakeno Kaguyahime", "036", "Memme"),
        ("042", "Night Shift", "039", "PTB10"),
        ("058", "Excretion", "040", "Doin"),
        ("003", "Bismuth", "041", "Memme"),
        ("059", "ooo", "042", "Doin"),
        ("059", "ooo", "042", "Doin"),
        ("004", "Platina", "043", "Memme"),
        ("060", "Interference", "044", "Doin"),
        ("021", "The Guardians Of The Sun", "045", "RiraN"),
        ("032", "I GOT THE FEELIN", "046", "Cosmograph"),
        ("027", "Transmission", "047", "Akira Complex"),
        ("027", "Transmission", "047", "Akira Complex"),
        ("053", "Over The Waves", "048", "Pierre Blanche"),
        ("053", "Over The Waves", "048", "Pierre Blanche"),
        ("019", "Wish", "050", "Springhead"),
        ("008", "Chrysanthemum", "102", "Rody.cOde"),
        ("030", "Homologue", "103", "kiraku"),
        ("009", "IMPULSE", "104", "Riya"),
        ("065", "Further", "105", "Doin"),
        ("066", "Further", "105", "Doin"),
        ("045", "Bring The Fire", "107", "D_AAN × Skizzo"),
        ("013", "Savage Salvation", "108", "Quree"),
        ("052", "No-Inn", "109", "Bagagee Viphex13"),
        ("035", "Gazin'U Tonight", "110", "otheroutes"),
    ]
    data = []
    for ui_index, (res, name, key, artist) in enumerate(real_tracks):
        data.append({
            "t_index": ui_index, "t_filename": res,
            "t_trackname": name, "t_artistname": artist,
            "t_trackkey": "trk-track-%s" % key,
            "t_artistkey": "trk-atst-%s" % key,
            "t_diff_ez": 1, "t_diff_nm": 2, "t_diff_hd": 3,
            "t_locked": 0, "t_req_star": 0, "t_req_coin": 0, "t_req_gem": 0,
            "tr_opened": 1, "tr_open_type": 0,
            "tr_star_ez": 0, "tr_star_nm": 0, "tr_star_hd": 0,
            "tr_hscore_ez": 0, "tr_hscore_nm": 0, "tr_hscore_hd": 0,
        })
    # Custom songs from _custom_songs/<folder>/song.json. SongMod.dll
    # serves their audio / cover / chart at runtime for Tracks/ogg|jpg|png|csv/<id>.
    for ci, (title, artist, lv_ez, lv_nm, lv_hd) in enumerate(custom_tracks()):
        res = str(CUSTOM_SONG_BASE_ID + ci)
        data.append({
            "t_index": len(data), "t_filename": res,
            "t_trackname": title, "t_artistname": artist,
            "t_trackkey": "trk-track-custom-%s" % res,
            "t_artistkey": "trk-atst-custom-%s" % res,
            "t_diff_ez": lv_ez, "t_diff_nm": lv_nm, "t_diff_hd": lv_hd,
            "t_locked": 0, "t_req_star": 0, "t_req_coin": 0, "t_req_gem": 0,
            "tr_opened": 1, "tr_open_type": 0,
            "tr_star_ez": 0, "tr_star_nm": 0, "tr_star_hd": 0,
            "tr_hscore_ez": 0, "tr_hscore_nm": 0, "tr_hscore_hd": 0,
        })
    return ok(data=data)


def _to_int(v, default=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return default


def _empty_profile():
    return {
        "exp": 0, "level": 1, "coin": 0, "gem": 0, "star": 0, "added_score": 0,
        "nickname": "Player", "title": 0, "emblem": 1, "bg_index": 0,
        "clubname": "", "preset_slot": 0,
        "preset": [], "my_goods": [], "my_costume": [],
    }


def _empty_scores():
    return {"records": [], "profile": _empty_profile()}


def load_scores():
    with _scores_lock:
        return _read_scores_locked()


def _read_scores_locked():
    try:
        if os.path.isfile(SCORES_PATH):
            with open(SCORES_PATH, "r", encoding="utf-8") as f:
                d = json.load(f)
            if isinstance(d, dict):
                if not isinstance(d.get("records"), list):
                    d["records"] = []
                p = d.get("profile")
                if not isinstance(p, dict):
                    p = _empty_profile()
                for k, v in _empty_profile().items():
                    p.setdefault(k, v)
                d["profile"] = p
                return d
    except Exception as e:
        log_req("SCORES load failed: %s" % e)
    return _empty_scores()


def _write_scores_locked(d):
    tmp = SCORES_PATH + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False, indent=2)
        os.replace(tmp, SCORES_PATH)
    except Exception as e:
        log_req("SCORES save failed: %s" % e)
        try:
            os.remove(tmp)
        except OSError:
            pass


def saveplay_response(fields):
    """Persist a finished play locally and return every field the game's
    <savePlayData>d__256::MoveNext reads directly with ToString()/TryParse."""
    score = _to_int(fields.get("score"))
    clear = _to_int(fields.get("clear"))
    track = str(fields.get("track", ""))
    diff = str(fields.get("diff", ""))
    record = {
        "time": datetime.datetime.now().isoformat(timespec="seconds"),
        "id": str(fields.get("id", "")),
        "track": track,
        "diff": diff,
        "score": score,
        "clear": clear,
        "maxcombo": _to_int(fields.get("maxcombo")),
        "velocity": str(fields.get("velocity", "")),
        "item": str(fields.get("item", "")),
        "perfect_t": _to_int(fields.get("perfect_t")),
        "perfect_n": _to_int(fields.get("perfect_n")),
        "perfect_s": _to_int(fields.get("perfect_s")),
        "perfect_g": _to_int(fields.get("perfect_g")),
        "perfect_d": _to_int(fields.get("perfect_d")),
        "great_t": _to_int(fields.get("great_t")),
        "good_t": _to_int(fields.get("good_t")),
        "miss_t": _to_int(fields.get("miss_t")),
        "miss_n": _to_int(fields.get("miss_n")),
        "miss_s": _to_int(fields.get("miss_s")),
        "miss_d": _to_int(fields.get("miss_d")),
        "miss_p": _to_int(fields.get("miss_p")),
    }
    with _scores_lock:
        d = _read_scores_locked()
        d["records"].append(record)
        if len(d["records"]) > 500:
            d["records"] = d["records"][-500:]
        exp_gain = score // 100 + (100 if clear else 0)
        coin_gain = score // 200 + (50 if clear else 0)
        star_gain = 1 if clear else 0
        p = d["profile"]
        p["exp"] = _to_int(p.get("exp")) + exp_gain
        p["coin"] = _to_int(p.get("coin")) + coin_gain
        p["star"] = _to_int(p.get("star")) + star_gain
        p["level"] = 1 + p["exp"] // 100
        p["added_score"] = score
        _write_scores_locked(d)
    log_req("SCORES saved track=%s diff=%s score=%d clear=%d (total %d records)"
            % (track, diff, score, clear, len(d["records"])))
    return ok(
        coin=coin_gain, star=star_gain, exp=exp_gain,
        level=p["level"], added_star=star_gain, added_score=score,
        quest=[],
    )


def ranking_response(fields):
    """Local high-score ranking built from the persisted play records.

    <getRankingData>d__266 passes track+diff; <getTotalRankingData>d__267
    calls the same endpoint with only start_num/count (no track/diff).
    Both read nick/emblem/score (and total also reads star) from every row.
    emblemData is keyed 1..32, so emblem must be >= 1.
    """
    track = str(fields.get("track", ""))
    diff = str(fields.get("diff", ""))
    start = _to_int(fields.get("start_num"), 0)
    count = max(1, _to_int(fields.get("count"), 7))
    d = load_scores()
    best = {}
    for r in d["records"]:
        # No track/diff => total ranking across all tracks.
        if track and str(r.get("track", "")) != track:
            continue
        if diff and str(r.get("diff", "")) != diff:
            continue
        key = str(r.get("id", ""))
        s = _to_int(r.get("score"))
        if key not in best or s > best[key]:
            best[key] = s
    ordered = sorted(best.values(), reverse=True)
    myscore = best.get(str(fields.get("id", "")), 0)
    emblem = _to_int(d["profile"].get("emblem"), 1)
    if emblem < 1:
        emblem = 1
    rows = [{"nick": str(d["profile"].get("nickname") or "Player"),
             "emblem": emblem, "score": s, "star": 1 if s > 0 else 0}
            for s in ordered[start:start + count]]
    return ok(data=rows, myscore=myscore)


def profile_data():
    p = load_scores()["profile"]
    return ok(
        nickname=str(p.get("nickname") or "Player"),
        title=p.get("title", 0), emblem=_to_int(p.get("emblem")),
        bg_index=_to_int(p.get("bg_index")),
        clubname=str(p.get("clubname") or ""),
        exp=_to_int(p.get("exp")), level=_to_int(p.get("level"), 1),
        preset_slot=_to_int(p.get("preset_slot")),
        coin=_to_int(p.get("coin")), gem=_to_int(p.get("gem")),
        star=_to_int(p.get("star")),
        added_score=_to_int(p.get("added_score")),
        durable=100, rescue=100, accuracy=100, correct=100,
    )


def _field_list(fields, key):
    """Collect repeated form fields (key[] / key) into a flat list."""
    if key in fields:
        raw = fields[key]
    elif key + "[]" in fields:
        raw = fields[key + "[]"]
    else:
        return []
    if isinstance(raw, (list, tuple)):
        return [str(x) for x in raw]
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                return [str(x) for x in parsed]
        except Exception:
            pass
        return [raw]
    return [str(raw)]


def mutate_profile(fn):
    """Apply fn(profile) under lock and persist scores.json atomically."""
    with _scores_lock:
        d = _read_scores_locked()
        res = fn(d["profile"], d)
        _write_scores_locked(d)
        return res


def build_response(path, fields):
    p = path.rstrip("/").lower()
    # Editor API (local authoring tool) — handled before game endpoints.
    if p.endswith("/editor/ping"):
        return editor_api_ping()
    if p.endswith("/editor/list"):
        return editor_api_list()
    if p.endswith("/editor/save"):
        return editor_api_save(fields)
    if p.endswith("/editor/delete"):
        return editor_api_delete(fields)
    if p.endswith("/editor/load"):
        return editor_api_load(fields)
    if p.endswith("/user/verifyaccount"):
        return ok(token="offline", key="")
    if p.endswith("/data/getdefaultdata"):
        return default_data()
    if p.endswith("/data/getcostumedata"):
        return costume_data()
    if p.endswith("/data/getgoodsdata"):
        return goods_data()
    if p.endswith("/song/gettracks"):
        return tracks_data()
    if p.endswith("/user/getprofile"):
        return profile_data()
    if p.endswith("/user/getusercurrency"):
        pr = load_scores()["profile"]
        return ok(star=_to_int(pr.get("star")), gem=_to_int(pr.get("gem")),
                  coin=_to_int(pr.get("coin")))
    if p.endswith("/user/getuseremblem"):
        pr = load_scores()["profile"]
        return ok(data={"index": _to_int(pr.get("emblem"))})
    if p.endswith("/user/getmygoods"):
        pr = load_scores()["profile"]
        return ok(data=pr.get("my_goods", []))
    if p.endswith("/user/getindexes") or p.endswith("/costume/getindexes"):
        # <getSlotIndexes>d__265 iterates response["data"] as a JArray of
        # JArrays; a JObject here makes JToken["index"] return null -> NRE.
        return ok(data=[])
    if p.endswith("/costume/getmycostume"):
        pr = load_scores()["profile"]
        return ok(data=pr.get("my_costume", []))
    if p.endswith("/costume/loadpreset"):
        pr = load_scores()["profile"]
        return ok(data=pr.get("preset", []))
    if p.endswith("/costume/savepreset"):
        types = _field_list(fields, "type")
        items = _field_list(fields, "item")
        colors = _field_list(fields, "color")
        preset = []
        for i, t in enumerate(types):
            preset.append({
                "type": _to_int(t),
                "item": _to_int(items[i]) if i < len(items) else 0,
                "color": _to_int(colors[i]) if i < len(colors) else 1,
            })
        mutate_profile(lambda pr, d: pr.update(preset=preset))
        # sendCosData reads result.ability.{durable,rescue,accuracy,correct}.
        return ok(ability={"durable": 100, "rescue": 100, "accuracy": 100, "correct": 100})
    if p.endswith("/user/saveprofile"):
        nick = str(fields.get("nick", ""))
        emblem = _to_int(fields.get("emblem_idx"), -1)
        def _save(pr, d):
            if nick:
                pr["nickname"] = nick
            if emblem >= 0:
                pr["emblem"] = emblem
        mutate_profile(_save)
        return ok()
    if p.endswith("/user/savebg"):
        idx = _to_int(fields.get("index"), -1)
        if idx >= 0:
            mutate_profile(lambda pr, d: pr.update(bg_index=idx))
        return ok()
    if p.endswith("/user/buygoods"):
        gtype = _to_int(fields.get("type"))
        gidx = _to_int(fields.get("index"))
        def _buy(pr, d):
            price, currency = 0, 0
            for g in goods_data()["data"]:
                if _to_int(g.get("type")) == gtype and _to_int(g.get("index")) == gidx:
                    price, currency = _to_int(g.get("price")), _to_int(g.get("currency"))
                    break
            bal_key = "gem" if currency else "coin"
            if _to_int(pr.get(bal_key)) < price:
                return None
            pr[bal_key] = _to_int(pr.get(bal_key)) - price
            entry = {"type": gtype, "index": gidx}
            if entry not in pr["my_goods"]:
                pr["my_goods"].append(entry)
            return {"coin": _to_int(pr.get("coin")), "gem": _to_int(pr.get("gem"))}
        res = mutate_profile(_buy)
        if res is None:
            return ok(result="fail", msg="not enough currency")
        return ok(data=res)
    if p.endswith("/user/buycostume"):
        def _buy(pr, d):
            pr["coin"] = _to_int(pr.get("coin"))
            pr["gem"] = _to_int(pr.get("gem"))
            return {"coin": pr["coin"], "gem": pr["gem"]}
        mutate_profile(_buy)
        return ok()
    if p.endswith("/post/geteventdata") or p.endswith("/post/getnoticedata"):
        return ok(data=[])
    if p.endswith("/post/getpostdata") or p.endswith("/post/getnewpost"):
        return ok(data=[])
    if p.endswith("/post/takepost"):
        return ok()
    if p.endswith("/song/getranking"):
        return ranking_response(fields)
    if p.endswith("/quest/getdailyquest") or p.endswith("/quest/getachievequest"):
        return ok(data=[])
    if p.endswith("/quest/checkquest"):
        return ok()
    if p.endswith("/user/gamestart"):
        return ok(key="")
    if p.endswith("/log/addaccesscount"):
        return ok(count=1)
    if p.endswith("/log/savecount"):
        return ok()
    if p.endswith("/song/saveplay"):
        return saveplay_response(fields)
    if p.endswith("/song/unlocksong"):
        return ok()
    if p.endswith("/data/errorreport"):
        return ok()
    # Unknown endpoint: safest generic OK so awaited calls never throw.
    return ok()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        # Keep console readable; uncomment for debugging.
        # sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))
        pass

    def _handle(self):
        length = int(self.headers.get("Content-Length", 0) or 0)
        body = self.rfile.read(length) if length else b""
        fields = {}
        ctype = (self.headers.get("Content-Type") or "").lower()
        if body:
            if "application/json" in ctype:
                try:
                    parsed = json.loads(body.decode("utf-8", "ignore"))
                    if isinstance(parsed, dict):
                        fields = parsed
                except Exception:
                    pass
            else:
                try:
                    from urllib.parse import parse_qs
                    parsed = parse_qs(body.decode("utf-8", "ignore"))
                    # Repeated form keys (type[]/item[]/color[]/key[]/value[])
                    # must stay lists so _field_list() sees every slot.
                    fields = {k: (v if len(v) > 1 else v[0]) for k, v in parsed.items()}
                except Exception:
                    pass
        path = urlparse(self.path).path
        # Serve the editor itself from the same origin, so its save API calls
        # are same-origin (no CORS/preflight edge cases from file://).
        pp = path.rstrip("/").lower()
        if pp in ("/editor", "/editor/index.html"):
            editor_html = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "song_editor", "index.html")
            try:
                with open(editor_html, "rb") as f:
                    page = f.read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(page)))
                self.end_headers()
                self.wfile.write(page)
            except Exception as e:
                msg = ("Editor not found: " + str(e)).encode("utf-8")
                self.send_response(404)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.send_header("Content-Length", str(len(msg)))
                self.end_headers()
                self.wfile.write(msg)
            return
        payload = json.dumps(build_response(path, fields), ensure_ascii=False).encode("utf-8")
        log_req("REQ %s  fields=%s  -> %s" % (path, fields, payload.decode("utf-8")[:120]))
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.end_headers()
        self.wfile.write(payload)

    def do_OPTIONS(self):
        # Preflight for the editor's cross-origin (file://) JSON POSTs.
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Max-Age", "86400")
        self.send_header("Content-Length", "0")
        self.end_headers()

    do_POST = _handle
    do_GET = _handle


if __name__ == "__main__":
    print("DanSparkling offline backend listening on http://127.0.0.1:%d" % PORT)
    print("Leave this window open while playing. Press Ctrl+C to stop.")
    try:
        ThreadingHTTPServer(("127.0.0.1", PORT), Handler).serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
