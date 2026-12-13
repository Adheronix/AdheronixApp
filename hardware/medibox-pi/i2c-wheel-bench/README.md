# PC wheel bench for the photographed I2C shield

13 December 2026. The new owner photos (`IMG_0029.jpg` and `IMG_0030.jpg`) identify a board marked **Adafruit Motor Shield v3**, with **PCA9685PW** and **TB6612** devices. This supersedes the earlier V1 L293D/74HC595 identification. The V1 pin-driving sketch elsewhere in this repository cannot control this board. A serial `OK forward` from that sketch did not establish any signal reaching the shield's motor outputs.

The owner's current battery pack contains **five 1.2 V rechargeable AA cells**, minimum 2450 mAh: **6 V nominal**, replacing the earlier six-cell report. Capacity does not establish the actual voltage or current available under load. Motor battery voltage under load has not been measured.

## Wiring and verified setup

- Uno R3 connected directly to the PC over USB. Pi is out of the wheel test.
- Shield seated on the Uno; wheel pairs remain on M1–M4. Centre GND terminals are not motor outputs.
- Battery supply stays on the shield's separate motor-power `+`/`−` terminals.
- The photograph showed the black **VIN Jumper** installed. The owner subsequently confirmed removing it with both supplies disconnected and reconnecting **USB only**, with motor battery disconnected. Keep that jumper removed for USB logic power plus a separate motor supply.
- No new Arduino peripheral wiring, power-pin wiring or soldering is included.

## Firmware and PC use

`wheel_bench.ino` uses the official **Adafruit Motor Shield V2 Library 1.1.4**, which uses the matching PCA9685/TB6612 architecture. It requires **Adafruit BusIO 1.17.4**. The shield must acknowledge I2C address `0x60`. The PCA9685 can also acknowledge its `0x70` all-call address; that does not establish a second shield.

Boot, unknown commands and STOP leave commanded outputs released. There is no automatic movement sequence. A `PULSE` command selects only one motor, limits speed to ±160/255 and duration to 50–500 ms, then stops from the Arduino's own timer. The PC client checks the new firmware identity and stopped state before any pulse; it also sends STOP when exiting. A damaged or disconnected I2C bus can prevent a software stop reaching the shield, so keep the motor battery switch accessible and the wheels supported clear during bench testing.

Probe without movement:

```bash
python3 pc_test.py
```

One lifted-wheel test, after the motor supply and Power LED have been checked:

```bash
python3 pc_test.py --motor 1 --speed 140 --milliseconds 400 --wheels-raised
```

Use motor numbers 1–4 separately and report which physical wheel moves and its direction. Nothing in this program measures wheel rotation, motor current, or supply voltage. The Pi's existing `medibox.py` expects the old firmware protocol; this bench is deliberately separate and has **not** been deployed back to the Pi.

## Build and recovery

The owner's installed toolchain is Arduino AVR core 1.8.8 and avr-gcc 7.3.0. Place the two official libraries in the ignored `.deps` directory, then run `python3 build.py`. The compiled image and objects stay in ignored `build/`. Alternatively, open the sketch with Arduino IDE, select Uno, and install the two libraries.

Library revisions used for the verified build:

- Motor Shield V2: `2f5e7720ade0cfe4d5afa3c99ff6b01b2c1928c3`.
- BusIO: `3b8364267c3ee6e16bad91bc2101aefbd5b5915f`.

Before upload, full Uno flash (32768 bytes) and EEPROM (1024 bytes) were read and SHA-256 recorded in a private backup outside this source tree. The bench upload used no fuse operations or EEPROM writes and avrdude verified all 12282 programmed flash bytes. Do not add backups, generated images or device credentials to source control.

## Validation and remaining acceptance

- Compiled for ATmega328P: program 12282 bytes, static data 609 bytes.
- Live USB probe identified `MEDIBOX_I2C_WHEEL_BENCH_V1`, `SHIELD READY` at `0x60`, and stopped motor/speed zero. Scan acknowledged `0x60` and `0x70`.
- With the motor battery disconnected, a 100 ms M1 output test returned `OK pulse M1`, `OK auto-stop`, then motor/speed zero. This validates normal timer/serial operation, not physical rotation.
- With the motor battery reconnected and the shield Power LED lit, M1 was pulsed at 140/255 for 400 ms and the owner reported movement. M2, M3 and M4 were then pulsed individually at the same settings; the owner confirmed **all four wheels turned**. Each test acknowledged the pulse, automatic stop and motor/speed zero. These were lifted-wheel PC bench tests; loaded driving, direction/polarity mapping and supply voltage under load remain unverified.
- Previous V1 pulses were acknowledged but produced **no observed wheel movement**. Matching the firmware to the PCA9685/TB6612 shield resolved the demonstrated bench failure. Do not revert to the V1 sketch for this board.

References: [Adafruit split-supply instructions](https://learn.adafruit.com/adafruit-motor-shield-v2-for-arduino/powering-motors), [official driver](https://github.com/adafruit/Adafruit_Motor_Shield_V2_Library).
