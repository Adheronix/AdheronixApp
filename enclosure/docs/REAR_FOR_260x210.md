# Third-wheel mount and pin for the 260 x 210 mm base

Print one of each, at 100% scale in millimetres:

- `01_REAR_WHEEL_MOUNT.stl`: **41.6 x 79.3 x 11.1 mm**.
- `02_REAR_PIN.stl`: **67.8 x 7 x 2.8 mm**.

These are the plastic mount and retaining pin for your EXISTING bought TT wheel and faulty motor. No wheel or axle is printed. The pin locks the sliding mount to the base; it is not a wheel axle. Use the new pin with the 210 mm wide base. The old 82.8 mm pin belongs to the wider chassis.

## Slicing

Use the existing K1 Max / installed nozzle / Hyper PLA profile. Keep the supplied flat orientations. Start with 0.20 mm layers, 4 wall loops, 25% Gyroid, 5 top/bottom layers. Use by-layer printing.

**Mount: Normal/Auto supports ON; On build plate only OFF.** The sliding tongue starts 1.1 mm above the mount's lowest face, and the connecting arm is raised. Inspect supports beneath those areas and remove them completely from the sliding faces after printing. A 5 mm outer brim is optional. Do not force the joint if support residue remains.

**Pin: supports OFF; keep its long flat underside on the bed.** Do not stand it upright. Four walls should make its narrow 3.2 mm shaft essentially solid; inspect the preview. Keep any brim external and remove it carefully from the flat shaft.

Import the two STLs as separate objects and apply support settings per object, or slice them on separate plates. Leave at least 12 mm between objects if both use 5 mm brims. The zip and Blender model are not G-code. Fresh slicing and Preview inspection are required; printing time comes from your slicer. No printer job was started here.

## Assembly

1. Remove the pin. Bring the empty mount in from the rear approximately 25 mm above its final position, then LOWER it into the receiver from above. Its straight tongue fits through the top opening of the existing channel. Do not try to slide the old flared dovetail in through the rear rim. Fit the motor after the mount is seated.
2. Seat the mount fully, then insert the flat pin from the RIGHT side through the existing base access hole AND the new hole in the mount's rear lug. The pin prevents the mount from lifting out or moving rearward. Its head remains accessible, projecting 4.3 mm beyond the nominal body edge.
3. Dry-fit the actual faulty TT motor on the open bed with its wheel toward the centre opening. The nominal motor is 23 x 70 x 26 mm, centred at X=25, Y=86; the nominal 65 x 26 mm wheel is centred at X=0, Y=106, Z=32.5. The motor's nominal underside sits at Z=19.5, level with the pad; check against the two real side wheels on a flat surface before bonding. Wheel, shaft and hub dimensions remain unmeasured.
4. Bond only the motor housing lands after confirming the wheel turns freely and all three wheels touch the surface. Keep adhesive off the shaft, tyre, slide and pin. Leave the mount removable. The printed pin has no snap latch; check that it stays seated during use.

The straight tongue is nominally 11.2 mm wide and 4.4 mm high. The channel's top opening is 12 mm wide, giving 0.4 mm side clearance; floor clearance is 0.3 mm. The pin's original round profile is 3.2 mm diameter, flattened to 2.8 mm height, inside the existing 3.7 mm base access path. The lug has a matching 3.7 mm D-shaped clearance with its flat floor 0.3 mm below the pin. Printing tolerances, support residue and shrinkage can change the fit; dry-fit without force and lightly deburr mating faces as needed.

Closed-mesh, single-component STL checks and nominal assembly intersections are automated against the actual saved base. Sampled vertical insertion, raised rear approach and pin removal paths are checked; the pin is checked to obstruct both lift and rearward withdrawal. The base files are unchanged. Actual motor fit, printed tolerances, adhesive strength, pin retention, loaded rolling and steering have not been tested. A fixed TT wheel remains a temporary rear support and can resist differential-drive turns. Check rolling by hand before powered use.
