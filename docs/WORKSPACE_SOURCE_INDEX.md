# Consolidated MediBox project sources

The source repository now includes the hardware work that previously lived in
the separate local Adelonix workspace repository (last committed source revision
`ead6f2a`, plus its later camera-pole/rear-mount sources and wiring notes).
The original local repository and its commit history are retained unchanged.

- `enclosure/`: Blender generators, design parameters and historical print guides.
  Generated STL, Blender, 3MF and ZIP outputs stay local. Some generators require
  the original local mesh inputs and Blender; source syntax checks do not verify
  physical fit or regenerate those inputs.
- `network-setup/`: live-Pi/SD-card Wi-Fi setup utility and its tests. Credentials
  are entered privately, not committed as NetworkManager profiles.
- `hardware/medibox-pi/`: motor firmware, phone control, wheel mapping, tag following
  and the offline navigation observation-stage tools and benchmark records.
- `docs/HARDWARE_CONNECTION_RECORD_2026-11-20.md`: current checkpoint followed by
  historical notes. Read its latest checkpoint before older wiring proposals.
- `docs/START_FRESH_WIRING_2026-11-20.md`: withdrawn historical wiring proposal;
  retained for context, not installation instructions.
- `docs/ADHERONIX_PROJECT_DESCRIPTION.md`: dated product overview; later hardware
  status is in the current hardware record and navigation README.

Paths in historical notes may refer to the original local workspace. Private
configuration, signing material, SSH keys, raw research discussions, customer
records, screenshots/camera captures, downloaded model weights, temporary release
helpers and generated release binaries are intentionally not published here.

The latest robot update is observation-only. It disables driving and has not
passed autonomous floor-delivery acceptance. Source publication does not change
the running robot or authorize motor/medication access.
