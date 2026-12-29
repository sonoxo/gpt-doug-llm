# Starfall Park

## First-person terminal park (default)

    bash experiments/nq_kraken_xr/starfall/kraken.sh

Use Python 3.8+ and a UTF-8 terminal with 256 colors. Try 120 columns by 40 lines. The park is a bounded 3D scene drawn as two pixels per character with perspective projection, depth testing and a moving camera. No graphics drivers, package installs or headset required.

- Walk with WASD, turn with J/L and tilt with I/K. Tap M for the north-up map. Your position or boarding gate is @.
- Cycle seven destinations with Tab or T. N follows a walkable route to the selected destination. N again or manual movement cancels guidance. A gold marker identifies your goal.
- Press F within 3.3 metres to talk or board. F again leaves the conversation or returns you to the gate. The Sky Wheel, Carousel and Comet Express run independently of repair progress.
- Pip, Vega, Sol and Echo each have a Q/E signal puzzle. A wrong pulse resets only that robot. Repair all four to release the Kraken. R resets the session. X exits.
- Radio the fixed local agents at any time. 1 asks SKYDIVE for the nearest attraction. 2 asks DOUG to face the goal while walking. 3 requests a CHAOS pulse review. 4 requests the HIVE completion report.
- The NQ feedback loop samples 16 render times, lowers decorative detail above 52 ms and restores it below 22 ms. The level stays between 0 and 2 and has no effect on game rules. No model training, network traffic or real devices.

For a single frame use `bash experiments/nq_kraken_xr/starfall/kraken.sh world --snapshot`. Test the guided tour with `python3 experiments/nq_kraken_xr/starfall/test_park_world.py`.

## Classic terminal edition

    bash experiments/nq_kraken_xr/starfall/kraken.sh terminal

Python 3 on macOS or Linux, offline. Use a UTF-8 terminal at least 56 columns by 19 lines. Try 120 by 40 for a larger view. This edition draws animated ANSI pixel art directly in your shell. It never starts a browser, build tool or headset connection.

Play the Q/E pattern shown for each robot. Pip starts with Q E E. A and D move between stations and clear unfinished sequences. A mistake resets the current sequence. Repaired robots stay online until reset or exit. Watch the signal flash across the four fixed agents and press 1 through 4 to inspect the last input, routing, check or relay. Finish all four for the fireworks finale. R resets and X exits.

Use `bash experiments/nq_kraken_xr/starfall/kraken.sh terminal --snapshot` for one frame. Redirected output uses plain text. Set NO_COLOR=1 to disable colors. Run `python3 experiments/nq_kraken_xr/starfall/test_terminal_park.py` to check game rules, screen sizes and a full pseudo-terminal session.

## Optional headset edition

Use the KRAKEN Quest APK produced by the GitHub Actions PR build. Extract the artifact, connect an authorized development headset and run from the repository root:

    bash experiments/nq_kraken_xr/native/quest-release.sh install "/path/to/extracted/artifact"

In Horizon's default view hold left grip and tap A. Left grip can also change the selection in other panels. A/X cycle between four fixed viewpoints. Match L/R with the left/right triggers, then move to the next robot. A wrong pulse restarts that robot. Finish all four to light the fireworks. B exits. Progress lasts for this session.

Desktop Godot 4.8 from the repository root:

    godot --path experiments/nq_kraken_xr/native -- --offline --starfall

Q/E send left/right pulses. Tab advances. F6 toggles park mode. The park uses the existing NQ quality feedback loop and a separate simulated relief swarm. No physical device commands or training. Moving attractions are scenery in this stationary VR mode. For walking, ride cameras and companion mode open starfall/web/index.html locally.

## Manual Unreal desktop lighting study
In a fresh Unreal Engine 5 project with Python Editor Script Plugin and Editor Scripting Utilities enabled, use an empty saved level. Enable Lumen GI and reflections on supported desktop hardware. Execute starfall/scene.py through the editor Python script menu. It creates project materials under /Game/StarfallPark/Materials and stages mesh actors, atmospheric lighting and a 21 mm camera in the current level. Save the level after inspecting it. The script refuses a repeat run if that material directory exists. Use a clean test project for retries. This is a static editor scene with procedural materials, not the interactive APK. Requires Unreal validation and final art production.

## Signal deck
From experiments/nq_kraken_xr/starfall on macOS, run `bash kraken.sh agents`. Select a node, play Q/E, and switch stations with Next. In the native park use Y or G to show the signal panel. SKYDIVE senses the input, DOUG routes to the selected station, CHAOS checks the sequence and HIVE shows the result. These are fixed stages of a local simulation. The animation illustrates data flow. No agent training, evolution, external services or live LLM inference. Run `node test-agents.cjs` for the logic test.

## Mac launcher
- `bash kraken.sh quest` downloads the tested Godot debug build from Actions run 52571784565 during its seven-day retention period. Requires GitHub access, macOS Homebrew for missing tools, developer mode and USB authorization. For later builds use the install command above with a new extracted artifact. Each CI build has a fresh signing key. Android may reject updates. The script never uninstalls an existing app.
- `bash kraken.sh unreal` is an experimental separate Unreal build. It opens or installs Epic Games Launcher when UE is absent. Complete Epic sign-in and install UE5 with Android and the Blueprint VR template, Xcode and Metal. Rerun with UE_ROOT set for custom installs. Turnkey installs the SDK and may need license acceptance. Check disk space for the SDK and cooked assets beyond the script's 20 GiB working space check. Each build uses a fresh Starfall directory in your home folder. No automatic cleanup.
- Unreal uses Epic's local VR template, a new map, procedural architecture and atmosphere. The scene is static. The Godot repair game and signal panel are exclusive to the native Godot build. Unreal template layout, cooking, headset interaction, performance and visual fidelity need hardware validation.
