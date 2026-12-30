#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
stop(){ echo "$*" >&2; exit 1; }
if [[ ${1:-} == countershift ]]; then shift; exec python3 "$PWD/countershift.py" "$@"; fi
if [[ ${1:-} == 6600 ]]; then shift; exec python3 "$PWD/epoch.py" "$@"; fi
if [[ ${1:-} == cinema ]]; then
  if [[ $(uname -s) == Darwin && ( ${TERM_PROGRAM:-} != iTerm.app || -n ${TMUX:-} ) ]]; then
    app=/Applications/iTerm.app
    if [[ ! -d "$app" && -d "$HOME/Applications/iTerm.app" ]]; then app="$HOME/Applications/iTerm.app"; fi
    if [[ ! -d "$app" ]]; then
      command -v brew >/dev/null || stop "Install Homebrew or iTerm2 first."
      brew install --cask iterm2
    fi
    folder=$(mktemp -d "${TMPDIR:-/tmp}/xunia.XXXXXXXX")
    script="$folder/Flight.command"
    {
      echo '#!/bin/bash'
      echo 'rm -f "$0"'
      printf 'export STARFALL_MAPS=%q STARFALL_START_OLLAMA=%q\n' "${STARFALL_MAPS:-1}" "${STARFALL_START_OLLAMA:-1}"
      printf 'exec /bin/bash %q atlas\n' "$PWD/kraken.sh"
    } > "$script"
    chmod 700 "$script"
    exec open -a "$app" "$script"
  fi
  set -- atlas
fi
if [[ ${1:-} == infinity ]]; then
  export STARFALL_INFINITY=1
  echo "Starfall simulation • unlimited credits • zero fees • separate save"
  set -- world
fi
case "${1:-world}" in
atlas|browser)
  envdir="${XDG_CACHE_HOME:-$HOME/.cache}/xunia-atlas"
  if [[ ! -x "$envdir/bin/python" ]]; then python3 -m venv "$envdir"; fi
  py="$envdir/bin/python"
  "$py" -c 'import PIL,geonamescache' 2>/dev/null || "$py" -m pip install --only-binary=:all: 'Pillow>=12' 'geonamescache>=3'
  if [[ "$1" == browser ]]; then exec "$py" "$PWD/skyline.py"; fi
  if [[ "${STARFALL_MAPS:-1}" == 1 ]]; then
    echo "Atlas requests nearby streets and USGS or EOX imagery for game coordinates. STARFALL_MAPS=0 skips startup fetch."
  fi
  if [[ "$(uname -s)" == Darwin && "${STARFALL_START_OLLAMA:-1}" == 1 && -d /Applications/Ollama.app ]] && ! pgrep -x ollama >/dev/null; then
    open -gj /Applications/Ollama.app || echo "Using offline dialogue."
  fi
  export STARFALL_ATLAS=1
  shift
  exec "$py" "$PWD/park_world.py" "$@";;
world)
  if (( $# )); then shift; fi
  if [[ -t 0 && -t 1 && "$(uname -s)" == Darwin && ${STARFALL_START_OLLAMA:-1} == 1 && $# == 0 ]]; then
    if [[ -d /Applications/Ollama.app ]] && ! pgrep -x ollama >/dev/null; then
      open -gj /Applications/Ollama.app || echo "Ollama unavailable. Using offline dialogue."
    fi
  fi
  exec python3 "$PWD/park_world.py" "$@";;
terminal) if (( $# )); then shift; fi; exec python3 "$PWD/terminal_park.py" "$@";;
agents) exec open "$PWD/agents.html";;
quest)
  command -v gh >/dev/null || brew install gh
  gh auth status --hostname github.com >/dev/null 2>&1 || gh auth login --hostname github.com --web
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  gh run download 52571784565 --repo sonoxo/gpt-doug-llm -n kraken-quest3s-apk -D "$tmp"
  bash ../native/quest-release.sh install "$tmp"
  exit;;
unreal) ;;
*) stop 'Use infinity, browser, cinema, atlas, world, terminal, agents, quest or unreal';;
esac
[[ "$(uname -s)" == Darwin ]] || stop "Unreal setup requires macOS."
df -h "$HOME"
ue=${UE_ROOT:-}
if [[ -z "$ue" ]]; then
  for d in /Users/Shared/Epic*/UE_5.*; do
    if [[ -x "$d/Engine/Build/BatchFiles/RunUAT.sh" ]]; then ue=$d; fi
  done
fi
if [[ -z "$ue" ]]; then
  if ! open -a 'Epic Games Launcher'; then
    brew install --cask epic-games
    open -a 'Epic Games Launcher'
  fi
  stop "Sign in to Epic and install UE5 with Templates and Android support. Check free space in the installer. Rerun this command."
fi
xcrun --find metal >/dev/null || stop "Install Xcode and Metal tools, finish first launch and retry."
editor="$ue/Engine/Binaries/Mac/UnrealEditor.app/Contents/MacOS/UnrealEditor"
uat="$ue/Engine/Build/BatchFiles/RunUAT.sh"
[[ -x "$editor" && -x "$uat" ]] || stop "Set UE_ROOT to the installed UE_5.x folder."
template=""
for d in "$ue"/Templates/*; do
  if [[ -f "$d/Content/VRTemplate/Blueprints/VRGameMode.uasset" ]]; then template=$d; break; fi
done
[[ -n "$template" ]] || stop "Install Epic's VR template with VRGameMode. No template matching this layout."
[[ $(df -Pk "$HOME" | awk 'END{print $4}') -ge 20971520 ]] || stop "Build guard needs 20 GiB of working space. No files removed."
"$uat" Turnkey -Command=InstallSDK -platform=Android -SdkType=Full -BestAvailable -Unattended -nocompile -nocompileuat
"$uat" Turnkey -Command=VerifySdk -platform=Android
export PATH="$HOME/Library/Android/sdk/platform-tools:$PATH"
adb -d shell getprop ro.product.model | tr -d '\r' | grep -Eiq '^((Meta|Oculus) )?Quest 3S$' || stop "Connect one Quest 3S and approve USB debugging."
work=$(mktemp -d "$HOME/Starfall.XXXXXXXX")
echo "Working in $work"
cp -R "$template/Content" "$template/Config" "$work/"
cp scene.py "$work/"
project="$work/Starfall.uproject"
python3 - "$template" "$work" <<'PY'
import json, pathlib, sys
src,dst=map(pathlib.Path,sys.argv[1:])
p=json.loads(next(src.glob('*.uproject')).read_text(encoding='utf-8-sig'))
if p.get('Modules'): raise SystemExit('Blueprint template required')
plugins=p.setdefault('Plugins',[])
for name in ('OpenXR','PythonScriptPlugin','EditorScriptingUtilities'):
    plugins[:]=[x for x in plugins if x['Name']!=name]
    plugins.append(dict(Name=name,Enabled=True))
(dst/'Starfall.uproject').write_text(json.dumps(p))
with (dst/'Config/DefaultEngine.ini').open('a') as f:
    f.write("""
[/Script/EngineSettings.GameMapsSettings]
GameDefaultMap=/Game/StarfallPark/Plaza
EditorStartupMap=/Engine/Maps/Entry

[/Script/AndroidRuntimeSettings.AndroidRuntimeSettings]
PackageName=org.xunia.starfallpark
bBuildForArm64=True
bSupportsVulkan=True
bPackageDataInsideApk=True
bPackageForMetaQuest=True

[/Script/Engine.RendererSettings]
r.MobileHDR=False
vr.MobileMultiView=True
""")
PY
export STARFALL_GENERATE=1
"$editor" "$project" "-ExecutePythonScript=$work/scene.py" -unattended -nosplash -stdout
[[ -s "$work/Saved/Starfall.ready" ]] || stop "Scene validation failed. Inspect $work/Saved/Logs"
"$uat" BuildCookRun -project="$project" -platform=Android -cookflavor=ASTC -map=/Game/StarfallPark/Plaza -clientconfig=Development -build -cook -stage -pak -package -archive -archivedirectory="$work/out"
apk=$(find "$work/out" -name '*.apk' ! -name '*unaligned*' -print)
[[ -f "$apk" ]] || stop "Expected one packaged APK in $work/out."
adb -d shell getprop ro.product.model | tr -d '\r' | grep -Eiq '^((Meta|Oculus) )?Quest 3S$' || stop "Reconnect Quest 3S."
adb -d install -r "$apk"
adb -d shell am start -W -a android.intent.action.MAIN -c com.oculus.intent.category.VR -p org.xunia.starfallpark
