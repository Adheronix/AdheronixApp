# Separate load-cell supports — A3

The long white bar under the silver cell has been **removed**, as requested. The fixed-end pedestal is also detached from the main chassis and supplied as a separate print. No plastic is added beneath the sensing section or free end. The silver load cell is existing hardware and is **not** included in any STL.

Print one each, at **100% scale in millimetres**:

- **S04_separate_fixed_end_pedestal.stl** — 28 × 26 × 81 mm. Flat foot on the bed, upright post. Supports only the fixed end; there is no horizontal arm.
- **S02_fixed_end_bond_pad.stl** — 16 × 18 × 0.8 mm. Flat pad between pedestal top and fixed end.
- **S03_free_end_bond_pad.stl** — 16 × 18 × 7.5 mm. Flat block joining the free end to the holder's tail, above the sensor.
- **S01_floating_medication_holder.stl** — 110 × 90 × 9 mm overall including the rear tail; main holder is 110 × 60 mm. Flat underside down. Holds a removable bought container.

`Adelonix_A3_Scale_Parts_Separate.3mf` arranges those four pieces on one plate, with flat bottoms at Z=0. `Adelonix_A3_Scale_Parts_Separate.blend` opens a scene showing them beside each other, without the silver sensor. The 3MF contains geometry and placement, not a printer/filament profile or G-code. The four parts have no geometric need for supports; inspect the sliced layers using the K1 Max / white Hyper PLA profile. A 0.20 mm layer height gives four layers for the 0.8 mm pad.

Assembly: glue the pedestal foot onto the **A3** base at X=-30, Y=58. Bond S02 to its top and the cell's **fixed end only** to S02. Bond S03 to the cell's **free end**, then the holder's tail to S03. Keep the middle of the bar, strain-gauge region, repair and wire exit free. Allow slack in the leads. The holder must not touch the casing, lid or fixed pedestal during weighing.

If using an already-printed A2 base, it already has its own pedestal; do not add this new stand on top. Use the revised A3 base for the complete separate-stand arrangement.

Dimensions still assume an 80 × 12.7 × 12.7 mm cell. Actual end mounting areas and the adhesive-only attachment require checking and calibration. These are prototype parts, not a verified load capacity or accuracy claim. No overload stop is included in this revision.
