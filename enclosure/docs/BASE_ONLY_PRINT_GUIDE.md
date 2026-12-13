# Current base only - 260 x 210 mm

Use only **Adelonix_BASE_ONLY_260x210.stl** for this revision. It is ONE connected base, printed in one go. Expected slicer dimensions: **210 x 260 x 67 mm**, at 100% scale. This replaces the previous base for the current task; old G-code does not update automatically.

## What changed

- Existing bought TT wheels are retained. Their nominal 65 mm diameter is not increased. All three base clearance cuts grow to 90 mm diameter and 38 mm width.
- Side motors sit on 30 x 86 mm open glue lands with an inner guide and distant end stops. Position each actual motor, fit its wheel and check free rotation before gluing. Nominal geometry was checked at +/-7.5 mm fore-aft and +/-1.5 mm lateral adjustment, using assumed 23 x 70 x 26 mm motors and 65 x 26 mm tyres. These limits are not measured-hardware guarantees; preserve shaft engagement and hub clearance.
- Battery bay grows to 124 x 90 mm inside. The 110 x 76 x 30 mm battery reference represents space, not a selected pack.
- Main electronics shelf grows to 170 x 170 mm. Driver and HX711 have broad glue lands and wiring slots.
- The ORIGINAL 96 x 68 mm raised Pi ring and four round standoffs are restored. ONLY their small locating tips are removed. The extra 120 x 90 platform, its four legs and rectangular glue blocks are gone. The Pi rests at the original Z=75 mm contact plane, 12 mm above the ring. Glue to the original flat round support tops after dry fitting, keeping adhesive off components, sockets and contacts. Do not fill the ventilation opening.
- The load-cell post socket and rear module receiver remain available. The previous rear TT carrier can be reused, shifted to the new rear position. The earlier long pin will protrude farther from this narrower chassis; dry-fit it before use. No new rear carrier, pin, lid or cover is exported here.

## Printing

Select your K1 Max, installed nozzle and Hyper PLA profile. Start with 0.20 mm layers, 4 wall loops and 20% Gyroid. Keep the supplied flat-bottom orientation. Enable Normal/Auto supports with On build plate only OFF: both raised platforms need removable supports starting on the model. Inspect access for support removal before printing.

A centred 210 x 260 mm base leaves nominal margins of 45 mm on the sides and 20 mm at the ends of a 300 x 300 mm plate. There is now room for a modest 5 mm brim if needed; do not change printer limits or scale the hardware. Slice anew and use the NEW time/filament estimate. Keep only this one base object on its plate.

The current job already sent to the printer will continue using its old G-code unless you cancel it yourself. This STL cannot change that job.

Closed-mesh, one-component, nominal hardware and adjustment checks are automated. Actual dimensions, glue bonds, printed tolerances, motor torque, rolling, cooling, strength and weighing remain untested. Existing upper covers do NOT match the new 260 x 210 mm footprint; they are outside this base-only revision.

The preceding 13-hour sliced file contains the removed Pi additions. Import the updated STL afresh and re-slice; revised printing time/filament must come from the slicer. No new estimate is asserted.
