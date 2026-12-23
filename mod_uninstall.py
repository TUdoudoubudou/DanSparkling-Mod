# -*- coding: utf-8 -*-
"""
DanSparkling Mod uninstaller (v0.8.0).

Restores the original scripts/managed files changed by mod_install.py:
  - restores ScriptingAssemblies.json / RuntimeInitializeOnLoads.json from _vrm_mod/backup
  - removes VrmMod.dll, SongMod.dll, OfflineFix.dll and their runtime libraries
  - restores Assembly-CSharp.dll from Assembly-CSharp.dll.orig (if the backup exists)

Data folders _vrm_mod, _custom_songs, _offline_mod and song_editor
are left in place so your models / songs / configs are never lost.
"""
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
OFF = os.path.join(ROOT, "_offline_mod")
BAK = os.path.join(MOD, "backup")

DLLS = ("VrmMod.dll", "SongMod.dll", "OfflineFix.dll",
        "0Harmony.dll", "NVorbis.dll", "NLayer.dll")


def main():
    print("========================================")
    print(" DanSparkling Mod 卸载程序 (v0.8.0)")
    print("========================================")

    if not os.path.isdir(MANAGED):
        print("[失败] 没有找到 DanSparkling_Data\\Managed，请在游戏根目录运行。")
        sys.exit(1)

    for name in DLLS:
        dll = os.path.join(MANAGED, name)
        if os.path.exists(dll):
            os.remove(dll)
            print("已删除 DanSparkling_Data\\Managed\\" + name)
        else:
            print(name + " 不存在，跳过。")

    for name in ("ScriptingAssemblies.json", "RuntimeInitializeOnLoads.json"):
        bak = os.path.join(BAK, name + ".orig")
        dst = os.path.join(DATA, name)
        if os.path.isfile(bak):
            try:
                shutil.copy2(bak, dst)
                print("已还原 " + name)
            except Exception as e:
                print("[警告] 还原 %s 失败：%s" % (name, e))
        else:
            print("[提示] 没有 %s 的备份（%s），未改动。" % (name, bak))

    off_backup = os.path.join(MANAGED, "Assembly-CSharp.dll.orig")
    if os.path.isfile(off_backup):
        sys.stdout.flush()
        rc = subprocess.call([sys.executable, os.path.join(OFF, "patch.py"), "restore"])
        if rc != 0:
            print("[警告] 还原 Assembly-CSharp.dll 失败，可手动把 Assembly-CSharp.dll.orig 改名为 Assembly-CSharp.dll")
    else:
        print("[提示] 没有 Assembly-CSharp.dll.orig 备份，跳过离线补丁还原。")

    print("")
    print("卸载完成。之后可以直接从 Steam 或 DanSparkling.exe 启动原版游戏。")
    print("数据目录已保留：_vrm_mod（VRM 模型）、_custom_songs（自定义歌曲）、"
          "_offline_mod、song_editor。")


if __name__ == "__main__":
    main()
