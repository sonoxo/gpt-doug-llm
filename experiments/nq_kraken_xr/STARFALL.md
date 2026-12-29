# Starfall Park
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
