# -*- coding: utf-8 -*-
"""
Patches Assembly-CSharp.dll in place so the game talks to the local mock server.
The URL string lives in the #US heap as UTF-16LE. We replace it with a string of
IDENTICAL byte length so no metadata offsets shift.

Original: https://dansparkling.com   (24 chars -> 48 bytes UTF-16LE)
Replaced: http://127.0.0.1:8080/pa   (24 chars -> 48 bytes UTF-16LE)

The trailing "/pa" is harmless: the game appends paths like "/user/verifyAccount",
producing "http://127.0.0.1:8080/pa/user/verifyAccount"; the mock server matches
by suffix so it still responds correctly.
"""
import os
import sys

GAME_DATA = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "DanSparkling_Data", "Managed", "Assembly-CSharp.dll",
)
BACKUP = GAME_DATA + ".orig"

ORIG = "https://dansparkling.com"
NEW = "http://127.0.0.1:8080/pa"


def main():
    if not os.path.exists(GAME_DATA):
        print("ERROR: cannot find", GAME_DATA)
        sys.exit(1)

    orig_b = ORIG.encode("utf-16le")
    new_b = NEW.encode("utf-16le")
    if len(orig_b) != len(new_b):
        print("ERROR: length mismatch", len(orig_b), len(new_b))
        sys.exit(1)

    with open(GAME_DATA, "rb") as f:
        data = f.read()

    idx = data.find(orig_b)
    if idx < 0:
        # Already patched?
        if data.find(new_b) >= 0:
            print("Already patched. Nothing to do.")
            return
        print("ERROR: URL string not found. Game version may differ.")
        sys.exit(1)

    if not os.path.exists(BACKUP):
        with open(BACKUP, "wb") as f:
            f.write(data)
        print("Backup saved:", BACKUP)
    else:
        print("Backup already exists, keeping it.")

    patched = data[:idx] + new_b + data[idx + len(orig_b):]
    with open(GAME_DATA, "wb") as f:
        f.write(patched)

    print("Patched at offset 0x%X" % idx)
    print("  %s  ->  %s" % (ORIG, NEW))
    print("Done. Launch start_game.bat to play.")


def restore():
    if not os.path.exists(BACKUP):
        print("ERROR: no backup found at", BACKUP)
        sys.exit(1)
    with open(BACKUP, "rb") as f:
        data = f.read()
    with open(GAME_DATA, "wb") as f:
        f.write(data)
    print("Restored original Assembly-CSharp.dll")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1].lower() == "restore":
        restore()
    else:
        main()
