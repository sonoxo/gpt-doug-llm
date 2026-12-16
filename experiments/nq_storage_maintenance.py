#!/usr/bin/env python3
"""GPT-DOUG Storage RSI: bounded, allowlisted cache cleanup for macOS.

Default is read-only. --apply removes only regenerable caches, measures free
space after each action, and stops at the target or when candidates run out.
No root access, disk repair, formatting, model deletion or driver installation.
"""
from __future__ import annotations
import argparse
import os
from pathlib import Path
import plistlib
import re
import shutil
import stat
import subprocess
import sys
import tempfile

GIB = 1024**3
DATA = Path("/System/Volumes/Data")

def fmt(n):
    return f"{n / GIB:.2f} GiB"

def say(s):
    print(s, flush=True)

def running():
    # Fail closed if process enumeration fails.
    p = subprocess.run(["/bin/ps", "-axo", "comm="], capture_output=True,
                       text=True, check=True, timeout=15)
    return p.stdout.lower()

def blocked(group, processes):
    needles = {
        "chrome": ("google chrome", "chromium"),
        "firefox": ("firefox",),
        "build": ("homebrew", "/brew", "ccache", "node-gyp", "/clang",
                  "/make", "/ninja", "xcodebuild", "/npm", "/pnpm"),
    }
    return any(x in processes.lower() for x in needles[group])

def safe_directory(home, path):
    """Only ordinary directories rooted in the user's actual cache directory."""
    base = home / "Library" / "Caches"
    try:
        relative = path.relative_to(base)
    except ValueError:
        return False
    if not relative.parts or any(part in ("", ".", "..") for part in relative.parts):
        return False
    try:
        dev = home.stat().st_dev
        current = home
        for part in path.relative_to(home).parts:
            current /= part
            st = current.lstat()
            if not stat.S_ISDIR(st.st_mode) or st.st_dev != dev or os.path.ismount(current):
                return False
        return True
    except OSError:
        return False

def candidate_dirs(home):
    base = home / "Library" / "Caches"
    candidates = [
        (base / "Homebrew/downloads", "build"),
        (base / "ccache", "build"),
        (base / "node-gyp", "build"),
    ]
    # Do not touch actual browser profiles, cookies, or application support.
    chrome = base / "Google/Chrome"
    if safe_directory(home, chrome):
        for profile in sorted(chrome.iterdir()):
            if profile.name == "Default" or re.fullmatch(r"Profile [0-9]+", profile.name):
                if safe_directory(home, profile):
                    for name in ("Cache", "Code Cache", "GPUCache"):
                        candidates.append((profile / name, "chrome"))
    for firefox in (base / "Firefox/Profiles", base / "Mozilla/Firefox/Profiles"):
        if safe_directory(home, firefox):
            for profile in sorted(firefox.iterdir()):
                if safe_directory(home, profile):
                    for name in ("cache2", "startupCache", "shader-cache"):
                        candidates.append((profile / name, "firefox"))
    # Some releases put only cache2 directly in the per-app cache root.
    for parent in (base / "Firefox", base / "Mozilla"):
        for name in ("cache2", "startupCache"):
            candidates.append((parent / name, "firefox"))
    return [(p, g) for p, g in candidates if safe_directory(home, p)]

def scan(path):
    """Return allocated bytes. Reject nested mount points and special files."""
    dev = path.stat().st_dev
    total = 0
    def fail(exc):
        raise exc
    for root, dirs, files in os.walk(path, followlinks=False, onerror=fail):
        for name in dirs + files:
            p = Path(root) / name
            st = p.lstat()
            if stat.S_ISLNK(st.st_mode):
                # Avoid even deleting links in caches; skip the candidate.
                raise ValueError(f"symlink found: {p}")
            if st.st_dev != dev or os.path.ismount(p):
                raise ValueError(f"nested mount: {p}")
            if not (stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode)):
                raise ValueError(f"special file: {p}")
            total += st.st_blocks * 512
    return total

def cleanup(home, data, goal, apply, process_reader=running, report=say):
    before = shutil.disk_usage(data).free
    report(f"Internal available: {fmt(before)} | target: {fmt(goal)}")
    candidates = []
    for path, group in candidate_dirs(home):
        if blocked(group, process_reader()):
            report(f"SKIP active {group}: {path}")
            continue
        try:
            candidates.append((scan(path), path, group))
        except (OSError, ValueError) as exc:
            report(f"SKIP unsafe/unreadable cache: {exc}")
    candidates.sort(reverse=True)
    report(f"Eligible caches: {fmt(sum(item[0] for item in candidates))} (estimate)")
    for size, path, group in candidates:
        if not apply:
            report(f"PLAN {fmt(size)} | {path}")
            continue
        if shutil.disk_usage(data).free >= goal:
            report("Target reached; remaining caches retained.")
            break
        try:
            if blocked(group, process_reader()) or not safe_directory(home, path):
                report(f"SKIP changed/active: {path}")
                continue
            scan(path)
            start = shutil.disk_usage(data).free
            shutil.rmtree(path)
            report(f"CLEAN {path} | free-space change {fmt(shutil.disk_usage(data).free-start)}")
        except (OSError, ValueError) as exc:
            report(f"STOP this candidate: {exc}")
    end = shutil.disk_usage(data).free
    report(f"Measured internal free space: {fmt(end)} | change: {fmt(end-before)}")
    if apply and end < goal:
        report("Target not yet met; no escalation to personal or application files.")
    return end

def volume_info():
    mount = Path("/Volumes/Elements")
    say("\nELEMENTS // READ-ONLY PREFLIGHT")
    try:
        p = subprocess.run(["/usr/sbin/diskutil", "info", "-plist", str(mount)],
                           capture_output=True, check=True, timeout=20)
        info = plistlib.loads(p.stdout)
        if not os.path.ismount(mount) or info.get("Internal") is not False:
            say("STOP: cannot verify Elements as a mounted external disk.")
            return
        kind = info.get("FilesystemType") or info.get("FilesystemName") or info.get("Content") or "unknown"
        read_only = bool(os.statvfs(mount).f_flag & getattr(os, "ST_RDONLY", 1))
        say(f"Filesystem: {kind} | capacity available: {fmt(shutil.disk_usage(mount).free)}")
        say(f"Mount flag: {'READ ONLY' if read_only else 'READ/WRITE (not write-tested)'}")
        if read_only:
            say("STOP migration. Mounty + macFUSE + NTFS-3G is a free third-party option.")
            say("Back up all Elements data elsewhere before installing/mounting a write driver.")
            say("Official instructions: https://mounty.app/")
            say("Never erase, repartition, force-mount, or lower security automatically.")
        else:
            say("For model migration, run the existing nq_storage_rsi.py guarded workflow.")
            say("It will separately verify volume identity and perform a write probe.")
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        say(f"STOP: Elements preflight unavailable: {exc}")

def self_test():
    with tempfile.TemporaryDirectory() as directory:
        home = Path(directory)
        allowed = home / "Library/Caches/Google/Chrome/Default/Cache"
        allowed.mkdir(parents=True)
        (allowed / "temp").write_bytes(b"test" * 1024)
        private = home / "Library/Application Support/Google/Chrome/Default"
        private.mkdir(parents=True)
        (private / "Cookies").write_text("keep")
        runtime = home / ".cache/codex-runtimes"
        runtime.mkdir(parents=True)
        linked = home / "Library/Caches/node-gyp"
        linked.symlink_to(private, target_is_directory=True)
        assert not safe_directory(home, linked)
        assert (allowed, "chrome") in candidate_dirs(home)
        goal = shutil.disk_usage(home).free + GIB
        cleanup(home, home, goal, False, lambda: "", lambda s: None)
        assert allowed.exists()
        cleanup(home, home, goal, True, lambda: "Google Chrome", lambda s: None)
        assert allowed.exists()
        cleanup(home, home, goal, True, lambda: "", lambda s: None)
        assert not allowed.exists()
        assert (private / "Cookies").read_text() == "keep"
        assert linked.is_symlink() and runtime.exists()
        unsafe = home / "Library/Caches/ccache"
        unsafe.mkdir()
        (unsafe / "outside").symlink_to(private)
        try:
            scan(unsafe)
        except ValueError:
            pass
        else:
            raise AssertionError("symlink guard failed")
    say("PASS: plan-only, active-browser protection, cache deletion, profile/runtime preservation, symlink guards")

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--target-gib", type=float, default=6.0)
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        self_test()
        return
    if sys.platform != "darwin" or os.geteuid() == 0:
        ap.error("Run as your normal macOS user, never sudo.")
    if not 1 <= a.target_gib <= 100:
        ap.error("Target must be 1–100 GiB.")
    say("GPT-DOUG // STORAGE RSI MAINTENANCE")
    say("APPLY: approved caches only" if a.apply else "PLAN ONLY: no deletion")
    cleanup(Path.home(), DATA, int(a.target_gib * GIB), a.apply)
    volume_info()
    say("Preserved: Ollama models, GPT-DOUG, Git, Codex runtimes, application data, Documents, Desktop, iCloud.")

if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.SubprocessError, KeyboardInterrupt) as exc:
        say(f"STOP: {exc}")
        sys.exit(1)
