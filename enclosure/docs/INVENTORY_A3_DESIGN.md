# A3 — suspended load cell and separate printable scale parts

19 November 2026. This revision supersedes A0/A1/A2. The owner explicitly removed the long white bar under the silver load cell and requested that the scale supports be modeled separately for printing. Source of available/planned parts: [owner-confirmed inventory](ACTUAL_HARDWARE_INVENTORY_2026-11-19.md).

**Status: layout prototype; physical measurements are still missing. Do not treat its STL files as a confirmed hardware-fit release.** The driver, motor battery, cooler, display model and repaired-cell dimensions are not established. A watertight STL and a clear reference-envelope check do not establish load capacity, weighing accuracy, steering behaviour or actual fit.

## Main changes

- The main chassis remains **one connected STL**. Its body floor is **180 mm long × 140 mm wide**. It includes side TT seating cradles, a separate motor-battery well, a slotted electronics shelf, Pi locating supports, cable guides, cover pegs and the rear-module receiver. The pedestal is no longer fused into this base.
- The **long horizontal under-cell bar is completely removed**, along with its stop/shims. Only a short fixed-end mounting area supports the silver cell from below. The sensing section and free end have open space beneath them.
- Four scale pieces are supplied separately: the fixed-end pedestal, fixed-end bond pad, free-end tray adapter and floating holder. A dedicated Blender scene, four-part 3MF plate and scale-parts-only ZIP put them aside from the main chassis. The metal load cell is not a printable part.
- The two working TT motors/wheels are at the sides, with the **third TT assembly at the rear**, not an assumed front caster. It has its own removable dovetail cartridge and printed retaining pin. These are separate replacement parts by design; the main floor is not split.
- The original caster is lost. A future blank caster cartridge is supplied as an **alternative**, not as available equipment or a guaranteed-height caster mount. Rebuild it for the actual replacement caster.
- The breadboard is omitted, following the owner's explicit instruction. The Pi, HX711 and planned driver have separate mounting areas. Keep the Pi and planned 6 V motor-supply provisions distinct.
- LCD, camera, cutoff and top access use removable inserts/panels. The display insert is deliberately **uncut**, since a “standard LCD” is not enough information to pick a viewing window. No ILI9341 touchscreen is assumed.
- The 110 mm height proposed by the owner remains a target. The conservative A3 envelope uses **130 mm total height** to clear the assumed LCD/cooler and raised weighing assembly. It can be reduced after the real dimensions are supplied. Wheels, hubs, connectors and front sensors project beyond the body footprint.

## Raised load-cell assembly

The new support follows the reference's mechanical arrangement: **fixed end on a rigid raised pedestal, sensing span clear, medication holder supported only at the free end**. It is behind the Pi so the beam does not run through the cooling volume.

Assembly coordinates are millimetres: X left/right, negative Y front, positive Y rear, Z up. The illustrated wheel radius is 32.5, the base underside is Z=8, and the floor top is Z=13. These absolute Z positions are retained in Blender so the reference tyres meet ground. STL export translates each printed part onto its own build plane.

- **S04**, the separate fixed pedestal, is centred at **X=-30, Y=58**. Its 28 × 26 mm foot sits on the floor at Z=13 and its top is Z=94: the standalone print is **28 × 26 × 81 mm**. Glue the foot only to the A3 floor. There is no horizontal arm on it.
- **S02**, the experimental fixed-end pad, sits on that pedestal, Z=94..94.8. Only the actual cell's fixed mounting end may be bonded. The central sensing section, gauge region, wire exit and repair must remain untouched.
- The assumed bar is **80 × 12.7 × 12.7**, X=-40..40, Y=58, underside Z=94.8 and top Z=107.5. Those are layout dimensions, not measurements of the repaired cell.
- **S03**, the free-end pad, is centred at X=30, Y=58, from Z=107.5 to Z=115. The medication holder's rear tail attaches only to that pad.
- **S01** has a 110 × 60 mm main holder, centred at X=0, Y=6, with floor Z=115..118 and rim up to Z=124. A tail extends back to the cell. Use a bought removable medication container; the raw print is a holder, not a pill-contact container.
- There is **no under-cell bar, overload stop or stop shim** in A3. A regression check verifies that the region beneath the sensing section and free end is empty of printed parts.
- The floating holder clears the lid, hood, Pi/cooling and fixed pedestal in the reference layout. Route flexible sensor leads with slack so wires do not carry tray load. Confirm clearance through the full intended load/deflection range on the bench.

The reference photo uses screws. The owner requested **glue and printed joints only**, so A3 uses replaceable bonded end pads. That adhesive-only attachment is experimental: stiffness, creep, repair effects, return-to-zero and repeatability are not verified. Do not infer a 500 g or 1 kg rating from the layout. Before relying on weighing, verify the actual cell's mounting requirements and calibrate known masses while stationary. If adhesive mounting cannot meet them, the holder remains a non-weighing prototype until the constraint is resolved.

## Rear TT module and future caster

R01 slides into the base's rear-open dovetail receiver, along negative Y. The matching R02 pin enters from the right behind the tongue to limit withdrawal. Dry-fit the coupons first; verify that the module cannot lift, slide out or rock under the intended load. The small pin needs a tested removable keeper at its head. Do not claim that friction alone is transport retention.

The owner reports that the third TT assembly rotates freely by hand. Its gearbox, loaded drag, shaft retention and rolling height remain untested. A **fixed rear wheel is not a swivelling caster** and can resist the lateral motion needed during differential-drive turns. Treat it as a temporary test configuration. A proper caster replacement should be preferred for turning once its actual height and mounting geometry are known. [Comparable differential-drive rear caster](https://www.pololu.com/docs/0J68/1).

R03 is a future **blank** alternative using the same sliding interface. Its illustrative plate underside is Z=20; it must be regenerated if the real caster's height differs. Do not install R01 and R03 together.

## Reference layout and missing dimensions

The motor/wheel images establish style, not physical scale. Yellow “TT” gearmotors are not all mechanically identical. An official vendor example lists a 70 × 22 × 18 mm body, while this layout reserves a conservative 23 × 70 × 26 reference body and larger open seating allowance. Neither is a measurement of the owner's motors. [Adafruit example](https://www.adafruit.com/product/3777).

Current placeholders are kept explicitly under `layout_placeholders_NOT_measured` in `source/inventory-A3.json`. The side tyres are drawn at 65 mm diameter × 26 wide, axles X=±80, Y=-45, Z=32.5. The rear tyre is X=0, Y=66, Z=32.5. The side TT bodies are centred X=±55, Y=-25, Z=32.5; the rear TT body is X=25, Y=46, Z=32.5. The wheel-to-shaft offset also needs measurement.

The motor battery reservation is 70 × 46 × 28, centred at X=0, Y=-48; the pack has not been selected. Pi PCB underside is Z=65; the reference cooler reaches Z=90.6. The available camera is represented by an assumed 25 × 24 PCB, with a removable lens/ribbon insert. The front LCD keepout is an assumed 96 × 40 × 14 behind its blank insert. These must be replaced with the actual component geometry before a fit release.

Needed next: wheel diameter/width/hub offset, TT body and axle geometry, LCD PCB/window/header dimensions, actual load-cell length/end mounting areas/repair location, camera model, battery holder dimensions, chosen driver outline and cooler. The accessible front-left cutoff opening is a placeholder for the still-needed rated motor cutoff, not a completed electrical safety system. Driver and motor supply are planned for 20 November; availability is not assumed.

## Printing and assembly workflow

The owner's K1 Max and white Hyper PLA remain the manufacturing setup. **Do not scale** an STL to make one component fit; that alters all joints. Use the measured geometry in the builder instead.

1. Review the A3 assembly and `Adelonix_A3_Scale_Parts_Separate.blend`. Keep A0/A1/A2 as historical references. If an A2 base has already been printed, it already contains a pedestal; do not attach a second pedestal on top of it. The A3 base removes that pedestal and the under-cell bar.
2. Before a full main-base print, measure the actual hardware and print the two rear-slide coupons to tune the joint clearance. Coupons test printing tolerance, not load capacity.
3. After resolving physical fits, print the main base **flat underside down**, as one object. Enable removable supports **everywhere/on-model** under the electronics shelf. Build-plate-only support cannot reach above the floor. Print the four scale pieces separately in their supplied flat-bottom orientations; their geometry does not require support. The pedestal prints upright on its foot. Inspect the actual sliced layers before printing.
4. Print the rear cartridge and pin separately so a caster can replace them later. Keep glue out of the rear tyre, axle and dovetail sliding surfaces. Bond motor housing only at suitable lands after checking shaft alignment.
5. Fit the actual Pi, peripheral boards and supply on insulating mounting pads/locating lands, checking underside components, connectors, heat and cable bend clearance. The slotted shelf and camera ribbon path are for routing/retention, not forced connector fits.
6. Glue the separate pedestal foot to the floor, place S02 on its top, and attach only the cell's fixed end there after mounting requirements are verified. Attach S03 to the free end and S01's tail to S03. The long silver sensing span remains unsupported. Do not let lid/walls/wires preload the holder. Calibrate after bonding has cured.
7. Install the measured display insert, camera and controls, then dry-fit the lift-off hood and top lid. The single hood and separate lid allow wiring and scale service access. Keep the cover removable.

No printer is connected here; no actual slicer profile, support toolpath, print time, movement, wiring, thermal performance or weighing test has been performed. Generic 3MF files, when supplied, contain geometry and placement only, not printer commands.

Rebuild with `rtk blender --background --python-exit-code 1 --python enclosure/source/build_inventory_A3.py`, then `rtk python3 enclosure/source/package_inventory_A3.py`. Generated geometry must pass its mesh/binary-STL and assumed-interference checks before packaging, while physical-fit status remains explicitly unresolved.
