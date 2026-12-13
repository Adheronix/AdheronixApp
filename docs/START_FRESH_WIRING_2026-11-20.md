# Adelonix — fresh breadboard wiring plan

**WITHDRAWN — historical proposal only.** The owner's later instruction on 20 November requires all new peripheral connections on the Raspberry Pi and breadboard, with no Arduino connections. Do not follow the mixed-board instructions below. See HARDWARE_CONNECTION_RECORD_2026-11-20.md for the current constraint and unresolved Pi voltage-interface requirements. In particular, do not transfer any 5 V signal or the proposed 5 V PNP base drive directly onto Pi GPIO.

20 November 2026. The owner explicitly requested starting afresh and including the breadboard. This supersedes earlier proposed additions; it is a wiring plan, not a report of completed assembly or testing.

## Architecture and evidence

Pi 5 remains the controller: camera, HX711, button and LED channels connect to Pi. The Arduino communicates with Pi over USB and handles four motors, LCD, ultrasonic sensor and buzzer. Using Arduino's 5 V connections for the LCD and HC-SR04 avoids the missing I²C converter and Echo-divider resistors.

Reinspection of `/tmp/codex-clipboard-40663cb7-b285-416e-8be6-c45f8e2cc44a.png` and `/tmp/codex-clipboard-3116d541-0d8a-41e1-9f96-42c5550057c3.png` shows a V1-style L293D motor shield with through-hole drivers and 74HC595, rather than the previously assumed V2 shield. Manufacturer identity/chip markings should be checked against the board. Its analog breakout pads remain available despite the shield covering Arduino headers. Earlier suggested Arduino D6/D7 ultrasonic connections conflict with this shield and must not be used.

The latest photo `/tmp/codex-clipboard-7e6754b2-5ee3-4797-9de3-ea9d514ceea9.png` appears to show a 2N3906 PNP transistor, a four-leg tactile switch, and a KY-012-style active buzzer. Pinout guidance below is conditional on the identified part/package and module traces; the buzzer underside is not shown. No motor battery voltage or motor-current measurements have been established.

## 1. Power off and prepare

Shut down Pi, unplug USB-C and Arduino USB, disconnect motor batteries and any other supplies before wiring. Keep motor batteries disconnected during logic tests. Remove shield from Arduino before soldering; reinstall it with headers aligned after inspection.

All Pi pin numbers below are physical header positions. Arduino names A0–A5 refer to printed Arduino/shield labels. On a typical breadboard, a–e of one numbered row connect together, and f–j of that row connect together separately. The centre gap separates these groups. Long power rails are separate from these groups and may be split halfway; check continuity before bridging same-voltage segments. Never join 3.3 V and 5 V rails.

## 2. Breadboard supply rails

- Pi physical pin 1 → rail labeled 3.3 V.
- Pi physical pin 6 → rail labeled GND.
- Arduino/shield regulated 5V → a separate rail labeled 5 V.
- Arduino/shield GND → the GND rail.

HX711 and other components draw power from these rails; no Pi header pin needs two jumper connectors. If two ground rails are used, join them. Do not join the two positive rails. Do not connect Pi 5 V to the Arduino-fed 5 V rail. Do not use Arduino VIN, EXT_PWR or a motor output as the regulated 5 V rail.

Use securely soldered wires or fitted headers at the shield's labeled signal/power pads. Empty prototyping holes are not necessarily connected to any Arduino signal or supply. Loose wires pushed into solder holes are not reliable connections.

## 3. HX711 and load cell

- HX711 VCC → 3.3 V rail.
- HX711 GND → GND rail.
- HX711 DT/DOUT → Pi physical pin 29, BCM GPIO5.
- HX711 SCK/CLK → Pi physical pin 31, BCM GPIO6.
- Load-cell red → HX711 E+.
- Load-cell black → HX711 E−.
- Load-cell green → HX711 A+.
- Load-cell white → HX711 A−.

Load-cell colors preserve the owner's functioning repaired-cell assignment, not a universal color code. Insulate repaired joints individually. Final mounting requires a new tare/calibration; earlier reference unit −131 and zero offset −424261 are historical, not guaranteed after remounting.

## 4. Camera

Camera ribbon → Pi CAM/DISP connector as previously tested. Keep ribbon changes unpowered; do not force or fold the ribbon sharply. No breadboard connection is required.

## 5. Pushbutton

Place the tactile switch across the breadboard centre gap, oriented so it does not short the two switching contacts through the breadboard. On an unpowered continuity test, find two legs that are disconnected released and connected pressed; do not select two permanently connected legs.

- One switching contact → Pi physical pin 15, BCM GPIO22.
- Other switching contact → GND rail.

Enable the internal pull-up in software, e.g. gpiozero Button(22, pull_up=True, bounce_time=0.05). Do not connect the button to 5 V. Each leg must sit in an appropriate separate electrical group.

## 6. Two-channel LED module

For the KY-011-style common-cathode module photographed earlier (confirm the shared ground trace):

- Module − → GND rail.
- Pi physical pin 11, GPIO17 → first 220 Ω resistor → module S.
- Pi physical pin 13, GPIO27 → second 220 Ω resistor → module middle pin.

The two control channels may provide colors other than the originally requested red/blue. Determine colors during testing. The middle module pin is not assumed to be a power pin. Each resistor goes between separate breadboard electrical groups so it is not bypassed.

## 7. Arduino USB and shield access

Pi USB port → Arduino USB socket using the data cable. This supplies Arduino logic power and carries commands/readings; firmware and Pi software must implement that protocol. No direct Pi GPIO ↔ Arduino signal wiring is used.

For the V1-style shield shown, A0–A5 are available. Obtain signals at their correctly labeled breakout pads; verify the board labels/continuity rather than guessing grid positions. Do not reuse the motor-control pins D3, D4, D5, D6, D7, D8, D11 or D12. Leave D0/D1 for serial communication.

## 8. LCD1602 I²C backpack

- LCD GND → GND rail.
- LCD VCC → Arduino-fed 5 V rail (module must be a 5 V-compatible LCD/backpack).
- LCD SDA → Arduino A4.
- LCD SCL → Arduino A5.

No LCD wire connects to Pi SDA/SCL in this plan. Pi physical pins 3 and 5 are unused. This replaces the earlier 3.3 V LCD experiment and the proposed Pi I²C level converter. Adjust the contrast screw during the LCD text test; firmware is still required.

## 9. HC-SR04 ultrasonic sensor

- VCC → 5 V rail.
- GND → GND rail.
- TRIG → Arduino A0, configured as a digital output.
- ECHO → Arduino A1, configured as a digital input.

These connections assume the confirmed standard HC-SR04 and a 5 V Uno-style Arduino. Echo connects only to Arduino, so no Pi Echo divider is needed. Pi physical pins 16 and 18 are unused. Keep both transducers clear of the enclosure.

## 10. Buzzer and 2N3906 PNP transistor

For the photographed KY-012-style active buzzer, first confirm unpowered that S connects to the buzzer positive terminal, − to its negative terminal, and the centre header is unused. If traces differ, stop this portion and inspect the underside rather than applying the assumed layout. A different inductive/unprotected buzzer circuit may require protection not present in the inventory.

For an onsemi-compatible straight-lead 2N3906 TO-92, flat printed face toward the viewer and legs down, left → emitter, middle → base, right → collector. Verify the exact maker/package before applying power; do not generalize this orientation to other transistors.

- Emitter → 5 V rail.
- Base → 1 kΩ resistor → Arduino A2, configured as a digital output.
- Collector → buzzer S.
- Buzzer − → GND rail.
- Buzzer centre header → unconnected for the confirmed simple KY-012 layout.

Put the transistor's three legs into three electrically separate breadboard groups. Arduino A2 LOW turns the PNP on; HIGH turns it off. Initialize the output latch HIGH before setting A2 OUTPUT. With no base-to-emitter pull-up available, reset-state silence is not guaranteed. Do not connect this 5 V PNP base circuit to a Pi GPIO. Pi physical pin 12 is unused in this plan.

## 11. Four wheel motors and motor power

View left/right relative to the robot's forward direction:

- M1 output pair → front-left motor's two wires.
- M2 output pair → rear-left motor's two wires.
- M3 output pair → front-right motor's two wires.
- M4 output pair → rear-right motor's two wires.

Use printed output labels; the middle GND terminal in a five-position block is not either side of a motor output. Remove the shield's motor-power linking jumper for USB Arduino power plus separate motor supply. Do not confuse that jumper with ICSP or servo headers.

After supply voltage/polarity and motor starting/stall-current suitability are verified, motor battery positive goes to EXT_PWR + and battery negative to EXT_PWR −/GND. Keep disconnected until those checks; standard L293D shield channels are about 0.6 A continuous, 1.2 A peak, unlike the earlier quoted V2 ratings. No motor current passes through breadboard or Pi. Do not connect motor batteries to Pi power or the breadboard 5 V rail. The supply needs an accessible cutoff before floor testing.

## 12. Test order and remaining limits

With motor supply disconnected, verify rails and connections; test HX711, button and LEDs, then Arduino LCD, distance and buzzer. Power down between wiring changes. The guide does not supply or verify the combined firmware/USB protocol. Motor firmware must default to stopped and stop when commands are lost before powered-wheel tests. Test wheels lifted first after motor supply/current suitability is established.

Still to verify: exact Arduino/shield markings, solder-pad identification, transistor maker/pinout, buzzer underside/module circuit, LED shared connection, supply voltage/polarity, motor-current compatibility, installed wiring and integrated software. Availability and photo resemblance are not electrical certification.

## Primary references

- Raspberry Pi GPIO: https://www.raspberrypi.com/documentation/computers/raspberry-pi.html#gpio
- V1 shield pin allocation: https://learn.adafruit.com/adafruit-motor-shield?view=all
- V1 split power: https://learn.adafruit.com/adafruit-motor-shield/power-requirements
- V1 L293D ratings: https://www.adafruit.com/product/81
- Arduino Uno pinout: https://docs.arduino.cc/resources/pinouts/A000066-full-pinout.pdf
- 2N3906 manufacturer datasheet: https://www.onsemi.com/pdf/datasheet/2n3906-d.pdf
- KY-012 active buzzer: https://www.sensorkit.joy-it.net/en/sensors/ky-012
- HC-SR04 level compatibility: https://learn.adafruit.com/distance-measurement-ultrasound-hcsr04?view=all
