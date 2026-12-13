# Adelonix - current 300 x 240 mm set

This replaces the compact 180 x 140 mm design. Import the NEW files at 100%, in millimetres. Do not reuse old G-code or scale the old assembly. The base is ONE connected STL, 240 x 300 x 70.8 mm; the complete assembled model reaches about 149 mm above the ground. Bought wheels project outside the body.

## Seven functional parts

1. **01_BASE.stl** - one print, floor down. Roomier side TT motor glue cradles (27 x 76 mm interiors), a 104 x 74 mm motor-battery well, central 150 x 150 mm electronics shelf, Pi 5 support, cable combs and cover pegs are integrated. Motors sit beside the shelf rather than underneath it. The large floor is 3.2 mm thick with a locally thickened load-cell post landing. Open floor areas accept glued components.
2. **02_LOADCELL_POST.stl** - hollow keyed post. Seat at X=-30, Y=118 on the integral base landing; glue after dry fitting. Print lying on its closed face as supplied. Interface and height are unchanged.
3. **03_MEDICINE_TRAY.stl** - widened to 170 x 60 mm, with the existing direct tail attachment to the sensor free end. Overall print footprint including tail: 170 x 90 mm. Print flat. Use a removable bought medication container.
4. **04_BODY_COVER.stl** - matching 240 x 300 mm lift-off hood, 112 mm print height. Same actual LCD1602/camera/button interface dimensions, repositioned for the larger body. Red/blue LEDs on front; small black uncapped tactile switch in right-side finger well above the drive wheel. Buzzer left, cooling vents right. Print bottom down with local supports as required. Leave removable.
5. **05_TOP_LID.stl** - matching wider medicine-access lid, 186 x 83 x 5 mm. Supplied outside face DOWN, skirt upward. No added hinges or handle pieces.
6. **06_REAR_WHEEL_MOUNT.stl** - same replaceable TT-wheel carrier, located farther back in the enlarged base. Fit and glue only the stationary motor housing. Check support under its overhangs.
7. **07_REAR_PIN.stl** - NEW longer retaining pin, 82.8 x 7 x 2.8 mm, reaching the side of the wider case. Supplied FLAT on its D-section underside, not upright. Insert from the right behind the carrier tongue. Keep removable. The old short pin does not reach the new outer wall.

## Exact 300 mm length - check before sending to printer

The K1 Max nominal bed is 300 x 300 mm. The base and hood each use the entire 300 mm length, leaving ZERO nominal end margin. They are not toolpath-approved until checked in YOUR slicer/printer profile.

- Use the correct K1 Max / actual nozzle / Hyper PLA / installed bed profile. Use one filament, not a mixed-filament tower layout.
- Import the new base alone, keep 100% scale, centre it on the plate and leave it aligned with the plate axes. Expected displayed size: 240 x 300 x 70.8 mm. Centred bounding box: X=30..270 mm, Y=0..300 mm.
- Set outer brim to NONE, skirt loops to 0 and raft layers to 0. A surrounding brim/skirt/raft will exceed the bed ends. Do not enlarge the machine limits or bypass an out-of-bounds warning to force printing.
- Start with 0.20 mm layers, 4 wall loops and 20% Gyroid. Keep the calibrated filament profile for temperatures/speeds.
- Enable Normal/Auto supports with On build plate only OFF. The integrated raised shelf needs removable support starting on the model. Keep support geometry inside the build area and verify access for removal.
- Slice again. Inspect first-layer boundaries, supports, purge/calibration paths and all warnings. Printer-side start routines may not be fully represented in model preview. Use the machine's normal verified profile; this kit supplies no altered start G-code.
- If the real profile rejects a 300 mm object, stop and revise the geometry to provide margin; do not scale all hardware mounts or override the profile. Nothing has been silently shortened here.
- The previous 6 h 46 min / 251 g estimate was for the small base and no longer applies. Read the new estimate and check enough filament remains.

## Glue, load cell and unmeasured hardware

Keep the silver sensor's sensing span/free end suspended. Only its fixed end rests on the post; only the free end carries the tray. There is no white bar underneath and no separate spacer blocks. Keep glue off gauges, moving parts and contacts. The closed lid now leaves about 36.5 mm above the tray floor. Verify the repaired cell's bond, repeatability and weight response before relying on it.

Pi board outline, 58 x 49 mm hole spacing and 2.3 mm locating pins were kept at actual interface size, not enlarged with the body. The LCD1602 opening remains 65.5 x 17 mm (rear bezel clearance 75 x 28 mm). The tactile-button finger well remains 16.5 x 16.5 mm; position the real fixed housing/PCB by hand and check the small black actuator moves freely before gluing. No orange cap or separate printed button.

The motor, wheel, cell, LCD variant, camera, button, cooler, driver and battery dimensions remain unmeasured. The 95 x 65 x 30 mm battery proxy represents reserved space, not a selected battery. No breadboard is used. The third TT wheel is temporary: free hand rotation does not prove low loaded drag or turning. A fixed rear wheel can scrub during turns.

All seven exported parts must pass closed-mesh, consistent-winding, positive-volume, one-component and NOMINAL 300 mm build-size checks before packaging. Nominal hardware-envelope checks do not verify physical fit, printed tolerances, adhesion, cooling, strength, weighing or movement.

Official K1 Max machine profile (300 mm nominal area): https://github.com/CrealityOfficial/CrealityPrint/blob/master/resources/profiles/Creality/machine/Creality%20K1%20Max%200.4%20nozzle.json
