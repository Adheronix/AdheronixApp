# Adelonix MediBox A0 — print and assembly

**ARCHIVED A0 instructions. The owner requested a single-piece base, replacing the split base, separate risers and separate electronics deck below. Use [the A1 single-piece instructions](PRINT_ONE_PIECE_BASE_A1.md) and A1 files for the current design. Do not mix A0 and A1 shells/bases.**

18 November 2026. Designed for the owner's **K1 Max / white Hyper PLA / Raspberry Pi 5 / moving box** request. All fastening is printed joints, glue or printed retaining collars; there are no screws, threaded inserts or required magnets.

## Read before printing

This is a complete **prototype enclosure model**, not a measured-fit production design. The printer, filament and Pi 5 are confirmed; the drive motors, wheels, caster, battery, screen, sensor board, load cell, cooler and bought medication containers are not measured. Print the small coupons and actual motor/battery retainers before spending material on the complete body. Do not scale all STL parts to make one component fit: that changes every joint.

The geometry is ready to import into a slicer. Generic 3MF files contain arranged parts and quantities, **not a Creality printer profile or G-code**. No printer was connected, no print job was sent, and print time/filament use have not been estimated by a slicer. Check the toolpath preview for each plate before printing.

The reference images guided the shape, tilted front, side wheels, top access and front sensor placement. Their approximate dimensions are not component specifications. The old planning notes' screws and stationary layout are superseded by the owner's current request.

## Files and print order

1. Open `3mf/00_FIT_TEST_plate_01.3mf`. Dry-fit its bow-tie joint and 6 mm shell peg/socket. This plate also contains one E14 hinge pin for the hinge-bore coupon, including in the base-only kit. Small Pi keepers and hinge pins can be reprinted if lost.
2. In the base kit, begin with the plates containing **B01_base_front** and **B02_base_rear**. Each half is **240 × 149.9 × 31 mm**. Both lie flat, clear of the K1 Max's bed edges. They make one 240 × 300 mm floor assembly with a nominal 0.2 mm centre seam.
3. Print four B05 keys and two B06 underplates, four B07 motor bridges, two B08 battery bridges, and one B09 caster flange keeper. Dry-fit those parts against the actual purchased hardware before gluing the base.
4. Print four B10 risers, the two B11 deck halves, two B12 deck keys, one B14 Pi carrier and four B15 Pi keepers. B13 cable combs are optional for the first rolling demo.
5. With the rolling base working, print E01–E04 shell quadrants, glue bridges E05/E05b/E06/E07, the measured display adapter and rails, then E12/E12b/E12c/E13/E14 lid parts.
6. Print E15 carrier and E16–E18 experimental load-cell fixture only after checking the actual cell and its permitted mounting method. E19 wordmark badge is optional. **E08b blank display adapter is an alternative to E08**, not another layer on the screen.

Individual STLs contain one piece. The generated `PARTS_AND_QUANTITIES.md` lists required counts. The 3MF plates already contain the repeated quantities. Do not import the same STL again on top of a kit plate.

## K1 Max and Hyper PLA starting setup

Select the **K1 Max** printer and **Hyper PLA** filament in Creality Print. Confirm the installed nozzle; the starting geometry assumes a normal **0.4 mm nozzle**. Use the current machine/filament profile for flow, cooling, acceleration and temperature rather than importing settings for another printer.

- Start at **0.20 mm layers**. For small locating pins and keepers, 0.16 mm layers may improve fit.
- Base, motor bridges and caster keeper: **5 walls**, **6 top/bottom layers**, **25–30% gyroid** as an untested mechanical starting point.
- Upper shell, carrier, lid and deck: **4 walls**, **5 top/bottom layers**, **20% gyroid** as a starting point.
- Slow exterior walls and small pins relative to infill. Do not use headline maximum speed for tiny joint features. A conservative initial outer-wall speed is 60–80 mm/s; tune after the fit coupon.
- A 4 mm brim on large halves and tall small pins is allowed by the 3MF spacing. Keep the plate's 10 mm edge margin; check brim/support spread in the slicer.
- The base, deck, carrier, plain lid, separate lid skirt and display adapter are supplied flat on the bed. Motor and battery bridges are laid on their constant-section end faces. Hinge barrels and pins are oriented with their axes vertical. Do not automatically lay all parts flat again.
- **E01–E04 need local supports under the display opening, wheel arches and roof overhangs.** Inspect the slicer's underside view. Use removable normal/tree supports that can be reached through the open bottom and window. E05 strips have broad glue faces on the bed.

Creality's published K1-series guide lists Hyper PLA at **220°C nozzle / 45°C bed**, with its own flow/cooling recommendations. Treat those as a reference; use the installed profile and spool label, then adjust adhesion based on the coupons and your actual plate. The owner's pasted 55°C suggestion is not treated as a measured calibration result. [Creality parameter guide](https://store.creality.com/blogs/all/k1-k1-max-printing-parameter-settings), [official K1 Max build envelope](https://www.creality.com/eu/products/creality-k1-max-3d-printer).

All parts can be white. Renders use dark, blue and mint colours to make the assembly readable; those are not extra filament requirements. The wheels, motors, electronic modules, screen, load cell, cooler and bought cups in the render are references, not printed parts.

## Join and assemble the base first

The coordinate convention is **X left/right, negative Y front, positive Y rear, Z up**. Dimensions below are mm. Ground is Z=0, base underside Z=20, floor top Z=26. The seam runs across Y=0. Dry-assemble on a flat surface and check that the base stays flat before bonding.

1. Place B01 and B02 with the correct front/rear orientation. Leave the designed 0.2 mm butt seam. Fit B05 keys into the open top recesses at X=-91, -48, +48, +91. Keys should seat below the floor top. Do not force tight coupons into the floor: sand or adjust the generator clearance first.
2. Apply a thin controlled glue layer to the mating floor edges and keys. Use an adhesive specified for PLA and allow its full cure. Keep glue out of shaft notches and locating sockets. Printed key shoulders align the halves; the **two underside B06 plates carry the seam in bending**. Centre those under X=-65/+65, Y=0. Hold the assembled floor flat while they cure. Bonding strength has not been load-tested.
3. Place the motors in the rear-side locating cradles at X=±96, Y=66. The assumed bodies are 23 × 68 × 26. The shaft centre is assumed at Y=70, Z=40. Bridge seats interrupt the cradle walls so the caps do not overlap them. Fit two B07 bridges per motor at Y=34/98; bond the feet to the floor only after confirming shaft, wheel and wire clearance. Keep glue away from gears and shafts.
4. Fit the bought caster flange into B09 under the front at X=0, Y=-113. Its assumed flange is 32 × 38 × 3, with 20 mm assembled caster height. With the actual wheels fitted, all contact points must touch the same flat surface. Adjust or regenerate the caster mount if it rocks. Bond its upper contact face to the base underside; do not glue the swivel or wheel.
5. Fit the battery inside the rear locating rim, centred X=0, Y=103. Assumed pack envelope is 140 × 48 × 25. Fit B08 bridges at X=±58 and keep the connector accessible. Bond retainers to the base, **never to the battery**. Verify your pack, connector and cable bend radius before bonding.
6. Attach B10 riser feet at X=±65 and Y=-84/+44. Join the deck halves with two B12 keys across Y=-20, then dry-fit their sockets onto the riser pins. Keep the deck lift-off for wiring access. The deck's underside is Z=64 and top Z=68.
7. Glue B14 Pi carrier to the deck in its assembly position, centre X=-25, Y=-42. Lower the actual Pi onto the four plain pins, checking that only the intended lands support the board. PCB underside is nominally Z=77; nothing should touch underside components. Its official reference outline is 85 × 56 and hole spacing 58 × 49 with a 3.5 mm datum offset. The official drawing itself requires checking the physical board. [Raspberry Pi 5 mechanical reference](https://pip-assets.raspberrypi.com/categories/892-raspberry-pi-5/documents/RP-008347-DS-1-raspberry-pi-5-mechanical-drawing.pdf).
8. Place B15 collars on the exposed pins. Leave the designed 0.2 mm vertical play above the nominal PCB top. If retention is needed, bond collar to the exposed plastic pin tip only. Keep adhesive off the PCB and connectors. These small PLA pins are replaceable locating features, not tested vibration mounts.
9. Place the motor driver and HX711 on insulating adhesive pads in the available deck area, adjusting to the real board outlines. The render assumes a driver at X=49, Y=-43, and an HX711 at X=55, Y=13. The Pi is the only main computer; a motor driver and load-cell interface are still accommodated as peripheral modules. Route cables through the deck/floor slots and optional combs, outside wheel, caster and lid movement envelopes.

At this point the upper shell is not needed to install electronics and test rolling. Actual movement still needs suitable purchased drive hardware, power and working control software. Check retention, wheel rotation, caster sweep, centre of gravity and cable clearance with the completed wiring before a low-speed bench-floor demo.

## Upper enclosure and lid

Glue shell quadrants along their butt seams on the dry-fitted base so their shape stays aligned. **Do not glue the shell to the base.** Its four sockets fit the base's 6 mm locating pegs, providing a lift-off cover. This is a gravity/slip-fit cover, not a positive transport latch; lift the device by its base and verify the cover stays seated during the intended low-speed motion.

Bond E05 and E05b inside their respective side walls across Y=20. Bond E06 inside the rear centre seam. Add two E07 roof strips across X=0 at Y=-80/+132. Use the assembly file to locate them. Front flange E08 also bridges the front seam. Keep the 190 × 170 roof opening clear.

E08 currently has a **58 × 44** screen window because the real display has not been identified. The Pi 5 choice does not establish a display model or interface. Measure the active area, glass, PCB, touch bezel and cable header before printing it. E08b is a blank alternative for a custom aperture; the generator's window dimensions are editable. E09 rails are repositionable glue-on PCB-edge supports, not guaranteed universal clamps. A larger display requires a regenerated adapter and renewed interference checks.

Front transducer holes are assumed 16.6 diameter, 26 centre-to-centre. E10 rails are placed for a generic small ultrasonic board and must be positioned for your actual sensor. Rear USB, switch and button holes are assumed panel/pigtail openings; they are not directly aligned to Pi connectors. Do not attempt to force a board connector into them. E11 is a cable-loop strain cleat; reposition it to the actual lead.

The lid is deliberately split into a flat 200 × 198 panel including its finger tab, a flat locating skirt, and two hinge arms. This avoids supporting the entire lid face. Glue E12b centrally under E12; it has 0.6 mm nominal clearance per side inside the roof opening. Glue the two E12c feet to the rear lid top at X=±68, Y=114. Align E13 brackets on the rear roof at X=±86, Y=133. Dry-fit before bonding.

Insert the two E14 pins from the outside. Their 3.2 mm shafts fit 3.7 mm bores. Bond only each head to the fixed shell bracket, leaving the lid knuckles free. Check the complete opening arc without real medication or wiring in the way. The completed nominal enclosure is about 161 mm high including hinge knuckles. Body footprint is 240 × 300; assumed wheels bring overall width to about 300. These differ from the smaller stationary design in the pasted notes because the owner confirmed the moving reference design.

## Medication carrier and load cell

E15 is a **holder for removable bought containers**, not a medication-contact container. Its outer footprint is 184 × 158; the roof well is 190 × 170, leaving 3 mm side and 6 mm front/back nominal gaps. It has no load-bearing contact with the lid or shell. The reference's three cups illustrate the space; the existing single load-cell arrangement cannot weigh each cup independently.

E16 and E17 are **experimental adhesive-only mounting lands** for an assumed 80 × 12.7 × 12.7 straight-bar cell. A properly mounted weighing cell normally has a specified rigid mounting method. The owner's no-screws constraint may conflict with that method. This fixture is not a validated substitute; check the actual cell documentation before using it for weighing.

- Glue E16's base to the electronics deck. Only the fixed 16 mm end land at X=-38..-22 may be bonded to its top.
- The beam underside is nominally Z=105; the central strained section must remain free. Do not bond or clamp the middle, strain-gauge region or leads.
- Bond E17 only to the free 16 mm end land at X=22..38. Bond the carrier underside only to the top of E17, Z=125.7.
- E18's stop is nominally Z=104.2, leaving 0.8 mm below the cell's free end. **That is a placeholder, not an acceptable-deflection specification.** Use the manufacturer's allowed travel to set it before loading the tray. It must not touch during normal weighing.
- Cure adhesive before calibration. Verify empty-carrier return, known masses, repeated removal/replacement and drift. Test weighing while stationary. Neither enclosure geometry nor the earlier simulation proves tablet-scale accuracy.

If the actual cell requires screws and an adhesive mount cannot be validated, retain this carrier only as a non-weighing holder until the mechanical constraint is resolved. Do not claim weight detection merely because the tray appears to float.

## Fit facts still required

Measure motor body/shaft location, shaft-to-wheel connection, wheel diameter/width/offset, caster flange/overall height/sweep, battery envelope/connector, Pi cooler and cable keepouts, display PCB/window/header, sensor board, load-cell drawing, and removable medication-container dimensions. These are needed to replace the remaining assumed fit interfaces. Glue thickness, printer shrinkage and elephant-foot compensation also affect the joints.

The generated reports cover manifold meshes, STL integrity, bed margins and collisions with the **assumed** envelopes. They do not verify support/toolpath quality in Creality Print, physical fits, rolling behaviour, adhesive strength, motor torque, cooling, electrical power, weighing precision or load capacity.
