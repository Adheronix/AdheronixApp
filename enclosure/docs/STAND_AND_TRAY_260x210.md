# Stand and medicine tray for the 26 x 21 cm base

Print only **01_LOADCELL_STAND.stl** and **02_MEDICINE_TRAY.stl**, one of each. There are no separate spacer blocks, under-cell support bar or printed metal sensor. The base already being printed is not modified.

## What each part does

- **Stand:** a hollow post with its base key and fixed-end mounting land built in. The key matches the existing rear-left socket at X=-30, Y=98 in the Blender assembly. Its foot rests on the base's local landing at Z=13. Nominal key clearance is 0.3 mm at the sides and bottom. The fixed-end contact plane is Z=94.8.
- **Tray:** 170 x 60 mm holder, with a small rear tail reaching the sensor's free end. Overall print footprint including tail is **170 x 90 mm**, height 9 mm. Its underside meets the top of the assumed cell at Z=107.5. The retaining rim is 6 mm above the tray floor. Use a bought removable medicine container inside the holder.

These are two separate prints because a rigid connection between the tray and stand/base would bypass the sensor. The real silver load cell joins them mechanically.

## Printing - different support setting from the base

Use the K1 Max / actual nozzle / white Hyper PLA profile, 100% scale, 0.20 mm layers, 4 wall loops and 20% Gyroid as starting settings. Keep the orientations supplied in the STLs:

- Stand is lying on its continuous closed face, hollow opening upward. Displayed size is **28 x 84.5 x 22 mm**. Do not stand it upright for slicing.
- Tray has its flat underside on the bed. Displayed size is **170 x 90 x 9 mm**.

These orientations are arranged for **supports OFF**. Inspect the sliced layers before printing; retain the supplied orientations. This setting applies to these two parts, not to the already sliced base, whose raised shelf needs support.

They fit together on one 300 x 300 mm plate. Start an empty plate and import them as **two separate objects**, not as one multi-part assembly: each STL is individually centred, so an assembled import could overlap them. Set **By layer** print sequence, then arrange. Suggested centres: tray X=175,Y=150, stand X=55,Y=150. The footprints have a 21 mm gap, leaving room for 5 mm brims if needed. The Blender file's second scene has this arrangement; the first scene shows assembly on the base. The native assembly contains reference hardware: use the two STLs for printing, not an export of every object in the assembly. Printing time and filament need an actual slice; no G-code is supplied.

## Assembly - no screws

1. Dry-fit the stand's clipped-corner key in the existing base socket. The hollow open side faces the rear. Seat the foot on the landing; then glue the foot after checking the fit. Keep glue from filling the socket before insertion. Printed tolerances may need light fitting; do not force the key.
2. Position the real load cell across the top, with only its **fixed end** on the stand's integral land. The modeled fixed-end contact is a 16 x 12.7 mm area. Glue only that end land, away from gauges, strain cutouts, wires and moving flexure regions. No bar or block goes under the sensing span/free end.
3. Position the tray forward over the electronics. Bond its tail underside only to the **free end** of the cell. Do not glue the tray to the stand, case or electronics. Keep the tray and any container clear of wires and nearby parts. The modeled Pi cooler has about 6.9 mm vertical clearance below the tray; actual cooler/wiring sizes remain unconfirmed.
4. Route the cell's wires down the fixed side with slack. Let the adhesive fully cure according to its instructions. With the robot stationary, tare the HX711 and check repeated added/removed weights. Adhesive joints, the repaired sensor and the printed stand need a bench test; CAD contact areas are not load ratings. No overload stop is included, as requested.

## Actual cell fit remains unmeasured

The sensor reference is **80 x 12.7 x 12.7 mm**, with fixed/free bond centres 60 mm apart. This is the prior layout assumption, not a measurement of your repaired sensor. Compare the real sensor with the mounting lands before bonding or printing the tray. If its length, section or fixed/free-end locations differ, adjust these two parts rather than forcing the sensor or adding support under its sensing span. Preview waist holes are illustrative; the silver beam is never exported as a print.

The two STLs passed independent closed-mesh, winding, positive-volume, one-component, bed-placement and size checks. The nominal assembled model clears the saved base and its hardware envelopes; the key's insertion path was checked. The base STL/native hashes are unchanged. Actual print tolerances, cell fit, weighing, glue strength and movement are untested.
