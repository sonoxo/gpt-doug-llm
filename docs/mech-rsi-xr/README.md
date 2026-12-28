# GPT-DOUG-LLM MECH RSI / XR — Meta Quest 3S target

This original, browser-based XR research module extends the existing
[humanoid mechanical twin](../humanoid-mech/) and [CL1 RSI lab](../cl1-rsi-lab/).
It uses the canonical 19-link body, 18 CL1 ontology objects and eight declared
ecosystem divisions. It does not create another division or imply live
connections to external services.

## Quest 3S

After the repository's GitHub Pages deployment publishes this directory,
open **https://xunia.org/mech-rsi-xr/** in Meta Quest Browser. The site must be
served over HTTPS. Click Enter Immersive VR if the browser reports support.
Aim a controller at the mech's joints and pull its trigger to inspect the
mapped component. Aim at the floating Run RSI Experiment button and trigger
to run the bounded synthetic experiment. Use the headset's system controls
to exit immersive mode, then review, explicitly approve a local decoder
preview, roll back, or export the evidence in the browser.

A WebGL orbit viewer and normal controls work without an immersive session
where WebGL is available. The model stays in place in immersive VR; no
artificial locomotion, tracking data collection, or physical actuation.
This is a Quest 3S-targeted WebXR implementation; headset compatibility,
performance and stereo rendering still require physical-device acceptance.

## Reproduce

From the repository root (Python 3 and Node.js only):

    python3 -m http.server 8000 --directory docs

Open http://localhost:8000/mech-rsi-xr/ on the host for the browser fallback.
For headset testing use the existing HTTPS Pages deployment, not an
insecure LAN HTTP address. No subscriptions, API keys, dependencies, or
separate native APK are required by this module.

    node --test tests/mech_rsi_xr.test.mjs
    node --check docs/mech-rsi-xr/app.mjs
    node --check docs/mech-rsi-xr/xr.mjs

## Bounded RSI

The existing CL1 seeded rate-bin simulator generates three fixed disjoint
partitions (30 scenarios each). The original decoder applies threshold 1.27
with the existing three-bin median filter. Five or fewer local hill-climb
rounds evaluate adjacent threshold, mean-window and median-filter options
using only training. The final winner is evaluated on the fixed validation
and holdout sets, each requiring a mean balanced-accuracy gain of at least
0.5 percentage point and at most 2 percentage points regression in any
noise band. Failed gates block local promotion.

The experiment is deterministic: repeated runs reproduce the same corpus,
not new independent evidence. Approval recomputes the canonical experiment,
switches only the in-memory preview decoder, and has a rollback button.
The separate seed preview is illustrative and never used for selection.
No code, model weights, policies, devices, or repository state change from
the browser. JSON export is evidence, not certification or hardware telemetry.

Measured in the deterministic test environment: candidate threshold 1.25,
mean window 7, median filter on. Validation gain 8.01 pp; holdout gain 7.58 pp.
These are synthetic results, not evidence of real biological learning,
general AI improvement, or a physical robot's performance.

## Device acceptance checklist

- On Quest 3S, open the secure URL, select Enter Immersive VR, and accept the
  browser's session prompt; confirm both eyes show a stable body and panel.
- Ray-select several joints, run the RSI experiment, exit and verify that
  holdout and validation metrics appear; approve and roll back locally.
- Test session exit/re-entry, seated and standing reference spaces, no
  supported XR device/browser, missing ontology sources, and small screens.
- Observe performance and comfort; stop if the view becomes uncomfortable.
