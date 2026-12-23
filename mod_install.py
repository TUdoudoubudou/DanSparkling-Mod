# -*- coding: utf-8 -*-
"""
DanSparkling Mod installer (v0.8.0).

Independent mods, each with its own DLL and data folder:
  - VrmMod.dll     : VRM avatar + OpenVR  -> _vrm_mod/
  - SongMod.dll    : custom songs         -> _custom_songs/
  - OfflineFix.dll : offline safety net   -> _offline_mod/

Run install.bat (or: python mod_install.py) from inside the game root folder.
"""
import json
import os
import shutil
import subprocess
import sys

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
except Exception:
    pass

ROOT = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(ROOT, "DanSparkling_Data")
MANAGED = os.path.join(DATA, "Managed")
MOD = os.path.join(ROOT, "_vrm_mod")
SONGS = os.path.join(ROOT, "_custom_songs")
OFF = os.path.join(ROOT, "_offline_mod")
BAK = os.path.join(MOD, "backup")
DLL_SRC = os.path.join(ROOT, "_vrm_mod_payload")

# All DLLs copied into Managed/. VrmMod/SongMod/OfflineFix are separate assemblies.
PAYLOAD_DLLS = [
    "VrmMod.dll", "SongMod.dll", "OfflineFix.dll",
    "0Harmony.dll", "NVorbis.dll", "NLayer.dll",
]
MOD_DLLS = ["VrmMod.dll", "SongMod.dll", "OfflineFix.dll"]

ENTRIES = [
    {"assemblyName": "SongMod", "nameSpace": "DanSparkling.SongMod",
     "className": "Entry", "methodName": "Init", "loadTypes": 0, "isUnityClass": False},
    {"assemblyName": "VrmMod", "nameSpace": "DanSparkling.VrmMod",
     "className": "Entry", "methodName": "Init", "loadTypes": 0, "isUnityClass": False},
    {"assemblyName": "OfflineFix", "nameSpace": "DanSparkling.OfflineFix",
     "className": "Entry", "methodName": "Init", "loadTypes": 0, "isUnityClass": False},
]


def die(msg):
    print("")
    print("[失败] " + msg)
    sys.exit(1)


def migrate_old_songs():
    """Move songs from legacy _vrm_mod/custom_songs/ into standalone _custom_songs/."""
    old = os.path.join(MOD, "custom_songs")
    if not os.path.isdir(old):
        return
    os.makedirs(SONGS, exist_ok=True)
    moved = 0
    for name in sorted(os.listdir(old)):
        src = os.path.join(old, name)
        dst = os.path.join(SONGS, name)
        if not os.path.isdir(src):
            continue
        if os.path.exists(dst):
            print("      [跳过] 目标已存在：" + name)
            continue
        try:
            shutil.move(src, dst)
            moved += 1
            print("      [迁移] " + name + " -> _custom_songs\\" + name)
        except Exception as e:
            print("      [警告] 迁移 %s 失败：%s" % (name, e))
    if moved and not os.listdir(old):
        try:
            os.rmdir(old)
            print("      已移除旧的 _vrm_mod\\custom_songs 空目录")
        except Exception:
            pass


def main():
    print("========================================")
    print(" DanSparkling Mod 安装程序 (v0.8.0)")
    print("========================================")

    if not os.path.isfile(os.path.join(ROOT, "DanSparkling.exe")) or not os.path.isdir(MANAGED):
        die("没有在当前文件夹找到 DanSparkling.exe / DanSparkling_Data。\n"
            "请先把压缩包里的全部文件和文件夹解压到游戏根目录（与 DanSparkling.exe 同一层），再运行 install.bat。")

    missing = [n for n in PAYLOAD_DLLS if not os.path.isfile(os.path.join(DLL_SRC, n))]
    if missing:
        die("缺少 _vrm_mod_payload\\" + "、".join(missing) + "，压缩包可能解压不完整，请重新解压后再试。")

    os.makedirs(BAK, exist_ok=True)
    os.makedirs(os.path.join(MOD, "models"), exist_ok=True)
    os.makedirs(SONGS, exist_ok=True)

    # ---- 1. offline patch (URL rewrite in Assembly-CSharp.dll) ----
    print("[1/4] 离线补丁：Assembly-CSharp.dll ...")
    patch_py = os.path.join(OFF, "patch.py")
    if not os.path.isfile(patch_py):
        die("缺少 _offline_mod/patch.py，压缩包可能解压不完整。")
    sys.stdout.flush()
    rc = subprocess.call([sys.executable, patch_py])
    if rc != 0:
        die("离线补丁失败（Assembly-CSharp.dll 可能版本不符，详见上方输出）。")

    # ---- 2. copy mod assemblies + runtime libraries ----
    print("[2/4] 安装 VrmMod / SongMod / OfflineFix 及运行库 ...")
    for name in PAYLOAD_DLLS:
        try:
            shutil.copy2(os.path.join(DLL_SRC, name), os.path.join(MANAGED, name))
        except Exception as e:
            die("复制 %s 失败：%s" % (name, e))
        print("      已复制到 DanSparkling_Data\\Managed\\" + name)

    # ---- 3. migrate legacy custom_songs ----
    print("[3/4] 检查并迁移旧歌曲目录 ...")
    migrate_old_songs()

    # ---- 4. register in Unity json files ----
    print("[4/4] 注册 VrmMod / SongMod / OfflineFix 到 Unity 配置 ...")
    p_asm = os.path.join(DATA, "ScriptingAssemblies.json")
    bak_asm = os.path.join(BAK, "ScriptingAssemblies.json.orig")
    if not os.path.isfile(p_asm):
        die("找不到 DanSparkling_Data\\ScriptingAssemblies.json。")
    if not os.path.exists(bak_asm):
        shutil.copy2(p_asm, bak_asm)
    try:
        d = json.load(open(p_asm, "r", encoding="utf-8"))
        for name in MOD_DLLS:
            if name not in d["names"]:
                d["names"].append(name)
                print("      ScriptingAssemblies.json: 已添加 " + name)
        json.dump(d, open(p_asm, "w", encoding="utf-8"), separators=(",", ":"))
    except Exception as e:
        die("修改 ScriptingAssemblies.json 失败：%s" % e)

    p_init = os.path.join(DATA, "RuntimeInitializeOnLoads.json")
    bak_init = os.path.join(BAK, "RuntimeInitializeOnLoads.json.orig")
    if not os.path.isfile(p_init):
        die("找不到 DanSparkling_Data\\RuntimeInitializeOnLoads.json。")
    if not os.path.exists(bak_init):
        shutil.copy2(p_init, bak_init)
    try:
        r = json.load(open(p_init, "r", encoding="utf-8"))
        mod_names = {e["assemblyName"] for e in ENTRIES}
        root = [e for e in r.get("root", []) if e.get("assemblyName") not in mod_names]
        root.extend(dict(e) for e in ENTRIES)
        r["root"] = root
        json.dump(r, open(p_init, "w", encoding="utf-8"), separators=(",", ":"))
        print("      RuntimeInitializeOnLoads.json: 已注册 SongMod / VrmMod / OfflineFix")
    except Exception as e:
        die("修改 RuntimeInitializeOnLoads.json 失败：%s" % e)

    print("")
    print("========================================")
    print(" Install complete! 安装完成。")
    print("")
    print(" 启动游戏：双击 _offline_mod\\start_game.bat")
    print(" 进入游戏后按 F1 打开 VRM / VR 设置菜单。")
    print(" 自定义歌曲：把歌曲文件夹放进 _custom_songs\\（独立于 _vrm_mod）。")
    print(" 制作谱面：双击 启动谱面编辑器.bat（或打开 song_editor\\index.html）。")
    print(" 说明文档：README_CN.md / README_EN.md / README_JP.md / 使用说明.txt")
    print("========================================")


if __name__ == "__main__":
    main()
