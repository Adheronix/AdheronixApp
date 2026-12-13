# MediBox Pi, Arduino and iPhone control

Current hardware, verified 13 December 2026: Raspberry Pi 5, Camera Module 3,
USB Uno R3 and the photographed **PCA9685/TB6612 I2C shield marked v3**, address
`0x60`. It uses Adafruit’s Motor Shield V2 library, not the legacy AFMotor/V1
GPIO driver. The older `motor_controller/` source is historical; do not flash it.
The pack has **five 1.2 V NiMH AA cells**, nominal 6 V. Keep the shield VIN jumper
removed when using USB logic power and a separate motor battery.

## iPhone connection

Open the SDK 58 Expo app on the same Wi-Fi as the Pi. In Box, tap **Find nearby
boxes**, select your MediBox and enter its existing private pairing code. Allow
Expo Go local network access in iOS Settings when requested. If discovery misses
the box, enter its current private address (currently `192.168.0.3`) or
`adelonix.local`. Discovery probes the phone’s /24 subnet with ten concurrent
workers and also tries the saved endpoint. A manual address handles other subnet
layouts. Wi-Fi client isolation prevents direct access and must be disabled on
the presentation network.

Local pairing is independent of the medication cloud API: no cloud JWT or device
API key is sent to the robot. The Pi returns a private bearer session for native
clients; the app saves it per signed-in patient using SecureStore. Public discovery
contains only box identity and capabilities. The existing browser control page
remains at `http://<pi>:8080`, using an HttpOnly SameSite cookie. Re-pairing revokes
the prior session and stops motion. Pairing codes and cloud configuration stay on
the Pi. Use a trusted LAN; local HTTP is unencrypted. Do not expose port 8080 online.

## Wheel mapping and driving

All four motors turned in the separate 140/255, 400 ms bench test. Port positions
and polarity must be recorded on each new build before normal driving is enabled. Support the
robot securely with every wheel clear; run on the Pi:

```sh
python3 ~/medibox/wheel_map.py
```

The interactive tool stops the service, verifies the I2C firmware identity, pulses
each port separately for 180 ms. With the sensor facing you, choose a numbered
wheel from your viewpoint, then T/A for top tread moving toward/away from you.
Enter repeats a pulse; blank or invalid responses never save a guessed direction. It saves `motor_order` (FL, RL, FR, RR),
`motor_signs`, and `wheel_map_verified`, retaining a private configuration backup.
It restarts the service stopped. Confirm all arrow directions and STOP with wheels
lifted before a supervised floor test. Direction/polarity is a physical check;
serial acknowledgement alone does not verify it.

In the app, enable driving and hold an arrow; release or STOP stops motion.
Every gesture has a new motion nonce. STOP invalidates it, so delayed move requests
cannot restart a stopped gesture. Leaving the screen or backgrounding the app also
sends STOP. The host movement lease is 550 ms; the Arduino independently releases
outputs after 400 ms without a DRIVE renewal. No motor runs on boot. Arduino values
are commanded output, not measured wheel rotation or battery voltage. The Pi
configuration limits drive power to 140; the firmware hard ceiling is 160.

## Visual tag following

Tap **Follow a tag** to display ArUco dictionary `DICT_4X4_50`, tag ID 23 by default.
The Pi generates the cell grid, so the app and detector use the same marker. Keep
the complete black square and white margin visible. A screenshot can be printed
for a wall target; a stationary wall tag is a test target, not a person to follow.

On a clear level floor, face the tag toward the camera at the desired following
distance with the complete code visible, then tap Follow. Exact centring is not
required: the box first turns in place toward an off-centre code, then advances
once aligned and farther than the saved gap. The first start captures its apparent
image size; later starts keep that saved reference until a new pairing or restart.
Use **Reset stopping distance** to select a new gap. Walk away slowly with the screen facing the robot. The robot turns
toward the visible tag and moves forward while the tag appears smaller than the
captured size. It stops when that size is reached. This is relative image size,
**not a calibrated distance in metres**; changing print/display size requires a
new stopping-distance reference. It never reverses automatically or searches blindly.

For a stationary wall print, place the stopped robot at the desired gap and tap
**Set stopping distance**. Move the stopped robot farther back, keep the code in
view, then tap Follow. It approaches the wall until the saved apparent size is
reached. Saving this reference stops/disarms motion and requires a visible, fresh
tag and valid front clearance; it cannot bypass the heartbeat or obstacle gates.

The controller stops and disarms if the tag is lost, camera observations are stale,
the target is too small/large, a front obstacle is below 35 cm, ultrasound is missing
or older than 350 ms, or app heartbeats stop for 600 ms. A new start is required
after these conditions. The first authenticated heartbeat must confirm a start
before any follow motion can occur. This prevents a delayed start request alone
from moving the robot. The front sensor does not cover the sides, rear, stairs,
or table edges. Follow testing belongs on a clear floor after lifted-wheel checks.
This camera mode requires line of sight; it is not radio/radar tracking.

## Pi deployment and firmware

Dependencies: `python3-serial`, `python3-gpiozero`, `python3-lgpio`, `python3-smbus`,
`python3-picamera2`, and `python3-opencv` with `cv2.aruco`. Camera Module 3 uses
continuous autofocus and a 1280 × 720, 15 fps tracking stream. The phone tag
scales to the available screen width, with a white margin. Set `camera_rotation` to
`180` when the camera view is upside down on an upright robot (otherwise `0`).
The Pi applies this rotation before detection so steering follows the corrected
left/right image coordinates. The owner’s current mount requires `180`; an actual
upright capture was verified after deployment. The service is the existing user unit `medibox`, not root.

Build the production I2C sketch with `python3 build_firmware.py --deps <libraries>`.
The builder uses the installed Arduino AVR toolchain and the official Adafruit
Motor Shield V2 1.1.4 and BusIO 1.17.4 libraries. See the bench README for dependency
locations. Generated `build/` output and downloaded `.deps/` remain ignored.

Stage `medibox.py`, `tag_follow.py`, `distance_filter.py`, `phone.html`,
`wheel_map.py`, `test_medibox.py`,
`install_update.py` and the built `motor_controller_i2c.hex` in a separate directory
on the Pi. With motor power off, run `python3 install_update.py --motor-power-off`.
It stops the service, backs up existing files and reads the complete Uno flash and
EEPROM, checks their sizes, then uploads and verifies the I2C firmware. It does not
write EEPROM/fuses. It preserves pairing, cloud credentials and scale calibration,
sets a 90 starting power and at most 140 ceiling, and leaves wheel mapping false
until physically recorded. Backups are private under `~/medibox-backups/`.
If backup/upload fails, the service remains stopped for recovery.

## Peripheral wiring and existing medication behavior

Preserve the tested Pi wiring: HX711 DT GPIO5/SCK GPIO6 (3.3 V), button GPIO22,
LED GPIO17, active-low 3.3 V PNP buzzer GPIO18, HC-SR04 TRIG GPIO23/protected ECHO
GPIO24, LCD SDA GPIO2/SCL GPIO3, address `0x27`. A direct 5 V Echo signal must not
reach Pi GPIO. No Pi peripheral is reassigned to the covered Uno headers.

Distance validity is tracked from each actual sensor reading, including no-echo;
it does not refresh the timestamp from gpiozero’s cached moving average. A median
of up to five real echoes within 400 ms suppresses isolated farther jumps.
Three samples warm up a clear-range estimate. Any valid reading below35cm
bypasses that warmup and affects the output immediately, so filtering cannot
hide a close obstacle. Failed echoes do not refresh timestamps; the last valid
measurement expires after350ms. `distanceCm` is the filtered display value and
`distanceRawCm` exposes the latest raw reading for paired diagnostics. Safety
comparisons retain full precision before display rounding. The
initial no-echo condition was traced alongside a 3.3 V sensor supply and a
physical-pin/GPIO numbering mismatch. The owner reports two 10 kΩ divider
resistors and the corrected signal wiring; VCC/GND now measures approximately
5 V. Twenty live samples returned 35.5–52.8 cm. These establish real echoes;
close-obstacle stopping and floor behavior still need operator acceptance.

Existing signed HX711 calibration, cloud weight upload, schedule fetch and patient
dose confirmation behavior are preserved. No invented weight is uploaded, and no
unverified tablet/removal inference is added. LCD, buzzer, load-cell calibration,
battery voltage under load and floor behavior need their own physical acceptance.

## Validation

Run `python3 -m unittest -v test_medibox.py` (temporary local HTTP port required).
The 39 tests cover local pairing/revocation, request origins, nonce replay, motor
identity, speed ceiling, watchdog expiry, scale calibration, visual steering,
missing/stale sensors, tag loss, unconfirmed follow starts, unmapped wheels,
range smoothing/warmup/expiry, immediate near-obstacle handling, and off-centre
start alignment before forward motion.
All 39 tests also passed on the physical Pi after the wall-reference update.
The SDK 58 mobile bundle, TypeScript, ESLint and native protocol tests also pass.

After the stability update, a ten-second probe received120 valid samples and
no missing values: raw93.2–94.6cm, filtered93.3–94.2cm (filtered standard
deviation0.27cm). The target position differed from an earlier noisy recording;
these live runs are not a controlled before/after accuracy comparison. Replaying
the SAME earlier samples reduced standard deviation from12.36 to9.28cm while
preserving their extrema, including conservative close readings. Actual target
distance and physical stop behavior remain operator checks.

Deployed 13 December: Uno flash verified (12,684 bytes), Pi service active, motor
ready/stopped/unarmed, camera ready, phone cell grid decoded back to marker 23,
and unmapped-wheel driving rejected. The owner subsequently completed the lifted-wheel
map: logical FL/RL/FR/RR uses ports `[4, 3, 2, 1]`, with all four signs `-1`.
The service loaded the verified map and STOP rejected a stale drive nonce. The owner
confirmed real iPhone pairing, all four wheels forward using the app, and stopping
on arrow release. The owner also confirmed that the app displays the code and reports “Camera sees
the tag”. The ultrasonic supply is now owner-confirmed near 5 V and the
controller receives real, changing distance samples around 35–53 cm. It reports
following available while stopped/unarmed. The owner subsequently confirmed the lifted-wheel Follow test starts and stops
correctly when the code is hidden, without the former centering error. Physical
turning direction and floor following remain operator
acceptance checks. Service restarts
require reconnecting with
the same private code; motion is never restored automatically.

The owner also verified, with wheels lifted, that a book below the camera at
20–25 cm stops the wheels while the tag stays visible. Offline autonomous delivery
development and its remaining acceptance gates are documented in
[autonomy/README.md](autonomy/README.md). That separate research runtime has no
motor or medication-lock interface; it does not replace the working service.

References: [Adafruit split power](https://learn.adafruit.com/adafruit-motor-shield-v2-for-arduino/powering-motors),
[OpenCV ArUco](https://docs.opencv.org/4.x/d5/dae/tutorial_aruco_detection.html),
[Picamera2 manual](https://datasheets.raspberrypi.com/camera/picamera2-manual.pdf).
