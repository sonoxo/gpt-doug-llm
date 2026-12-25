#!/usr/bin/env bash
# Build only on Linux x86_64 with an existing Android SDK and JDK 17.
# For Mac M2 use "install" with the CI-built artifact.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PACKAGE=org.xunia.krakenhorizon
APK=KrakenHorizon-debug.apk
fail(){ printf 'STOP: %s\n' "$*" >&2; exit 1; }
case "${1:-}" in
install)
  DIR="${2:-$ROOT/build}"
  [[ -s "$DIR/$APK" && -s "$DIR/SHA256SUMS" ]] || fail "Extract the CI artifact into $DIR first."
  # Only accept the expected single checksum, not arbitrary paths in an input manifest.
  python3 - "$DIR" "$APK" <<'PY'
import hashlib, pathlib, re, sys
p, name = pathlib.Path(sys.argv[1]), sys.argv[2]
m = re.fullmatch(r'([0-9a-f]{64})  '+re.escape(name)+r'\n?', (p/'SHA256SUMS').read_text())
if not m:
    raise SystemExit('Invalid APK checksum manifest')
with (p/name).open('rb') as f:
    h = hashlib.sha256()
    for chunk in iter(lambda: f.read(1024*1024), b''):
        h.update(chunk)
    digest = h.hexdigest()
if digest != m[1]:
    raise SystemExit('APK checksum mismatch')
print('PASS: APK SHA-256')
PY
  if ! command -v adb >/dev/null; then
    [[ "$(uname -s)" == Darwin ]] && command -v brew >/dev/null || fail "Install official Android platform-tools."
    brew install --cask android-platform-tools
  fi
  adb start-server
  adb devices -l
  [[ "$(adb -d get-state 2>/dev/null)" == device ]] || fail "Connect one Quest over USB and approve debugging on the headset."
  MODEL="$(adb -d shell getprop ro.product.model | tr -d '\r')"
  MAKER="$(adb -d shell getprop ro.product.manufacturer | tr -d '\r')"
  printf 'Connected device: %s %s\n' "$MAKER" "$MODEL"
  [[ "$MODEL $MAKER" =~ [Qq]uest|[Oo]culus|[Mm]eta ]] || fail "Connected device is not identified as a Quest."
  adb -d install -r "$DIR/$APK"
  COMPONENT="$(adb -d shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c com.oculus.intent.category.VR -p "$PACKAGE" | tr -d '\r' | tail -n 1)"
  if [[ "$COMPONENT" != "$PACKAGE/"* ]]; then
    COMPONENT="$(adb -d shell cmd package resolve-activity --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER -p "$PACKAGE" | tr -d '\r' | tail -n 1)"
  fi
  if [[ "$COMPONENT" == "$PACKAGE/"* ]]; then
    adb -d shell am start -n "$COMPONENT"
  else
    echo 'APK installed. Open KRAKEN Horizon in the headset app library (Unknown Sources).'
  fi
  ;;
build)
  [[ "$(uname -s):$(uname -m)" == Linux:x86_64 ]] || fail "Use Linux x86_64 CI to build; Mac supports install."
  for tool in curl python3 unzip keytool; do command -v "$tool" >/dev/null || fail "Missing $tool"; done
  SDK="${ANDROID_SDK_ROOT:-${ANDROID_HOME:-}}"
  [[ -d "$SDK" && -x "${JAVA_HOME:-}/bin/java" ]] || fail "Set ANDROID_SDK_ROOT and JAVA_HOME to Android SDK / JDK 17."
  SDKMANAGER="$SDK/cmdline-tools/latest/bin/sdkmanager"
  [[ -x "$SDKMANAGER" ]] || fail "Android command-line tools missing."
  export ANDROID_HOME="$SDK" ANDROID_SDK_ROOT="$SDK"
  "$SDKMANAGER" --sdk_root="$SDK" "platform-tools" "build-tools;36.1.0" "platforms;android-36" "ndk;29.0.14206865" "cmake;3.22.1"
  WORK="$(mktemp -d)"
  trap 'rm -rf "$WORK"' EXIT
  mkdir -p "$WORK/project" "$WORK/config/godot" "$WORK/data/godot/export_templates/4.8.stable"
  export XDG_CONFIG_HOME="$WORK/config" XDG_DATA_HOME="$WORK/data" XDG_CACHE_HOME="$WORK/cache"
  export GRADLE_USER_HOME="$WORK/gradle"
  # Do not copy local caches, signing keys, or unrelated files.
  cp "$ROOT/"*.gd "$ROOT/"*.tscn "$ROOT/"*.tres "$ROOT/project.godot" "$ROOT/export_presets.cfg" "$WORK/project/"
  if compgen -G "$ROOT/*.uid" >/dev/null; then cp "$ROOT/"*.uid "$WORK/project/"; fi
  fetch_asset(){
    local repo="$1" tag="$2" asset="$3"
    curl --fail --silent --show-error --retry 2 --max-time 120 --proto '=https' --tlsv1.2 "https://api.github.com/repos/$repo/releases/tags/$tag" -o "$WORK/release.json"
    local digest
    digest="$(python3 - "$WORK/release.json" "$repo" "$tag" "$asset" <<'PY'
import json, re, sys
path, repo, tag, asset = sys.argv[1:]
release = json.load(open(path))
if release['tag_name'] != tag or release.get('draft'):
    raise SystemExit('Wrong release')
matches = [a for a in release['assets'] if a['name'] == asset]
if len(matches) != 1:
    raise SystemExit('Missing release asset: '+asset)
a = matches[0]
if a['browser_download_url'] != f'https://github.com/{repo}/releases/download/{tag}/{asset}':
    raise SystemExit('Unexpected asset URL')
if not re.fullmatch(r'sha256:[0-9a-f]{64}', a.get('digest') or ''):
    raise SystemExit('No official asset SHA-256 published')
print(a['digest'][7:])
PY
)"
    curl --fail --silent --show-error --location --retry 2 --max-time 900 --proto '=https' --proto-redir '=https' --tlsv1.2 "https://github.com/$repo/releases/download/$tag/$asset" -o "$WORK/$asset"
    (cd "$WORK"; printf '%s  %s\n' "$digest" "$asset" | sha256sum -c -)
  }
  fetch_asset godotengine/godot-builds 4.8-stable Godot_v4.8-stable_linux.x86_64.zip
  fetch_asset godotengine/godot-builds 4.8-stable Godot_v4.8-stable_export_templates.tpz
  fetch_asset GodotVR/godot_openxr_vendors 5.2.1-stable godotopenxrvendorsaddon.zip
  # Extract only expected roots; reject traversal and symbolic-link entries.
  python3 - "$WORK" <<'PY'
import pathlib, shutil, stat, sys, zipfile
w=pathlib.Path(sys.argv[1])
def extract(archive, dest, transform):
    with zipfile.ZipFile(w/archive) as z:
        for i in z.infolist():
            p=pathlib.PurePosixPath(i.filename)
            if p.is_absolute() or '..' in p.parts or stat.S_ISLNK(i.external_attr >> 16):
                raise SystemExit('Unsafe archive member')
            if i.is_dir():
                continue
            target=transform(p)
            if target is None:
                continue
            out=dest/target
            if out.exists():
                raise SystemExit('Duplicate archive member '+str(out))
            out.parent.mkdir(parents=True, exist_ok=True)
            with z.open(i) as src, out.open('xb') as dst:
                shutil.copyfileobj(src,dst)
extract('Godot_v4.8-stable_linux.x86_64.zip',w,lambda p: p.name if p.name=='Godot_v4.8-stable_linux.x86_64' else None)
extract('Godot_v4.8-stable_export_templates.tpz',w/'data/godot/export_templates/4.8.stable',lambda p: p.name if p.name in {'android_debug.apk','android_release.apk','android_source.zip','version.txt'} else None)
def vendor_path(p):
    for j in range(len(p.parts)-1):
        if p.parts[j:j+2]==('addons','godotopenxrvendors'):
            return pathlib.Path(*p.parts[j:])
    return None
extract('godotopenxrvendorsaddon.zip',w/'project',vendor_path)
assert any((w/'project/addons/godotopenxrvendors').rglob('*')), 'Vendor plugin missing'
PY
  ENGINE="$WORK/Godot_v4.8-stable_linux.x86_64"
  chmod +x "$ENGINE"
  "$ENGINE" --version
  if [[ -f "$WORK/project/addons/godotopenxrvendors/plugin.cfg" ]]; then
    printf '\n[editor_plugins]\nenabled=PackedStringArray("res://addons/godotopenxrvendors/plugin.cfg")\n' >> "$WORK/project/project.godot"
  fi
  python3 - "$WORK/config/godot/editor_settings-4.8.tres" "$JAVA_HOME" "$SDK" <<'PY'
import json, pathlib, sys
p,j,s=sys.argv[1:]
pathlib.Path(p).write_text('[gd_resource type="EditorSettings" format=3]\n\n[resource]\nexport/android/java_sdk_path = '+json.dumps(j)+'\nexport/android/android_sdk_path = '+json.dumps(s)+'\nexport/android/shutdown_adb_on_exit = false\n')
PY
  # CI debug key is ephemeral by default; do not upload it.
  KEY="${KRAKEN_DEBUG_KEYSTORE:-$WORK/debug.keystore}"
  if [[ ! -f "$KEY" ]]; then
    keytool -genkeypair -v -keystore "$KEY" -storepass android -alias androiddebugkey -keypass android -keyalg RSA -keysize 2048 -validity 3650 -dname "CN=Android Debug,O=XUNIA Debug,C=US"
  fi
  export GODOT_ANDROID_KEYSTORE_DEBUG_PATH="$KEY"
  export GODOT_ANDROID_KEYSTORE_DEBUG_USER=androiddebugkey
  export GODOT_ANDROID_KEYSTORE_DEBUG_PASSWORD=android
  # Godot editor polls ADB during initialization. Start it before import.
  "$SDK/platform-tools/adb" start-server
  "$ENGINE" --headless --xr-mode off --path "$WORK/project" --editor --import --quit
  "$ENGINE" --headless --xr-mode off --path "$WORK/project" --quit-after 250 -- --offline --self-test | tee "$WORK/tests.log"
  grep -q '^PASS: all 12' "$WORK/tests.log"
  "$ENGINE" --headless --xr-mode off --path "$WORK/project" --install-android-build-template --export-debug "Meta Quest" "$WORK/$APK"
  [[ -s "$WORK/$APK" ]] || fail "No APK produced."
  TOOLS="$SDK/build-tools/36.1.0"
  "$TOOLS/apksigner" verify --verbose --print-certs "$WORK/$APK"
  "$TOOLS/aapt" dump badging "$WORK/$APK" | tee "$WORK/badging.txt"
  grep -F "package: name='$PACKAGE'" "$WORK/badging.txt"
  grep -Fx "native-code: 'arm64-v8a'" "$WORK/badging.txt"
  "$TOOLS/aapt" dump xmltree "$WORK/$APK" AndroidManifest.xml > "$WORK/manifest.txt"
  grep -Eq 'com\.oculus\.intent\.category\.VR|org\.khronos\.openxr\.intent\.category\.IMMERSIVE_HMD' "$WORK/manifest.txt" || fail "Missing immersive XR intent."
  mkdir -p "$ROOT/build"
  cp "$WORK/$APK" "$ROOT/build/$APK"
  (cd "$ROOT/build"; sha256sum "$APK" > SHA256SUMS)
  echo "PASS: signed ARM64 XR APK: $ROOT/build/$APK"
  ;;
*) echo "Usage: bash quest-release.sh build | install [artifact-directory]"; exit 2;;
esac
