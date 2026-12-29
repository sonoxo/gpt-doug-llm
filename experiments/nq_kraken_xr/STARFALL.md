# Starfall Park
Use the KRAKEN Quest APK produced by the GitHub Actions PR build. Extract the artifact, connect an authorized development headset and run from the repository root:

    bash experiments/nq_kraken_xr/native/quest-release.sh install "/path/to/extracted/artifact"

In Horizon's default view hold left grip and tap A. Left grip can also change the selection in other panels. A/X cycle between four fixed viewpoints. Match L/R with the left/right triggers, then move to the next robot. A wrong pulse restarts that robot. Finish all four to light the fireworks. B exits. Progress lasts for this session.

Desktop Godot 4.8 from the repository root:

    godot --path experiments/nq_kraken_xr/native -- --offline --starfall

Q/E send left/right pulses. Tab advances. F6 toggles park mode. The park uses the existing NQ quality feedback loop and a separate simulated relief swarm. No physical device commands or training. Moving attractions are scenery in this stationary VR mode. For walking, ride cameras and companion mode open starfall/web/index.html locally.

## Unreal desktop lighting study
In a fresh Unreal Engine 5 project with Python Editor Script Plugin and Editor Scripting Utilities enabled, use an empty saved level. Enable Lumen GI and reflections on supported desktop hardware. Execute starfall/scene.py through the editor Python script menu. It creates project materials under /Game/StarfallPark/Materials and stages mesh actors, atmospheric lighting and a 21 mm camera in the current level. Save the level after inspecting it. The script refuses a repeat run if that material directory exists. Use a clean test project for retries. This is a static editor scene with procedural materials, not the interactive APK. Requires Unreal validation and final art production.
