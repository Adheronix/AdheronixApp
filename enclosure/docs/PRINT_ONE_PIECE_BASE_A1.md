# Adelonix A1 — print the entire base in one go

**Historical A1. Superseded by the owner-confirmed 19 November inventory and [A2 design](INVENTORY_A2_DESIGN.md). A1 assumes a front caster, whereas the caster is lost and the owner now requires a rear TT support module. Use A2 for current layout review; its physical hardware fit is still unverified.**

Owner request, 18 November 2026: one base, one STL, one print. **Use `Adelonix_Base_One_Piece_A1.stl`.** It is one connected watertight body, not a collection of disconnected parts placed on one plate.

## What is included

The base includes the floor, low perimeter wall, left/right motor locating cradles, battery locating well, four electronics supports, complete slotted electronics platform, Raspberry Pi 5 carrier with plain locating pins, four cable combs, and four locating pegs for the later upper enclosure. These features are fused into one mesh. No base joining keys, underside splice plates, separate risers, split deck, separate Pi tray or printed cable guides are needed.

Bought motors, wheels, battery, caster, Pi, other circuit boards and wiring are installed after printing. They are not included as fake printable hardware. The open cradles permit insertion from above. Use suitable adhesive or removable insulating mounting pads at the intended mounting lands; never glue gears, shafts, battery wrapping or circuit components. The bought caster flange mounts directly to the flat underside; no printed caster cage is required. Hardware retention strength still needs a physical rolling test.

## Size and slicing

- **STL dimensions: 240 × 290 × 60.8 mm**, millimetres. The flat underside is already at Z=0 in the STL. Import at **100% scale**.
- Printer: the owner's **Creality K1 Max (25EB), 300 × 300 × 300 mm**. Material: **white Creality Hyper PLA**.
- Centre the base on the plate, with 290 mm along the bed's Y direction. This leaves 5 mm at each end, and 30 mm at the left/right edges, before brim/support spread.
- Start with the K1 Max / Hyper PLA printer and filament profiles, confirmed installed nozzle, 0.20 mm layers, 5 walls, 6 top/bottom layers and 25–30% gyroid as an untested mechanical starting point. The geometry assumes a normal 0.4 mm nozzle.
- **Enable removable supports EVERYWHERE / ON MODEL under the raised electronics platform. Build-plate-only support cannot reach above the solid floor.** Use support interfaces and inspect the underside toolpaths. The platform is permanent; do not print it as a separate object.
- Keep the supplied flat-bottom orientation. Do not auto-rotate it onto the rim or Pi pins. A brim up to 4 mm fits the nominal end margins; check actual brim, skirt, support and machine exclusion zones in the slicer. Avoid an outside skirt that exceeds those margins.
- Slice the STL itself or open `3mf/01_BASE_FIRST_plate_01.3mf`, which contains just this one connected base. The generic 3MF has geometry/placement only; it does not embed a printer profile or ready-to-run G-code.

Creality's published K1-series guide lists Hyper PLA at 220°C nozzle and 45°C bed; select the installed profile and follow the spool label, then adjust to the actual build plate/calibration. Outer walls and small pins should be slower than infill; 60–80 mm/s outer walls is a conservative initial choice, not a tested profile for this part. [Creality parameter guide](https://store.creality.com/blogs/all/k1-k1-max-printing-parameter-settings), [K1 Max build envelope](https://www.creality.com/eu/products/creality-k1-max-3d-printer).

There is no slicer or connected printer in this execution environment. No toolpath, printing time, material weight or physical print has been verified. Inspect the sliced layers before starting, especially supports under the deck and the small locating pins. Remove all support material through the open front, rear and sides **before installing hardware**. Use care around the integrated cable combs and Pi pins. If a generated support is trapped or cannot be reached, revise that support placement before printing.

## Hardware layout

Assembly coordinates use X left/right, negative Y front, positive Y rear, and Z up. Unlike STL export, the Blender assembly retains ground Z=0 and base underside Z=20 so purchased wheels can be shown touching ground.

- Motor bodies: assumed 23 × 68 × 26, centres X=±96, Y=66, Z=40. Shaft centre assumed Y=70, Z=40. Reference wheels are 80 diameter × 26 wide, centred X=±137. Confirm shaft offset and wheel connection before bonding any motor.
- Battery: assumed 140 × 48 × 25, centred X=0, Y=103. Keep the connector, protective circuit and battery removal path accessible. Attach a removable battery mount to the locating well rather than permanently bonding the battery.
- Caster: assumed 32 × 38 × 3 flange and 20 overall height. Centre X=0, Y=-113. Its top mounting plane is the base underside Z=20. Verify all three ground contacts lie on a flat surface before bonding the flange. Check the swivel's full sweep.
- Integrated deck: 170 × 150, centred X=0, Y=-20, upper surface Z=68. Its underside is Z=63.8. It is permanently joined to four pillars; there is no lift-off electronics deck in A1.
- Pi carrier: centre X=-25, Y=-42. The nominal Pi PCB underside is Z=77. Official reference outline is 85 × 56, hole spacing 58 × 49, datum offset 3.5. Plain 2.3 mm locating pins fit the nominal reference holes; use the real board to check underside component clearance and fit. Retain at suitable mounting lands with removable insulating pads; do not force pins or glue components. [Raspberry Pi 5 reference drawing](https://pip-assets.raspberrypi.com/categories/892-raspberry-pi-5/documents/RP-008347-DS-1-raspberry-pi-5-mechanical-drawing.pdf).
- Pi cooler reference space: 52 × 35 × 24 plus illustrated fins. Actual cooler, connector and cable bend clearances remain unmeasured. Do not cover its airflow with wiring or glue.
- Peripheral locations: assumed motor-driver envelope 43 × 43 × 24 at X=49, Y=-43; HX711 envelope 22 × 32 × 9 at X=55, Y=13. The Pi 5 is the only main computer. Put peripherals on insulating adhesive pads and keep leads clear of wheels/caster and strain-gauge wiring.

Motors, wheels, caster, battery, display and load cell are still assumed dimensions. This revision changes the base's printing construction; it does not make those hardware fits measured or tested. Motion requires the actual purchased hardware, appropriate power and working control software.

## Matching upper enclosure

The matching A1 upper body is revised to the same **240 × 290 mm lower footprint**. It uses the same four locating peg positions, X=±105 and Y=±128. It remains a separate lift-off shell for wiring access. Do not use the old 300 mm-long A0 upper shell or old A0 split-base instructions with this version.

The A1 full kit retains four shell quadrants E01–E04, side/rear/roof glue bridges E05/E05b/E06/E07, display adapter E08 (58 × 44 assumed window) or alternative blank E08b, movable display edge rails E09, sensor rails E10, rear strain cleat E11, lid panel/skirt/hinge arms E12/E12b/E12c, shell hinge brackets E13, two hinge pins E14, floating carrier E15, experimental cell fixtures E16–E18 and optional wordmark E19. Use the full A1 Blender assembly and generated quantities to locate these later parts.

Glue the shell quadrants and inside bridges while dry-fitted onto the base pegs; do not bond the shell to the pegs. Align and dry-fit lid knuckles/pins before bonding fixed hinge feet. Bond hinge pin heads only to fixed brackets, leaving lid knuckles free. This is a gravity/slip-fit cover, not a positive transport latch; lift the device by its base. Verify the opening arc and cover seating during the intended motion.

The actual Pi display is unidentified. Measure its active area, glass, PCB and connectors before printing E08/E09. The assumed front ultrasonic openings are 16.6 diameter and 26 apart; position E10 to the real PCB. Rear holes are assumed panel/pigtail openings, not Pi connector cutouts. E01–E04 require local removable supports under arches, window and roof features.

The medication carrier is a holder for bought removable containers, not a pill-contact container. It is 184 × 158 inside a 190 × 170 roof opening. The carrier must touch only the free end of the load cell; keep shell, lid, wires and fixed support clear. One cell measures the combined load, not each cup separately.

E16/E17 adhesive-only end lands and E18 overload stop are **experimental** for an assumed 80 × 12.7 × 12.7 bar cell. Fixed bond land is X=-38..-22, free land X=22..38; leave the central strained section and leads untouched. Cell underside is nominally Z=105, carrier underside Z=125.7. Stop top Z=104.2 gives a placeholder 0.8 mm gap; the actual cell maker's allowed travel must determine the stop height. Confirm the maker permits this mounting method before relying on weighing. Validate calibration, return-to-zero, drift and repeatability while stationary. If an adhesive mount cannot be validated, use the carrier only as a non-weighing holder.

## Verification and saved versions

Generated reports check a single connected base, manifold meshes, independent binary STL topology/winding/volume, a flat build-plane minimum Z, nominal K1 Max margins, and interference against the assumed hardware and other printed parts. They do not validate physical fits, adhesive strength, load capacity, cooling, toolpaths, support removal, movement or weighing performance.

`Adelonix_Base_One_Piece_A1.stl` is the direct base file. `Adelonix_Base_One_Piece_A1.blend` shows only the integrated printed base; bought-hardware references are hidden. `Adelonix_MediBox_A1.blend` shows the matching assembly. A0 ZIPs/native files retained locally are historical and should not be used for the current base print.
