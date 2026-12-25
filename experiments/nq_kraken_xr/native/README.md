# XUNIA / KRAKEN HORIZON

Native Godot 4 project, original offline-capable civilian science and relief robotics game. The player pilots simulated digital twins, never physical devices. Four fictional, independently generated sectors, three vehicle/robot bodies, four inspection stations and base recharge in each sector. 12 playable scenarios. Public science aggregates are separate from fictional scene coordinates.

## Mac / desktop
Install the free Godot 4 editor from https://godotengine.org/download/. Development tested with Godot 4.8; earlier 4.x versions might need adjustments. The terminal launcher recognizes Godot.app, godot and godot4; it does not install anything. From this directory:

    bash launch.sh run

Use WASD to move, left/right arrows to orbit, E to inspect or recharge, Tab to choose destination, N to toggle simulated assisted traversal, 1 to change region, 2 to change twin, C to change view, P to pause. The sidebar provides checkpoint save/load, feed refresh, optional local model review and ontology JSON export. Explore all four stations and return to the home pad for a 1,500-point completed scenario. The minimap tracks only the fictional world. Offline mode works without any feed requests:

    bash launch.sh offline

## Quest 3S native export setup
The project includes an OpenXR action map (including Oculus Touch bindings), OpenXR support, a native main scene, arm64 debug export preset, comfortable discrete virtual teleport and 30-degree snap turns. The scene is stationary/seated in XR. This is an engine source project, not a signed APK distributed to a headset. The ARM64 Android SDK/export toolchain and HMD were unavailable in the development environment. Do not skip vendor loader setup. Use the official release of Godot for your platform and install matching export templates, Android SDK/JDK, configure Editor Settings, install the compatible official OpenXR Vendors plugin via the Asset Library, enable the Meta loader (or supported Khronos loader) in the Meta Quest preset and install the Android build template. Follow https://docs.godotengine.org/en/stable/tutorials/xr/deploying_to_android.html and vendor device instructions; use only developer mode if you knowingly choose to enable it.

    bash launch.sh editor
    # Once the export prerequisites are configured:
    bash launch.sh quest-build

The debug APK is produced only after successful export; no signing credentials are stored here. On the Quest, connect with USB, approve debugging on the device and use the Godot editor one-click deploy or the official ADB install workflow. Native XR requires a supported runtime; Mac desktop launch disables XR. Actual Quest 3S hardware validation is still required before claiming comfort or performance certification.

XR mapped controls: left thumbstick vertical chooses a destination and teleports; right thumbstick horizontal snap-turns; right trigger inspects/recharges; left trigger teleports; right A changes twin, left X changes region; B/Y returns home; left grip pauses, right grip chooses destination. The OpenXR action map and code have been inspected and loaded by Godot; controller actions have not been exercised on physical hardware. Use a safe seated/stationary play area; do not use while driving.

The existing private WebXR companion remains available for browser access at https://xunia-kraken-cosmos-xr.almightysonoxo.chatgpt.site (separate client, no synchronized progress).

## Telemetry and NQ
- NASA EONET: current returned count of open natural events (up to 100 records). NOAA SWPC: latest returned Kp value and source timestamp. HTTPS, two fixed allowlisted public endpoints, bounded response size, no redirects, timeout, periodic refresh, unavailable/stale labels; no invented live data. Feeds do not determine simulated asset movement. Network access in this environment could not be verified.
- NQ evaluates four speed/energy candidates. RSI is a bounded scenario evaluation and adaptive graphics detail loop, not self-modifying AI or quantum computing. No autonomous changes to deployed code.
- Optional desktop-only Ollama advisory requests two installed local models: qwen2.5:1.5b and gpt-xunia-brain:latest, when manually requested. Advisory text is read-only, never interpreted as game actions, tools, code or commands; unavailable if the models/server are absent. No remote LLM usage, cloud keys or automatic model downloads. Actual model inference was not verified here.
- Ontology includes simulated entities, region, evaluation relationship, source records and bounded audit trace. Local JSON checkpoint and export remain on the device. No identity/location collection, surveillance, weapons, targeting or physical control.

## Test
    bash launch.sh test

Verifies 12 region/twin instantiations, 48 successful station interactions and duplicate rejection, scenario scoring, ontology node integrity, source fixture normalization, and adaptive detail. Parent experiment also has browser and Python bridge tests. Native graphics are procedural and low-poly with instanced decorative geometry; no claimed game-studio-level realism, real GIS streaming, headset frame rate, or verified app-store deployment.
