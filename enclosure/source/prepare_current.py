"""Deliver exactly seven named STLs and one short guide; no alternatives."""
import json, shutil, zipfile
from pathlib import Path
from stl_check import stl

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'output/current_work'; DEST=ROOT/'output/PRINT_THIS'
report=json.loads((WORK/'validation-and-parts.json').read_text())
assert not report['geometry_failures'], report['geometry_failures']
assert not report['assumed_envelope_collisions'],report['assumed_envelope_collisions']
assert report['under_cell_bar_present'] is False
assert report['separate_spacer_blocks']==0
assert len(report['parts'])==7 and len(report['separate_scale_print_parts'])==2
mapping={
    'B01_CURRENT_single_piece_base':'01_BASE.stl',
    'P02_keyed_loadcell_post':'02_LOADCELL_POST.stl',
    'P03_medicine_tray':'03_MEDICINE_TRAY.stl',
    'E01_CURRENT_lift_off_hood':'04_BODY_COVER.stl',
    'E06_lift_off_top_lid':'05_TOP_LID.stl',
    'R01_rear_TT_cartridge':'06_REAR_WHEEL_MOUNT.stl',
    'R02_rear_retaining_pin':'07_REAR_PIN.stl',
}
DEST.mkdir(parents=True,exist_ok=True)
expected=set(mapping.values())|{'START_HERE.md'}
assert not {f.name for f in DEST.iterdir()}-expected,'Unexpected file in clean delivery directory'
checks=[]
for part in report['parts']:
    src=WORK/part['file']; _,_,check=stl(src,max_dimension=300)
    assert check['connected_components']==1
    dest=DEST/mapping[part['name']]; shutil.copyfile(src,dest)
    assert dest.read_bytes()==src.read_bytes()
    checks.append(dict(file=dest.name,**check))
base_check=next(c for c in checks if c['file']=='01_BASE.stl')
assert base_check['dimensions_mm'][:2]==[240.0,300.0],base_check
assert report['base_y_edge_clearance_mm']==0
(DEST/'START_HERE.md').write_text((ROOT/'docs/CURRENT_PRINT_GUIDE.md').read_text())
assert {f.name for f in DEST.iterdir()}==expected
archive=ROOT/'output/Adelonix_Current_Print_Kit.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for f in sorted(DEST.iterdir()): z.write(f,Path('PRINT_THIS')/f.name)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None and len(z.namelist())==8
summary=dict(stl_files=7,base_bodies=1,separate_scale_parts=2,separate_spacers=0,
             geometry_checked=True,nominal_envelope_collisions=0,
             requested_base_mm=[240,300],base_y_edge_clearance_mm=0,
             measured_fit_verified=False,toolpaths_generated=False,
             physical_strength_and_motion_tested=False,parts=checks)
(WORK/'delivery-checks.json').write_text(json.dumps(summary,indent=2)+'\n')
print('CURRENT_KIT_READY',archive)
print('7 STLs; 240 x 300 mm single base; zero nominal-envelope collisions; physical fit and full-bed toolpaths unverified')
