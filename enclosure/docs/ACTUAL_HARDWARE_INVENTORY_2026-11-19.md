# Adelonix MediBox — owner-confirmed inventory

Source: owner message in this chat, 19 November 2026. Availability is owner-reported. Dimensions, current ratings and mounting interfaces are not established by availability or by the two illustrative TT motor/wheel photos.

## Available

- Raspberry Pi 5, **16 GB RAM**, microSD card, Raspberry Pi Camera with ribbon cable.
- One breadboard is available, but the owner subsequently said **it will not be used**. Exclude it from the enclosure layout. One transistor, jumper/connecting wires and one USB data cable are available.
- Two yellow **6 V TT geared motors** intended for drive, and two TT-compatible rubber wheels.
- A third TT motor/wheel assembly whose motor is faulty. The owner subsequently confirmed that its wheel **spins freely by hand** with power disconnected. This is not a loaded rolling/steering test.
- One repaired four-wire load cell and one HX711. Capacity is estimated at **500 g–1 kg**, not confirmed.
- One **LCD1602** (subsequently confirmed), one buzzer, one push button, one red LED, one blue LED, one 1 kΩ resistor and two 220 Ω resistors. The push button is a **PCB tactile switch with its small black actuator**, like the owner's photo but **without the orange cap**. The owner cannot measure its body/board; exact dimensions remain unknown.
- Ultrasonic sensors; exact model and quantity are unconfirmed.
- Creality K1 Max (25EB), nominal **300 × 300 × 300 mm** build volume, white Creality Hyper PLA, soldering iron and multimeter/ohmmeter.

## Planned / not confirmed / missing

- Dual motor driver: TB6612FNG or suitable equivalent, planned for **20 November 2026** (the owner's “tomorrow”), not yet confirmed purchased.
- Separate 6 V motor battery supply sized for motor current, also planned for 20 November. Holder/pack dimensions and current capability are unknown.
- Original caster: **lost**. Do not include a caster as available equipment.
- Emergency motor-power cutoff: **still needed**. Its mechanical opening and electrical rating are not established.
- Pi cooler: not confirmed. Pi USB-C supply specifications are not confirmed. A 6 V motor supply is not a confirmed Pi power source.
- LCD1602 PCB/bezel/backpack, tactile-button body/board, camera model, motor body/shaft geometry, wheel diameter/width, repaired-cell size/end mounts and sensor dimensions remain unmeasured. Breadboard is excluded regardless of size.

## Current design requirements

Keep the **main base as one connected STL**. Use two powered side wheels and a **rear** support module for the freely turning third TT assembly. The rear module must be replaceable so a proper caster can be fitted later. No screws; use printed joints, removable printed keys and suitable adhesive.

Provide space for the Pi/cooling, motor driver, separate motor-battery compartment, front LCD1602, floating medication holder/load-cell fixture, camera/ribbon, ultrasonic sensors, LEDs, buzzer, confirmation button, and accessible power cutoff. Keep the outer cover removable for wiring/maintenance. No breadboard. Integrate the tactile-button glue seat into the cover; no separate cap or printed bracket.

The latest owner instruction is **base only, 260 × 210 mm (26 × 21 cm)**. The owner clarified that the existing TT wheels stay; the mounting/clearance spaces must become larger and adjustable. Pi locating tips are explicitly removed, keeping the ORIGINAL raised support. The owner rejected the added platform/legs/rectangular glue blocks; those are removed. The preceding 300 × 240 mm full enclosure and the earlier compact 180 × 140 mm set are history; their covers are not approved for the latest footprint. Bought hardware remains unmeasured. Wheels project beyond the body. The development target remains reminders, medicine-removal observations, patient confirmation, app connectivity and controlled movement; no firmware or operating verification is implied.

## Rear support limitation

A fixed-axis TT wheel is not a swivelling caster. Free rotation by hand is useful but does not establish low loaded drag, ability to turn, retention strength or stability. A third fixed wheel can resist the sideways motion required during differential-drive turns. Keep this an experimental temporary module; verify unloaded and loaded behaviour before powered testing, and retain the proper-caster replacement interface.

An example TT motor vendor lists a 70 × 22 × 18 mm body, illustrating why “TT” alone does not establish the owner's actual mounting dimensions. Such published examples are references, not a substitute for measuring these parts. [Adafruit TT example](https://www.adafruit.com/product/3777). A comparable differential-drive chassis uses a rear ball caster for its third support. [Pololu Romi overview](https://www.pololu.com/docs/0J68/1).
