#!/usr/bin/env python3
"""GPT-DOUG / STORAGE RSI: guarded macOS cache cleanup and Ollama model relocation."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
import time
import uuid

GIB = 1024**3
CHUNK = 4 * 1024**2

class GuardError(RuntimeError):
    pass

def say(msg):
    print(msg, flush=True)

def run(argv, *, env=None, timeout=90, check=True):
    p = subprocess.run(argv, env=env, text=True, stdout=subprocess.PIPE,
                       stderr=subprocess.PIPE, timeout=timeout)
    if check and p.returncode:
        raise GuardError(f"{argv[0]} failed ({p.returncode}): {p.stderr.strip()[:350]}")
    return p

def free(path):
    return shutil.disk_usage(path).free

def fmt(n):
    return f"{n/GIB:.2f} GiB"

BLOB_NAME = re.compile(r"sha256-[0-9a-f]{64}\Z")
FILE_KINDS = ("file", "manifest_link")

def manifest_alias(root, path, rel, link_stat):
    """Ollama v0.40+ aliases are relative links to content-addressed manifest blobs.
    Permit ONLY this exact internal layout; never dereference an outside or chained link.
    """
    parts=Path(rel).parts
    if len(parts)<5 or parts[0]!="manifests-v2":
        raise GuardError(f"Unexpected symbolic link outside manifests-v2: {path}")
    raw=os.readlink(path)
    if os.path.isabs(raw):
        raise GuardError(f"Absolute manifest link needs manual review: {path}")
    root_abs=Path(os.path.abspath(root))
    target=Path(os.path.abspath(path.parent/raw))
    blobs=root_abs/"blobs"
    if target.parent!=blobs or not BLOB_NAME.fullmatch(target.name):
        raise GuardError(f"Manifest alias does not point into the canonical blobs directory: {path}")
    if not stat.S_ISDIR(blobs.lstat().st_mode):
        raise GuardError("Canonical blobs directory is not a real directory.")
    ts=target.lstat()
    if not stat.S_ISREG(ts.st_mode):
        raise GuardError(f"Manifest alias target is not a regular file: {path}")
    # Link metadata and raw target are included in the source snapshot for mutation detection.
    return ("manifest_link",ts.st_size,link_stat.st_mtime_ns,link_stat.st_ino,link_stat.st_dev,
            raw,str(target.relative_to(root_abs)))

def inventory(root):
    """Snapshot regular contents and narrowly approved Ollama v2 manifest aliases."""
    if not root.is_dir() or root.is_symlink():
        raise GuardError(f"Expected a real directory: {root}")
    result={}
    root_device=root.stat().st_dev
    for dirpath, dirs, files in os.walk(root,followlinks=False,onerror=lambda e: (_ for _ in ()).throw(e)):
        here=Path(dirpath)
        for name in sorted(dirs + files):
            path=here/name
            s=path.lstat()
            rel=str(path.relative_to(root))
            if s.st_dev!=root_device or (stat.S_ISDIR(s.st_mode) and os.path.ismount(path)):
                raise GuardError(f'Nested filesystem is not part of the model store: {path}')
            if stat.S_ISDIR(s.st_mode):
                result[rel]=("dir",0,s.st_mtime_ns,s.st_ino,s.st_dev)
            elif stat.S_ISREG(s.st_mode):
                result[rel]=("file",s.st_size,s.st_mtime_ns,s.st_ino,s.st_dev)
            elif stat.S_ISLNK(s.st_mode):
                result[rel]=manifest_alias(root,path,rel,s)
            else:
                raise GuardError(f"Unexpected special file: {path}")
    return result

def file_digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        while True:
            b=f.read(CHUNK)
            if not b:
                break
            h.update(b)
    return h.hexdigest()

def copy_verified(src, dest, original, guard, event):
    """Copy to a newly-created destination, hash every file, retry a failed readback once."""
    dest.mkdir(parents=True, exist_ok=False)
    dirs=[p for p,v in original.items() if v[0]=="dir"]
    for rel in sorted(dirs,key=lambda p:(p.count(os.sep),p)):
        guard()
        (dest/rel).mkdir()
    hashes={}
    total=sum(v[1] for v in original.values())
    done=0
    for rel,v in sorted(original.items()):
        if v[0] not in FILE_KINDS:
            continue
        # Materialize verified v2 aliases as regular-file manifests. Ollama supports
        # this fallback on drives such as exFAT which cannot store POSIX symlinks.
        source=src/(v[6] if v[0]=="manifest_link" else rel)
        target=dest/rel
        for attempt in range(2):
            guard()
            h=hashlib.sha256()
            # Unique destination, never overwrites user-owned data.
            try:
                with source.open("rb") as f,target.open("wb") as out:
                    while True:
                        b=f.read(CHUNK)
                        if not b:
                            break
                        h.update(b)
                        out.write(b)
                    out.flush()
                    os.fsync(out.fileno())
                guard()
                digest_name=Path(v[6] if v[0]=="manifest_link" else rel)
                if (v[0]=="manifest_link" or digest_name.parent==Path("blobs")) and BLOB_NAME.fullmatch(digest_name.name):
                    expected=digest_name.name.removeprefix("sha256-")
                    if h.hexdigest()!=expected:
                        raise GuardError(f"Source blob does not match its content-addressed digest: {rel}")
                if target.stat().st_size==v[1] and file_digest(target)==h.hexdigest():
                    hashes[rel]=h.hexdigest()
                    break
                raise GuardError(f"checksum mismatch: {rel}")
            except (OSError,GuardError) as exc:
                event("copy_retry" if attempt==0 else "copy_failed",file=rel,error=str(exc)[:300])
                if attempt==1:
                    raise
        done+=v[1]
        if v[1]>64*1024**2:
            say(f"  VERIFIED {fmt(done)} / {fmt(total)}  ({100*done/max(1,total):.1f}%)")
    if inventory(src)!=original:
        raise GuardError("Model directory changed during migration. Original retained.")
    verify_tree(dest, original, hashes, guard, deep=False)
    return hashes

def verify_tree(dest, original, hashes, guard, *, deep):
    guard()
    current=inventory(dest)
    if set(current)!=set(original):
        raise GuardError("Destination file/directory set differs from source.")
    for rel,v in original.items():
        expected=("file" if v[0]=="manifest_link" else v[0],v[1])
        if current[rel][:2]!=expected:
            raise GuardError(f"Destination type or size differs: {rel}")
        if deep and v[0] in FILE_KINDS:
            guard()
            if file_digest(dest/rel)!=hashes[rel]:
                raise GuardError(f"Destination checksum changed: {rel}")

def disk_info(target):
    return plistlib.loads(run(["/usr/sbin/diskutil","info","-plist",str(target)],timeout=15).stdout.encode())

def mount_record(output, mount):
    """Identify the exact mounted path and its backing raw disk. Reject ambiguous sources."""
    matches=[]
    for line in output.splitlines():
        source, sep, rest=line.partition(" on ")
        if not sep or not rest.endswith(")"):
            continue
        path, sep, flags=rest.rpartition(" (")
        if not sep or path!=str(mount):
            continue
        match=re.fullmatch(r"(?:ntfs-3g[@:])?/dev/r?(disk[0-9]+s[0-9]+)",source)
        opts=tuple(x.strip().lower() for x in flags[:-1].split(","))
        if not match or not opts or opts[0] not in ("ntfs","macfuse","osxfuse","fusefs","macfusefs"):
            raise GuardError(f"Cannot validate backing device or filesystem: {line}")
        matches.append((match.group(1),opts))
    if len(matches)!=1:
        raise GuardError(f"Expected exactly one recognized mount record for {mount}")
    return matches[0]

def validate_ntfs(info, device, name, prior=None):
    """Require actual external NTFS media, not a mounted folder or different drive."""
    if info.get("Internal") is not False or info.get("DeviceIdentifier")!=device:
        raise GuardError("Physical partition is not the verified external device.")
    types=" ".join(str(info.get(k,"")) for k in ("Content","FilesystemType","FilesystemName","FileSystemPersonality","Type")).lower()
    if "ntfs" not in types:
        raise GuardError("The backing physical partition is not recognized as NTFS.")
    actual=info.get("VolumeName")
    if actual!=name and not (prior and not actual and prior.get("VolumeName")==name):
        raise GuardError("NTFS partition's volume name could not be verified.")
    if prior:
        for key in ("DeviceIdentifier","VolumeUUID","DiskUUID","ParentWholeDisk","PartitionMapPartitionOffset","DiskSize"):
            if prior.get(key) is not None and info.get(key) is not None and prior[key]!=info[key]:
                raise GuardError(f"External partition identity changed: {key}")
    return info

def writable_flag(mount):
    return not bool(os.statvfs(mount).f_flag & getattr(os,"ST_RDONLY",1))

def mounty_record(mount, name, prior=None, expected_device=None):
    if mount.is_symlink() or mount.parent.is_symlink() or not os.path.ismount(mount):
        raise GuardError(f"Not a real mounted Mounty volume: {mount}")
    device,opts=mount_record(run(["/sbin/mount"],timeout=15).stdout,mount)
    if opts[0]=="ntfs" or "read-only" in opts or not writable_flag(mount):
        raise GuardError("Mounty has not mounted the volume read/write.")
    if expected_device and expected_device!=device:
        raise GuardError("Mounty mounted a different device from the original Elements.")
    info=validate_ntfs(disk_info("/dev/"+device),device,name,prior)
    return device,info,opts

def mounty_setup(volume):
    """Install missing official dependencies, then wait for a user-approved remount.
    Never enable kernel extensions, alter startup security, force mount, or repair a disk.
    """
    if not sys.stdin.isatty():
        raise GuardError("Use an interactive Terminal for backup and remount confirmation.")
    native=Path("/Volumes")/volume
    mount=Path.home()/".mounty"/volume
    say("MOUNTY // NTFS PREFLIGHT")
    prior=None
    device=None
    if os.path.ismount(native) and not native.is_symlink():
        prior=disk_info(native)
        device=prior.get("DeviceIdentifier")
        if not isinstance(device,str) or not re.fullmatch(r"disk[0-9]+s[0-9]+",device):
            raise GuardError("Unrecognized external NTFS partition identifier.")
        validate_ntfs(prior,device,volume)
    elif os.path.ismount(mount):
        device,prior,_=mounty_record(mount,volume)
    else:
        raise GuardError(f"Connect {volume} and mount it normally before proceeding.")
    say(f"Verified external partition: {device} | volume: {volume}")
    say("A verified independent backup of existing Elements files is required before NTFS writes.")
    if input("Type BACKED UP only if those files are backed up elsewhere: ").strip()!="BACKED UP":
        raise GuardError("Backup not confirmed. No driver install, remount, or model migration attempted.")
    brew=shutil.which("brew")
    if not brew:
        raise GuardError("Homebrew not found; no automatic installation.")
    # Keep all Homebrew security/trust prompts visible; never auto-approve.
    env=dict(os.environ,HOMEBREW_NO_AUTO_UPDATE="1",HOMEBREW_NO_INSTALL_CLEANUP="1")
    for kind,name in (("cask","macfuse"),("formula","gromgit/fuse/ntfs-3g-mac"),("cask","mounty")):
        installed=run([brew,"list","--"+kind,"--versions",name],env=env,timeout=40,check=False)
        if installed.returncode==0 and installed.stdout.strip():
            say(f"PASS installed: {name}")
            continue
        if free(Path("/System/Volumes/Data"))<3*GIB:
            raise GuardError("Less than 3 GiB available; free more internal space before installing drivers.")
        say(f"INSTALL {name}; read and respond to Homebrew prompts.")
        subprocess.run([brew,"install","--"+kind,name],env=env,check=True)
    if not os.path.ismount(mount):
        run(["/usr/bin/open","-a","Mounty"],timeout=15)
        say("In Mounty's menu bar, select ONLY the verified Elements disk and choose Re-mount.")
        say("If a security-policy downgrade, dirty-volume repair, or force-mount is requested, STOP.")
        input("When Mounty reports a writable Elements mount, press Enter (or Ctrl-C to stop): ")
    device_after,info,_=mounty_record(mount,volume,prior,device)
    say(f"PASS: {device_after} at {mount} is a recognized writable external NTFS mount.")
    return mount,prior,device_after

def mounty_guard(mount, volume, prior, device):
    """Reconfirm the exact FUSE mount and physical NTFS partition before any write."""
    initial_device,info,options=mounty_record(mount,volume,prior,device)
    st_dev=mount.stat().st_dev
    identity=(st_dev,info.get("VolumeUUID"),initial_device)
    def check():
        if mount.is_symlink() or mount.parent.is_symlink() or not os.path.ismount(mount) or mount.stat().st_dev!=st_dev or not writable_flag(mount):
            raise GuardError("Mounty disk disconnected, changed, or became read-only.")
        current,opts=mount_record(run(["/sbin/mount"],timeout=15).stdout,mount)
        if current!=initial_device or opts[0]!=options[0] or "read-only" in opts:
            raise GuardError("Mounty backing device changed.")
    def recheck():
        check()
        _,again,_=mounty_record(mount,volume,info,initial_device)
        validate_ntfs(again,initial_device,volume,prior)
    recheck()
    with tempfile.NamedTemporaryFile(prefix=".xunia-write-test-",dir=mount) as probe:
        probe.write(b"XUNIA storage guard")
        probe.flush()
        os.fsync(probe.fileno())
    recheck()
    return check,info,identity,recheck

def volume_guard(mount):
    """Reject unmounted directories, alternate disks, read-only volumes, and unsafe paths."""
    if mount.parent!=Path("/Volumes") or mount.is_symlink() or not os.path.ismount(mount):
        raise GuardError(f"Expected mounted external volume at {mount}. Connect it; do not format it.")
    raw=run(["/usr/sbin/diskutil","info","-plist",str(mount)]).stdout
    info=plistlib.loads(raw.encode())
    if info.get("Internal") is not False or info.get("MountPoint")!=str(mount):
        raise GuardError("diskutil could not identify this as the selected external mounted volume.")
    if info.get("ReadOnlyVolume") or info.get("ReadOnlyMedia"):
        raise GuardError("External volume is read-only. No data will be removed.")
    identity=(mount.stat().st_dev,info.get("VolumeUUID"),info.get("DeviceIdentifier"))
    def check():
        if not os.path.ismount(mount) or mount.is_symlink() or mount.stat().st_dev!=identity[0]:
            raise GuardError("External volume disconnected or replaced. Stop.")
    check()
    with tempfile.NamedTemporaryFile(prefix=".xunia-write-test-",dir=mount) as probe:
        probe.write(b"XUNIA storage guard")
        probe.flush()
        os.fsync(probe.fileno())
    check()
    return check,info,identity

def models_list(ollama, port):
    env=dict(os.environ,OLLAMA_HOST=f"127.0.0.1:{port}",OLLAMA_NO_CLOUD="1")
    env.pop("HTTP_PROXY",None);env.pop("HTTPS_PROXY",None);env.pop("ALL_PROXY",None)
    env["NO_PROXY"]="127.0.0.1,localhost"
    p=run([ollama,"list"],env=env,timeout=10,check=False)
    if p.returncode:
        return None
    result={}
    for line in p.stdout.splitlines()[1:]:
        parts=line.split()
        if len(parts)>=2:
            result[parts[0]]=parts[1]
    return result

def port_open(port):
    try:
        with socket.create_connection(("127.0.0.1",port),timeout=.3):
            return True
    except OSError:
        return False

def ensure_idle():
    for name in ("ollama","Ollama"):
        p=run(["/usr/bin/pgrep","-u",str(os.getuid()),"-x",name],check=False,timeout=5)
        if p.returncode==0:
            raise GuardError("Ollama is still running; quit it from the menu bar or stop its service.")
        if p.returncode!=1:
            raise GuardError("Cannot verify Ollama is stopped.")
    if port_open(11434):
        raise GuardError("Ollama's standard local port is still active. Stop the service first.")

def request_idle():
    try:
        ensure_idle()
        return
    except GuardError:
        pass
    for _ in range(2):
        input("Quit Ollama (menu bar > Quit; stop any terminal server), then press Enter: ")
        try:
            ensure_idle()
            return
        except GuardError as e:
            say(str(e))
    raise GuardError("Ollama remained active. Nothing was relocated.")

def check_default_configuration(src):
    for key in ("OLLAMA_MODELS","OLLAMA_HOST"):
        p=run(["/bin/launchctl","getenv",key],check=False,timeout=5)
        vals=[os.environ.get(key,""),p.stdout.strip()]
        for value in vals:
            if not value:
                continue
            if key=="OLLAMA_MODELS" and Path(value).expanduser().resolve()!=src.resolve():
                raise GuardError("Custom OLLAMA_MODELS configured; refusing to alter the default store.")
            if key=="OLLAMA_HOST" and value not in ("127.0.0.1:11434","localhost:11434","0.0.0.0:11434","http://127.0.0.1:11434","http://localhost:11434"):
                raise GuardError("Non-default OLLAMA_HOST configured; manual migration needed.")

def test_store(ollama, models, log, guard):
    """Start a short-lived isolated loopback-only Ollama server. No inference or downloads."""
    guard()
    with socket.socket() as s:
        s.bind(("127.0.0.1",0))
        port=s.getsockname()[1]
    env=dict(os.environ,OLLAMA_HOST=f"127.0.0.1:{port}",OLLAMA_MODELS=str(models),OLLAMA_NO_CLOUD="1",OLLAMA_NOPRUNE="1")
    env["NO_PROXY"]="127.0.0.1,localhost"
    with log.open("ab") as output:
        server=subprocess.Popen([ollama,"serve"],env=env,stdout=output,stderr=output)
        try:
            end=time.monotonic()+40
            while time.monotonic()<end:
                guard()
                if server.poll() is not None:
                    raise GuardError("Isolated Ollama test server exited; inspect external test log.")
                if port_open(port):
                    result=models_list(ollama,port)
                    if result:
                        if server.poll() is not None:
                            raise GuardError("Test server exited unexpectedly.")
                        return result
                time.sleep(.6)
            raise GuardError("Isolated Ollama test did not return a nonempty model inventory.")
        finally:
            if server.poll() is None:
                server.terminate()
                try:
                    server.wait(timeout=8)
                except subprocess.TimeoutExpired:
                    server.kill()
                    server.wait(timeout=5)

def switch_link(src,dest,backup):
    if src.is_symlink() or not src.is_dir() or backup.exists() or backup.is_symlink():
        raise GuardError("Unexpected source or backup path.")
    src.rename(backup)
    try:
        src.symlink_to(dest,target_is_directory=True)
    except BaseException:
        backup.rename(src)
        raise

def restore_link(src,dest,backup):
    if not backup.is_dir() or backup.is_symlink():
        raise GuardError(f"Cannot automatically restore; preserved backup: {backup}")
    if src.is_symlink() and os.readlink(src)==str(dest):
        src.unlink()
        backup.rename(src)
    elif not src.exists() and not src.is_symlink():
        backup.rename(src)
    else:
        raise GuardError(f"Unexpected local store. Preserved backup: {backup}")

def cache_pass(data,goal,event):
    """Only package-manager supported cache operations. Never blanket-remove user caches."""
    actions=[]
    if shutil.which("npm"):
        actions.append(["npm","cache","clean","--force"])
    if shutil.which("python3"):
        actions.append(["python3","-m","pip","cache","purge"])
    for argv in actions:
        before=free(data)
        if before>=goal:
            break
        try:
            p=run(argv,timeout=180,check=False)
            after=free(data)
            say(f"  {argv[0]} cache: {'PASS' if p.returncode==0 else 'SKIP/ERROR'} | available change {fmt(after-before)}")
            event("cache",tool=argv[0],returncode=p.returncode,before=before,after=after)
        except (subprocess.TimeoutExpired,OSError) as e:
            event("cache_error",tool=argv[0],error=str(e)[:300])

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply",action="store_true",help="run guarded migration; final reclaim requires confirmation")
    parser.add_argument("--target-gib",type=float,default=18,help="stop after free-space target; default 18 GiB")
    parser.add_argument("--volume",default="Elements",help="external volume name under /Volumes")
    parser.add_argument("--self-test",action="store_true",help="test small synthetic store, no user files")
    parser.add_argument("--mounty",action="store_true",help="install missing Mounty dependencies and migrate all models to verified NTFS mount")
    args=parser.parse_args()
    if args.self_test:
        self_test()
        return
    if sys.platform!="darwin" or os.geteuid()==0:
        raise GuardError("This workflow is for macOS; use --self-test on other platforms.")
    if not (1 <= args.target_gib<=200):
        raise GuardError("Target must be 1–200 GiB.")
    if not args.volume or args.volume in (".","..") or "/" in args.volume:
        raise GuardError("Volume must be a single volume name.")
    src=Path.home()/".ollama"/"models"
    mount=Path.home()/".mounty"/args.volume if args.mounty else Path("/Volumes")/args.volume
    data=Path("/System/Volumes/Data")
    start=free(data)
    goal=int(args.target_gib*GIB)
    say("GPT-DOUG // STORAGE RSI")
    say(f"Internal available: {fmt(start)} | target: {fmt(goal)}")
    say(f"External target: {mount}")
    if src.is_symlink():
        say(f"Model store already linked to {src.resolve()}. No second migration.")
        return
    if start>=goal and not args.mounty:
        say("Target reached already. No migration or deletion needed.")
        return
    if src.parent.is_symlink():
        raise GuardError("Ollama configuration directory is a symbolic link; manual review required.")
    if not src.is_dir():
        raise GuardError(f"Default Ollama model directory not found: {src}")
    if src.stat().st_dev!=data.stat().st_dev:
        raise GuardError("The model store is not on the Mac data volume. No internal-space migration needed.")
    original=inventory(src)
    total=sum(v[1] for v in original.values())
    if not total or not any(v[0] in FILE_KINDS and p.startswith(("manifests/","manifests-v2/")) for p,v in original.items()):
        raise GuardError("No recognized Ollama manifests in source. Stop.")
    say(f"Model store: {fmt(total)} logical bytes across {sum(v[0] in FILE_KINDS for v in original.values())} files.")
    say(f"Verified-path v2 aliases detected: {sum(v[0]=='manifest_link' for v in original.values())}; portable manifest copies will preserve their content.")
    say("Preserved: .git, .config, .gpt-doug, .openclaw, Documents, other app data.")
    if not args.apply:
        say("PLAN ONLY — no writes. Run again with --apply when ready.")
        return
    if not sys.stdin.isatty():
        raise GuardError("Use an interactive Terminal for explicit reclaim approval.")
    if args.mounty:
        mount,prior,device=mounty_setup(args.volume)
        guard,info,identity,recheck=mounty_guard(mount,args.volume,prior,device)
    else:
        guard,info,identity=volume_guard(mount)
        def recheck():
            guard()
            again=disk_info(mount)
            if (again.get("VolumeUUID"),again.get("DeviceIdentifier"))!=identity[1:]:
                raise GuardError("Volume identity changed.")
    if free(mount)<total+GIB:
        raise GuardError("External volume needs model size plus 1 GiB free.")
    check_default_configuration(src)
    ollama=shutil.which("ollama")
    if not ollama:
        raise GuardError("Ollama CLI not found.")
    ref=models_list(ollama,11434)
    was_running=bool(ref)
    if ref:
        say("Existing model inventory: "+", ".join(sorted(ref)))
    say("The Elements drive must remain connected to use Ollama after relocation.")
    prompt=("Type MOVE to authorize verified model copy and link: " if args.mounty
            else "Type MOVE to authorize package-cache cleanup, verified model copy and link: ")
    if input(prompt).strip()!="MOVE":
        say("Canceled before cleanup.")
        return
    # A distinct external session directory prevents overwriting any existing data.
    guard()
    token=uuid.uuid4().hex[:10]
    workspace=mount/f"XUNIA-Ollama-{token}"
    workspace.mkdir(exist_ok=False)
    dest=workspace/"models"
    receipt=workspace/"audit.jsonl"
    testlog=workspace/"ollama-test.log"
    def event(kind,**values):
        guard()
        with receipt.open("a",encoding="utf-8") as f:
            f.write(json.dumps({"time":time.strftime("%Y-%m-%dT%H:%M:%S%z"),"event":kind,**values},
                               sort_keys=True)+"\n")
            f.flush()
            os.fsync(f.fileno())
    event("start",free_bytes=start,target_bytes=goal,volume=str(mount),volume_uuid=identity[1])
    if not args.mounty:
        cache_pass(data,goal,event)
    if free(data)>=goal and not args.mounty:
        say("Target reached from caches; no model relocation needed.")
        event("complete",free_bytes=free(data))
        return
    request_idle()
    guard()
    # An original isolated service establishes a baseline if normal service was not available.
    if not ref:
        ref=test_store(ollama,src,testlog,guard)
    ensure_idle()
    original=inventory(src)
    total=sum(v[1] for v in original.values())
    if free(mount)<total+GIB:
        raise GuardError("External free-space guard failed after rescan.")
    say("COPY + SHA-256 verification (may take several minutes on USB HDD)...")
    hashes=copy_verified(src,dest,original,guard,event)
    # Flush data before testing the copy; hash verification is performed file by file.
    run([shutil.which("sync") or "/bin/sync"],timeout=120)
    guard()
    manifest=workspace/"sha256.json"
    with manifest.open("x",encoding="utf-8") as f:
        json.dump(hashes,f,sort_keys=True,indent=2)
        f.flush()
        os.fsync(f.fileno())
    candidate=test_store(ollama,dest,testlog,guard)
    if candidate!=ref:
        raise GuardError("External Ollama model names or IDs differ. Original retained.")
    say(f"PASS: all {len(ref)} model names and IDs match the original.")
    event("external_verified",models=len(ref),files=len(hashes),logical_bytes=total,materialized_aliases=sum(v[0]=="manifest_link" for v in original.values()))
    ensure_idle()
    if inventory(src)!=original:
        raise GuardError("Original model store changed before switch. Original retained.")
    # Confirm a second disk identity lookup just before changing local paths.
    guard()
    recheck()
    backup=src.with_name(f"models.xunia-backup-{token}")
    switched=False
    reclaim_started=False
    try:
        switch_link(src,dest,backup)
        switched=True
        guard()
        listed=test_store(ollama,src,testlog,guard)
        if listed!=ref:
            raise GuardError("Default model path test failed.")
        ensure_idle()
        say("PASS: linked default model path returns the same model names and IDs.")
        event("link_verified",backup=str(backup),destination=str(dest))
        say(f"Original still intact at {backup}.")
        say("Next step removes ONLY that verified original copy to reclaim internal storage.")
        backup_confirmed=True
        if args.mounty:
            say("To remove the internal copy safely, first back up all model files independently (especially custom models).")
            say("Elements alone is not a backup. If you cannot confirm a second copy, preserve the original.")
            backup_confirmed=input("Type MODELS BACKED UP only after verifying the independent model backup: ").strip()=="MODELS BACKED UP"
        if not backup_confirmed or input("Type RECLAIM to free space, or anything else to restore original: ").strip()!="RECLAIM":
            restore_link(src,dest,backup)
            switched=False
            event("reclaim_declined",copy_retained=str(dest))
            say("Original restored; verified external copy retained. No original files removed.")
            return
        guard()
        ensure_idle()
        if not src.is_symlink() or os.readlink(src)!=str(dest):
            raise GuardError("Model link changed. Stop.")
        if inventory(backup)!=original:
            raise GuardError("Backup changed. Stop.")
        say("Final full checksum pass on Elements before removing original...")
        verify_tree(dest,original,hashes,guard,deep=True)
        recheck()
        run([shutil.which("sync") or "/bin/sync"],timeout=120)
        guard()
        ensure_idle()
        event("reclaim_authorized",backup=str(backup))
        reclaim_started=True
        # Only the exact directory renamed by this process; never follow the external link.
        shutil.rmtree(backup)
        switched=False
        end=free(data)
        event("complete",before_bytes=start,after_bytes=end,recovered_bytes=end-start,goal_met=end>=goal)
        say(f"RECOVERED (measured): {fmt(end-start)} | available: {fmt(end)}")
        say(f"Target {'MET' if end>=goal else 'NOT MET; no other data deleted'}. Models: {dest}")
    except BaseException:
        if switched and not reclaim_started:
            restore_link(src,dest,backup)
            say("Rolled back local model path. Original preserved.")
        elif reclaim_started:
            say("Reclaim had begun; do NOT unplug Elements. Use the verified external model store.")
        raise
    finally:
        say(f"External audit: {receipt}")
        if was_running:
            # Only reopen the normal user-facing app if installed; don't reconfigure services.
            if Path("/Applications/Ollama.app").is_dir() or (Path.home()/"Applications"/"Ollama.app").is_dir():
                run(["/usr/bin/open","-a","Ollama"],check=False,timeout=10)
            else:
                say("Restart your normal Ollama service if needed.")

def self_test():
    m=Path("/Users/test/.mounty/Elements")
    assert mount_record(f"/dev/disk4s1 on {m} (macfuse, local, nodev)",m)[0]=="disk4s1"
    assert mount_record(f"ntfs-3g@/dev/rdisk4s1 on {m} (macfuse, local)",m)[0]=="disk4s1"
    fixture={"Internal":False,"DeviceIdentifier":"disk4s1","Content":"Windows_NTFS","VolumeName":"Elements","VolumeUUID":"fixture"}
    assert validate_ntfs(fixture,"disk4s1","Elements")==fixture
    for bad in (
        lambda: mount_record(f"/dev/disk4s1 on {m}X (macfuse, local)",m),
        lambda: mount_record(f"fake on {m} (macfuse, local)",m),
        lambda: mount_record(f"/dev/disk4s1 on {m} (smbfs, local)",m),
        lambda: validate_ntfs(dict(fixture,Internal=True),"disk4s1","Elements"),
        lambda: validate_ntfs(dict(fixture,VolumeName="Other"),"disk4s1","Elements"),
        lambda: validate_ntfs(dict(fixture,VolumeUUID="different"),"disk4s1","Elements",fixture),
    ):
        try:
            bad()
        except GuardError:
            pass
        else:
            raise AssertionError("Unsafe Mounty source accepted")
    say("PASS: exact Mounty mount parser, external NTFS identity and replacement guards")
    with tempfile.TemporaryDirectory(prefix="xunia-test-") as t:
        root=Path(t)
        src=root/"original";src.mkdir()
        (src/"blobs").mkdir();(src/"manifests").mkdir()
        (src/"blobs"/"sha256-fixture").write_bytes(b"hello XUNIA"*100)
        (src/"manifests"/"custom").write_bytes(b"custom model test")
        manifest=b'{"schemaVersion":2,"layers":[]}'
        digest=hashlib.sha256(manifest).hexdigest()
        blob=src/"blobs"/("sha256-"+digest)
        blob.write_bytes(manifest)
        v2=src/"manifests-v2"/"ollama.com"/"library"/"custom"/"latest"
        v2.parent.mkdir(parents=True)
        v2.symlink_to(os.path.relpath(blob,v2.parent))
        original=inventory(src)
        assert original[str(v2.relative_to(src))][0]=="manifest_link"
        target=root/"external"
        events=[]
        hashes=copy_verified(src,target,original,lambda:None,lambda k,**v:events.append(k))
        verify_tree(target,original,hashes,lambda:None,deep=True)
        copied=target/v2.relative_to(src)
        assert copied.is_file() and not copied.is_symlink() and copied.read_bytes()==manifest
        backup=root/"backup"
        switch_link(src,target,backup)
        assert src.is_symlink() and (src/"manifests"/"custom").read_bytes()==b"custom model test"
        restore_link(src,target,backup)
        assert not src.is_symlink() and not backup.exists() and v2.is_symlink() and v2.read_bytes()==manifest
        f=target/"blobs"/"sha256-fixture"
        f.write_bytes(b"x"*f.stat().st_size)
        try:
            verify_tree(target,original,hashes,lambda:None,deep=True)
        except GuardError:
            pass
        else:
            raise AssertionError("same-length corruption was not rejected")
        assert (src/"blobs"/"sha256-fixture").read_bytes()==b"hello XUNIA"*100
        # Force a readback failure once, then confirm bounded retry repairs only staged data.
        from unittest.mock import patch
        real_digest=file_digest
        calls=[0]
        def transient(path):
            calls[0]+=1
            return "bad-hash" if calls[0]==1 else real_digest(path)
        with patch(__name__+".file_digest",side_effect=transient):
            retry_dest=root/"retry"
            retry_hashes=copy_verified(src,retry_dest,inventory(src),lambda:None,lambda k,**v:events.append(k))
        assert "copy_retry" in events
        verify_tree(retry_dest,inventory(src),retry_hashes,lambda:None,deep=True)
        bad=root/"bad";bad.mkdir();(bad/"link").symlink_to(src)
        try:
            inventory(bad)
        except GuardError:
            pass
        else:
            raise AssertionError("unexpected link was not rejected")
        # Reject lookalike aliases with an outside/chained target or an invalid digest.
        outside=root/"outside";outside.write_bytes(b"outside data")
        escape=v2.parent/"escape"
        escape.symlink_to(os.path.relpath(outside,escape.parent))
        try:
            inventory(src)
        except GuardError:
            pass
        else:
            raise AssertionError("external symlink was accepted")
        escape.unlink()
        chained=src/"blobs"/("sha256-"+"0"*64)
        chained.symlink_to(blob)
        escape.symlink_to(os.path.relpath(chained,escape.parent))
        try:
            inventory(src)
        except GuardError:
            pass
        else:
            raise AssertionError("chained manifest link was accepted")
        escape.unlink();chained.unlink()
        blob.write_bytes(b"x"*len(manifest))
        try:
            copy_verified(src,root/"bad-digest",inventory(src),lambda:None,lambda k,**v:events.append(k))
        except GuardError:
            pass
        else:
            raise AssertionError("forged content-addressed manifest was accepted")
        say("PASS: regular files + Ollama manifests-v2, portable aliases, verified copy, rollback, malformed/outside/chained link rejection, content-digest guard, bounded retry; user data untouched.")

if __name__=="__main__":
    try:
        main()
    except (GuardError,OSError,subprocess.SubprocessError,KeyboardInterrupt,EOFError) as e:
        say(f"STOP: {e or 'interrupted'}")
        sys.exit(1)
