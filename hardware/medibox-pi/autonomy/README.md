# Offline delivery navigation — observation-stage implementation

This is a research implementation, not a validated autonomous medication delivery
system. The existing MediBox service retains medication, weight, reminder and
confirmation behavior. When `autonomy_observation: true`, it explicitly rejects
ARM, MOVE and FOLLOW requests and publishes private camera frames locally. The
separate AI observer has **no motor, serial, GPIO or medication-lock interface**.

## Confirmed hardware and destination

- Pi 5, 16 GB, CPU only; camera detected as IMX708, mounted with 180° correction.
- Owner reconfirmed 14 December: ultrasonic **physical 16/18 = BCM23/24**;
  buzzer **physical 12 = BCM18**. Do not reinterpret these as BCM16/18.
- Sensor supply owner measured approximately 5 V; Echo uses two 10 kΩ resistors.
- Five NiMH AA motor cells, VIN jumper removed; motor battery OFF for these tests.
- Bed 1 uses existing `DICT_4X4_50` marker 23. The printable SVG specifies a
  **120 mm black square**. Print at 100% and measure it; a phone display is a
  different physical size. No measured size or camera calibration is assumed.
- No electronic medication lock, wheel encoders, IMU, side/rear range or cliff
  sensors have been confirmed. Software cannot prevent access to an open tray.

## Implemented behavior

`vision.py` uses the official AprilTag 3 native `tagAruco4x4_50` family, preserving
the existing marker. IDs 0, 23 and 49 were tested in all four rotations. Duplicate
IDs are rejected. Pose uses calibrated intrinsics, distortion and measured marker
size with IPPE; high reprojection error or ambiguous pose cannot verify arrival.
Markers must have edges at least 30 pixels long, sufficient decode margin and
agreement between AprilTag and OpenCV marker decoding at the same image corners.
This removed intermittent small candidate IDs in the subsequent room-scene check;
it is not a measured destination false-positive rate.
Calibration resolution must match the frame. Fixed lens position must also match
the calibration capture; the existing autofocus camera is not yet calibrated.
The live observer refuses calibrated pose if frame metadata does not confirm
fixed focus at the calibration lens position. `camera_fixed_lens_position` must
be set and validated during calibration; no value is invented here.

`models.py` runs YOLO26n using native NCNN CPU inference, letterboxing and
class-aware NMS for the official export's 84×2100 output. COCO includes person,
chair and bed; detection is a hint, not patient identity or proof of free space.
Unrecognized model output fails closed. Depth Anything V2 Small and FastDepth
adapters and a pretrained NoMaD CPU experiment are separate optional components.

`map_store.py` stores private SQLite directed landmarks, short taught edges,
unique bed-marker assignments, blocked edges and mission inspection history.
Shortest validated routes lead to the assigned bed's viewpoint; the next reachable
uninspected taught viewpoint is selected deterministically. Search stops when
viewpoints are exhausted. It never randomly explores unknown space. An obstacle
can block an edge and trigger a previously validated alternative; there is no
blind detour around an obstacle or unknown side clearance.

`mission.py` implements LOCALIZE → SEARCH/REPEAT → APPROACH → VERIFY →
AWAIT_CONFIRMATION, with BLOCKED/NOT_FOUND/STOPPED outcomes. Tag loss requires
relocalization and a taught search path. Unknown localization, unexpected
landmarks and segment timeout stop proposals. Arrival needs the assigned ID,
usable calibrated pose and at least five distinct, continuous observations over
one second. Wrong beds and semantic labels cannot authorize access. Patient or
caregiver identity verification and an actual lock are required by the access
gate. Its identity assertion is an internal integration contract, not a new
authentication system; no dispensing/unlock endpoint has been installed.

`safety.py` is independent of the planner and AI: stale/future/invalid camera,
range or localization evidence, missing supervisor heartbeat, people, insufficient
clearance, excessive speed and emergency stops latch a stop. Only explicit
operator reset clears it. A separate 50 Hz watchdog is provided for future motor
integration; it is not claimed as a deployed second hardware safety controller.
The existing Arduino retains its independent 400 ms motion watchdog. Navigation
does not yet have permission to send it commands. Front ultrasound cannot prove
the swept sides/rear of a turn clear, so turning requires separate validated
clearance evidence. Inferred monocular depth never certifies free space.

## Reproduce provisioning and offline benchmarks

Provisioning is the only network-enabled tool. Navigation and benchmark entry
points deny socket connections, require local artifacts and never upload images.
Keep the existing service's optional medication cloud integration separate from
the offline navigation process. Full offline medication scheduling/authentication
is not introduced by this change.

Use a separate Python 3.13 environment with system Picamera2/OpenCV access; do not
install packages into the working MediBox interpreter:

```sh
python3 -m venv --system-site-packages ~/medibox-bench/venv
~/medibox-bench/venv/bin/pip install torch==2.15.0+cpu torchvision==0.29.2+cpu --index-url https://download.pytorch.org/whl/cpu
~/medibox-bench/venv/bin/pip install -r autonomy/requirements-cpu.txt
~/medibox-bench/venv/bin/python -m autonomy.provision --root assets --yolo --nomad
```

`provision.py` pins official source revisions and records checkpoint SHA256s.
Build AprilTag locally (no root install):

```sh
venv/bin/cmake -S assets/apriltag -B assets/apriltag/build -DCMAKE_BUILD_TYPE=Release -DPython3_EXECUTABLE="$PWD/venv/bin/python"
venv/bin/cmake --build assets/apriltag/build -j2
```

With motor battery physically OFF, `capture.py` briefly pauses the service,
captures private stationary frames and restores it in `finally`. Run one model
benchmark process at a time, preserving normal service load. Initial exploratory
overlapping runs are excluded from the sequential results:

```sh
python3 -m autonomy.capture --output frames --motor-battery-off
PYTHONPATH=assets/apriltag/build venv/bin/python -m autonomy.benchmark --model apriltag --assets assets --frames frames --output reports/apriltag.json --motor-battery-off
venv/bin/python -m autonomy.benchmark --model yolo26n --assets assets --frames frames --output reports/yolo26n.json --motor-battery-off
venv/bin/python -m autonomy.benchmark --model depth-anything-v2-small --input-size 252 --assets assets --frames frames --output reports/depth.json --motor-battery-off
venv/bin/python -m autonomy.benchmark --model fastdepth --assets assets --frames frames --output reports/fastdepth.json --motor-battery-off
venv/bin/python -m autonomy.benchmark --model nomad --assets assets --frames frames --output reports/nomad.json --motor-battery-off
```

NoMaD uses the official checkpoint, four context images, one goal, eight samples
and ten diffusion steps. Its sampled proposals are discarded, never sent to
motors. It remains experimental, not a navigation dependency.

Depth accuracy is **unmeasured** on this environment. The FastDepth author's
checkpoint server timed out over both HTTP and HTTPS from the Pi, so there is no
valid FastDepth speed/accuracy comparison or winning depth model yet. Do not
replace a missing checkpoint with random weights or copy published Jetson
numbers. `depth_eval.py` requires aligned reference depths, separate scale-fit
calibration and held-out test frames, and reports AbsRel, RMSE, delta1 and valid
coverage on a shared crop. Relative Depth Anything predictions are not metres.

## Teach, observe and replay

Keep the motor battery OFF. Manually carry/position the robot to record clearly
distinct viewpoints; do not teach routes on a bench and call them floor-tested.
Edges are directed and excluded from planning until an operator validates them.

```sh
python3 -m autonomy.cli --map private/map.sqlite teach-node home private/home.png
python3 -m autonomy.cli --map private/map.sqlite teach-node bed1-view private/bed1-view.png
python3 -m autonomy.cli --map private/map.sqlite teach-edge home bed1-view 2 forward
python3 -m autonomy.cli --map private/map.sqlite assign-bed 'Bed 1' bed1-view 23 --size-m .12
```

These example node names and times are not a taught route. Use the actual
environment, measured marker and validated segment duration. Landmark matching
uses ORB, ratio testing, RANSAC, inlier coverage and ambiguity rejection. A
matching logo alone does not localize the robot. This conservative baseline must
be tested under changing lighting and repeated-looking beds before actuation.

`calibrate.py` accepts at least 12 diverse checkerboard views at the operating
resolution and fixed focus. Verify calibration on held-out views before use.
Print `../markers/calibration-board-20mm.svg` in landscape at 100% and verify its
20 mm squares with a ruler. Repeated identical views, insufficient coverage and
ill-conditioned focal estimates are rejected. The supplied board has 9×6 internal
corners; use `--square-m .02`.

The staged `install_observer.py --motor-battery-off` backs up private config and
controller sources, installs observation mode, and leaves firmware, calibration,
pairing code and medication credentials unchanged. The `autonomy_observation`
flag is its only intentional configuration change. Existing API driving controls
are disabled until observation mode is explicitly removed and the service
restarted; boot does not resume motion.

```sh
PYTHONPATH=assets/apriltag/build venv/bin/python -m autonomy.observe \
  --assets assets \
  --status ~/medibox/autonomy-runtime/status.json \
  --map ~/medibox/autonomy-runtime/map.sqlite --seconds 60 --motor-battery-off
```

The observer uses a bounded latest-frame handoff in private RAM-backed
`/dev/shm/medibox-UID/camera.packet` (not continuous SD-card image writes), keeps source capture timestamps
and publishes a local status file. Missing route/calibration remains SETUP_REQUIRED.
The authenticated `/api/navigation` endpoint returns status; missing/stale observer
status returns STOPPED. It does not expose camera images publicly.

## Required before supervised floor testing

1. Obtain/verify FastDepth weights and compare depth accuracy on held-out reference
   data; select a model only after the accuracy/latency tradeoff is measured.
2. Measure the printed Bed 1 marker, calibrate fixed-focus camera and verify pose
   scale, wrong-bed/duplicate-tag rejection and arrival continuity on the real robot.
3. Teach actual route/viewpoints; validate localization, clear swept turns,
   blocked-route waits, alternative routes and tag reacquisition in that environment.
4. Integrate one motor-command owner behind the independent safety policy and
   supervisor lease. Test inference stalls, sensor disconnects, stale frames,
   STOP races and Arduino watchdog with wheels lifted before low-speed floor work.
5. Integrate authenticated patient/caregiver confirmation and a physical lock
   before claiming medication access can be prevented. The current open tray
   cannot satisfy that requirement with software alone.

No autonomous floor driving, obstacle bypass or medication release is accepted by
the current tests. Keep medication out during research trials.

Sources: [AprilTag 3](https://github.com/AprilRobotics/apriltag),
[YOLO26 NCNN export](https://docs.ultralytics.com/integrations/ncnn/),
[Depth Anything V2](https://github.com/DepthAnything/Depth-Anything-V2),
[FastDepth](https://github.com/dwofk/fast-depth),
[NoMaD](https://github.com/robodhruv/visualnav-transformer).
