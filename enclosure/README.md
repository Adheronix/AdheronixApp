# Adelonix - current base and matching scale parts

The owner requested a base-only revision at **260 x 210 mm (26 x 21 cm)**, keeping existing TT wheels but enlarging the mounting spaces. The Pi uses its ORIGINAL raised ring and round supports with only the locating tips removed. The added upper platform, legs and rectangular blocks are removed.

Current export: **output/BASE_ONLY/Adelonix_BASE_ONLY_260x210.stl**, ONE connected body, **210 x 260 x 67 mm**. Editable native model and a short guide sit beside it. Read [the base-only guide](docs/BASE_ONLY_PRINT_GUIDE.md). Roomier motor lands, 90 mm wheel clearances, 124 x 90 mm battery bay, 170 x 170 mm shelf and original 96 x 68 mm Pi support without locating tips are integrated into this single base.

Build:

    rtk blender --background --python-exit-code 1 --python enclosure/source/build_base_only.py
    rtk blender --background --python-exit-code 1 --python enclosure/source/preview_base_only.py
    rtk python3 enclosure/source/prepare_base_only.py

The matching scale kit is **output/Adelonix_Stand_and_Tray_for_260x210_Base.zip**, containing only two STLs (hollow keyed stand and floating tray), one editable Blender model and a short guide. Its stand uses the base's existing rear-left socket. The base STL/native files are not modified by this work. Read [the stand/tray guide](docs/STAND_AND_TRAY_260x210.md). The actual metal cell remains an unmeasured 80 x 12.7 x 12.7 mm assumption and is never exported as plastic.

Build the scale parts without regenerating the base:

    rtk blender --background --python-exit-code 1 --python enclosure/source/build_scale_for_base.py
    rtk blender --background --python-exit-code 1 --python enclosure/source/preview_scale_for_base.py
    rtk python3 enclosure/source/prepare_scale_for_base.py

Hardware remains unmeasured; nominal checks do not verify physical fit or performance. Any running print uses its previously sent G-code; these scale files do not alter it. Slice the two scale parts separately from the base.

Earlier full-enclosure files in PRINT_THIS and Adelonix_Current_Print_Kit.zip are previous revisions. Their covers are not resized or approved for this 260 x 210 mm footprint. The upper enclosure remains separate future work. Generated outputs are local and excluded from Git.
